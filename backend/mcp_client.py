import asyncio
import json
import os
from typing import List, Dict, Any, Optional
import httpx
from backend.config import load_config, MCPServerConfig

class MCPManager:
    """A minimal MCP client that works on Python 3.9+"""
    def __init__(self) -> None:
        self._http_sessions: Dict[str, str] = {}
    
    async def _get_env(self) -> Dict[str, str]:
        env = os.environ.copy()
        local_bin = os.path.expanduser("~/.local/bin")
        if local_bin not in env.get("PATH", ""):
            env["PATH"] = f"{local_bin}:{env.get('PATH', '')}"
        return env
    
    async def _read_json_rpc(self, stdout: asyncio.StreamReader) -> Dict[str, Any]:
        """Read a JSON-RPC message from stdout, ignoring any non-JSON lines."""
        while True:
            line = await stdout.readline()
            if not line:
                raise Exception("Disconnected from MCP server")
            try:
                line_str = line.decode().strip()
                if not line_str:
                    continue
                data = json.loads(line_str)
                if "jsonrpc" in data:
                    return data
            except json.JSONDecodeError:
                # Ignore non-JSON lines (e.g., logs)
                continue

    async def call_mcp_tool(self, server_name: str, tool_name: str, arguments: Dict[str, Any]) -> Any:
        print(f"\n[MCP CALL] Server: {server_name}, Tool: {tool_name}")
        print(f"[MCP INPUT] Arguments: {json.dumps(arguments, indent=2, ensure_ascii=False)}")
        
        config = load_config()
        server_config = next((s for s in config.mcp_servers if s.name == server_name), None)
        if not server_config:
            raise ValueError(f"Server {server_name} not found in config")
        
        result = {}
        if server_config.type == "streamable_http":
            # ... (keep existing http logic)
            await self._http_initialize(server_config)
            call_msg = {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": tool_name,
                    "arguments": arguments
                }
            }
            response = await self._http_request(server_config, call_msg)
            if "error" in response:
                raise Exception(response["error"].get("message", "Unknown error"))
            result = response.get("result", {})
        else:
            # Start the MCP server process
            env = await self._get_env()
            process = await asyncio.create_subprocess_exec(
                server_config.command,
                *server_config.args,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env=env
            )
            
            try:
                # 1. Initialize
                init_msg = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {},
                        "clientInfo": {"name": "StockAgent", "version": "1.0.0"}
                    }
                }
                process.stdin.write((json.dumps(init_msg) + "\n").encode())
                await process.stdin.drain()
                
                # Read init response
                await self._read_json_rpc(process.stdout)
                
                # 2. Call tool
                call_msg = {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": tool_name,
                        "arguments": arguments
                    }
                }
                process.stdin.write((json.dumps(call_msg) + "\n").encode())
                await process.stdin.drain()
                
                # Read tool response
                response = await self._read_json_rpc(process.stdout)
                if "error" in response:
                    raise Exception(response["error"].get("message", "Unknown error"))
                
                result = response.get("result", {})
                
            finally:
                process.terminate()
                await process.wait()

        print(f"[MCP OUTPUT] Result: {json.dumps(result, indent=2, ensure_ascii=False)}")
        return result

    async def get_all_tools(self) -> List[Dict[str, Any]]:
        config = load_config()
        all_tools = []
        for server_config in config.mcp_servers:
            # Add statically-declared tools if any
            if getattr(server_config, "tools", None):
                for t in server_config.tools:
                    tool = dict(t)
                    tool["server"] = server_config.name
                    all_tools.append(tool)
                # If tools are provided statically for an HTTP MCP, don't attempt remote listing
                if server_config.type == "streamable_http":
                    continue
            if server_config.type == "streamable_http":
                try:
                    await self._http_initialize(server_config)
                    tools = await self._http_list_tools(server_config)
                    for tool in tools:
                        tool["server"] = server_config.name
                        all_tools.append(tool)
                except Exception as e:
                    print(f"Failed to list tools for {server_config.name}: {e}")
                continue
            try:
                # Start process to list tools
                env = await self._get_env()
                process = await asyncio.create_subprocess_exec(
                    server_config.command,
                    *server_config.args,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    env=env
                )
                
                try:
                    # 1. Initialize
                    init_msg = {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {},
                            "clientInfo": {"name": "StockAgent", "version": "1.0.0"}
                        }
                    }
                    process.stdin.write((json.dumps(init_msg) + "\n").encode())
                    await process.stdin.drain()
                    await self._read_json_rpc(process.stdout)
                    
                    # 2. List tools
                    list_msg = {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/list",
                        "params": {}
                    }
                    process.stdin.write((json.dumps(list_msg) + "\n").encode())
                    await process.stdin.drain()
                    
                    response = await self._read_json_rpc(process.stdout)
                    tools = response.get("result", {}).get("tools", [])
                    for tool in tools:
                        tool["server"] = server_config.name
                        all_tools.append(tool)
                finally:
                    process.terminate()
                    await process.wait()
            except Exception as e:
                print(f"Failed to list tools for {server_config.name}: {e}")
                
        return all_tools

    async def _http_list_tools(self, server_config: MCPServerConfig) -> List[Dict[str, Any]]:
        tries = [
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            {"jsonrpc": "2.0", "id": "2b", "method": "tools/list", "params": {"filter": {}}},
            {"jsonrpc": "2.0", "id": "2c", "method": "tools/list"},
        ]
        last_err = None
        for payload in tries:
            try:
                resp = await self._http_request(server_config, payload)
                if "error" in resp:
                    last_err = resp["error"].get("message", "unknown error")
                    continue
                return resp.get("result", {}).get("tools", [])
            except Exception as e:
                last_err = str(e)
                continue
        if last_err:
            raise Exception(last_err)
        return []

    async def _http_initialize(self, server_config: MCPServerConfig) -> None:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2024-11-05",
                "capabilities": {},
                "clientInfo": {"name": "StockAgent", "version": "1.0.0"}
            }
        }
        # Do not send session id for initialize; capture it from response headers
        data, headers = await self._http_rpc(server_config, payload, include_session=False, return_headers=True)
        session_id = headers.get("mcp-session-id")
        if session_id:
            self._http_sessions[server_config.name] = session_id
        else:
            # Some servers may include it in body; try common fields
            if isinstance(data, dict):
                possible = data.get("result", {}).get("sessionId") or data.get("sessionId")
                if possible:
                    self._http_sessions[server_config.name] = possible

    async def _http_request(self, server_config: MCPServerConfig, payload: Dict[str, Any]) -> Dict[str, Any]:
        if server_config.name not in self._http_sessions:
            await self._http_initialize(server_config)
        data, _ = await self._http_rpc(server_config, payload, include_session=True, return_headers=False)
        return data

    async def _http_rpc(self, server_config: MCPServerConfig, payload: Dict[str, Any], include_session: bool, return_headers: bool):
        if not server_config.url:
            raise ValueError(f"No URL configured for server {server_config.name}")
        base_headers = {
            "Content-Type": "application/json; charset=utf-8",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "mcp-protocol-version": "2024-11-05",
            "mcp-client-name": "StockAgent",
            "mcp-client-version": "1.0.0",
        }
        if server_config.headers:
            base_headers.update(server_config.headers)
        if include_session:
            sid = self._http_sessions.get(server_config.name)
            if sid:
                base_headers["mcp-session-id"] = sid
        async with httpx.AsyncClient(timeout=60) as client:
            # Try SSE first (some HTTP MCP endpoints require SSE Accept). Some servers require both types in Accept.
            sse_headers = {**base_headers, "Accept": "application/json, text/event-stream"}
            try:
                async with client.stream("POST", server_config.url, json=payload, headers=sse_headers) as r:
                    if r.status_code == 406:
                        raise httpx.HTTPStatusError("406 Not Acceptable", request=r.request, response=r)
                    r.raise_for_status()
                    buffer = ""
                    async for chunk in r.aiter_text():
                        buffer += chunk
                    parts = [line for line in buffer.splitlines() if line.startswith("data:")]
                    if parts:
                        data_line = parts[-1][5:].strip()
                        if data_line:
                            data = json.loads(data_line)
                            return (data, r.headers) if return_headers else (data, {})
                    # If no SSE data lines, fall through to JSON attempt
            except httpx.HTTPStatusError:
                pass
            # Fallback to JSON response mode
            json_headers = {**base_headers, "Accept": "application/json, text/event-stream"}
            try:
                resp = await client.post(server_config.url, json=payload, headers=json_headers)
                resp.raise_for_status()
                data = resp.json()
                return (data, resp.headers) if return_headers else (data, {})
            except httpx.HTTPStatusError as e:
                body = ""
                try:
                    body = e.response.text[:500]
                except Exception:
                    pass
                raise Exception(f"HTTP MCP call failed: {e.response.status_code} {body}") from e
