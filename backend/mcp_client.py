"""
MCP 客户端模块

使用 fastmcp.Client 与 MCP 服务器交互，支持 stdio 和 HTTP 两种方式。
Client 对象会被缓存，避免重复连接。
"""

import json
import os
from typing import List, Dict, Any

from fastmcp import Client
from backend.config import load_config, MCPServerConfig


class MCPManager:
    """
    MCP 协议客户端管理器（使用 fastmcp.Client）。

    负责与配置文件中定义的 MCP 服务器通信，支持：
    - 获取所有可用工具列表 (get_all_tools)
    - 调用指定服务器上的工具 (call_mcp_tool)
    - Client 对象会被缓存以提高性能
    """

    def __init__(self) -> None:
        # 缓存 Client 对象
        self._client_cache: Dict[str, Client] = {}
        # 缓存工具列表
        self._tool_cache: Dict[str, List[Dict[str, Any]]] = {}

    async def _get_env(self) -> Dict[str, str]:
        """构造子进程环境变量，确保项目根目录在 PATH 中以便找到 uv。"""
        env = os.environ.copy()
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        if project_root not in env.get("PATH", ""):
            env["PATH"] = f"{project_root}:{env.get('PATH', '')}"
        return env

    async def _create_client_for_server(self, server_config: MCPServerConfig) -> Client:
        """为指定的服务器配置创建 Client 对象。"""
        if server_config.type == "streamable_http":
            if not server_config.url:
                raise ValueError(f"No URL configured for server {server_config.name}")
            return Client(server_config.url, headers=server_config.headers or {})
        else:
            if not server_config.command:
                raise ValueError(f"No command configured for server {server_config.name}")
            config_dict = {
                "mcpServers": {
                    "server": {
                        "command": server_config.command,
                        "args": server_config.args,
                        "env": await self._get_env(),
                    }
                }
            }
            return Client(config_dict)

    async def _get_or_create_client(self, server_config: MCPServerConfig) -> Client:
        """获取缓存的 Client，不存在则创建新的。"""
        server_name = server_config.name
        if server_name not in self._client_cache:
            client = await self._create_client_for_server(server_config)
            self._client_cache[server_name] = client
        return self._client_cache[server_name]

    async def _process_tools_from_client(self, tools: list, server_name: str) -> List[Dict[str, Any]]:
        """统一处理从 client.list_tools() 返回的工具列表。"""
        processed = []
        for tool in tools:
            name = tool.name
            # 去除可能的前缀（如 server__）
            if "__" in name:
                # 尝试去掉前缀
                name = name.split("__")[-1]
            
            processed.append({
                "name": name,
                "description": tool.description or "",
                "inputSchema": tool.inputSchema,
                "server": server_name,
            })
        return processed

    async def _find_tool_name_from_client(self, tools: list, target_tool_name: str) -> str:
        """在从 client.list_tools() 返回的工具列表中查找目标工具。"""
        # 策略 1: 完全匹配
        for tool in tools:
            if tool.name == target_tool_name:
                return tool.name
        
        # 策略 2: 后缀匹配（处理带前缀的情况，如 server__tool_name）
        for tool in tools:
            if tool.name.endswith(f"__{target_tool_name}"):
                return tool.name
        
        raise ValueError(f"Tool {target_tool_name} not found in server")

    async def _content_to_dict(self, content_item: Any) -> Dict[str, Any]:
        """将 fastmcp 的内容项转换为字典格式，保持与旧代码接口兼容。"""
        if hasattr(content_item, "model_dump"):
            return content_item.model_dump()
        elif isinstance(content_item, dict):
            return content_item
        else:
            return {"type": "text", "text": str(content_item)}

    async def call_mcp_tool(self, server_name: str, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        调用指定 MCP 服务器上的工具。

        Args:
            server_name: 目标服务器名称（对应 config.json 中的 name 字段）
            tool_name:   要调用的工具名称
            arguments:   工具调用参数

        Returns:
            MCP 工具返回的结果字典，通常包含 content 列表

        Raises:
            ValueError: 找不到指定名称的服务器
            Exception:  JSON-RPC 返回错误
        """
        print(f"\n[MCP CALL] Server: {server_name}, Tool: {tool_name}")
        print(f"[MCP INPUT] Arguments: {json.dumps(arguments, indent=2, ensure_ascii=False)}")

        config = load_config()
        server_config = next((s for s in config.mcp_servers if s.name == server_name), None)
        if not server_config:
            raise ValueError(f"Server {server_name} not found in config")

        client = await self._get_or_create_client(server_config)
        
        async with client:
            # 先获取工具列表以便找到正确的工具名称
            tools = await client.list_tools()
            actual_tool_name = await self._find_tool_name_from_client(tools, tool_name)
            
            # 调用工具
            tool_result = await client.call_tool(actual_tool_name, arguments)
            content_list = [await self._content_to_dict(item) for item in tool_result.content]
            result = {"content": content_list}
        return result

    async def get_all_tools(self) -> List[Dict[str, Any]]:
        """
        获取所有已配置 MCP 服务器的工具列表。

        Returns:
            工具字典列表，每项包含 name、description、inputSchema、server 字段
        """
        config = load_config()
        all_tools = []
        
        for server_config in config.mcp_servers:
            # 处理静态声明的工具
            if getattr(server_config, "tools", None):
                for t in server_config.tools:
                    tool = dict(t)
                    tool["server"] = server_config.name
                    all_tools.append(tool)
                continue
            
            # 处理动态工具
            server_name = server_config.name
            # 先检查缓存
            if server_name in self._tool_cache:
                all_tools.extend(self._tool_cache[server_name])
                continue
            
            try:
                client = await self._get_or_create_client(server_config)
                
                async with client:
                    tools = await client.list_tools()
                    processed_tools = await self._process_tools_from_client(tools, server_name)
                    # 保存到缓存
                    self._tool_cache[server_name] = processed_tools
                    all_tools.extend(processed_tools)
            except Exception as e:
                print(f"Failed to list tools for {server_config.name}: {e}")
                import traceback
                traceback.print_exc()
        
        return all_tools
