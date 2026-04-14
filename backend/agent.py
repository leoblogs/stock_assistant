import json
from openai import AsyncOpenAI
from backend.config import load_config, get_current_model_config
from backend.mcp_client import MCPManager

class StockAgent:
    def __init__(self):
        self.mcp_manager = MCPManager()

    async def get_tools_for_llm(self):
        mcp_tools = await self.mcp_manager.get_all_tools()
        tools = []
        for tool in mcp_tools:
            # We add a prefix to identify which server the tool belongs to
            # This is a bit hacky but works for a single-session tool call
            # Or we can just use the tool name if they are unique
            tools.append({
                "type": "function",
                "function": {
                    "name": f"{tool['server']}__{tool['name']}",
                    "description": tool["description"],
                    "parameters": tool["inputSchema"]
                }
            })
        return tools

    async def chat(self, user_query: str, history: list = None):
        config = get_current_model_config()
        if not config:
            return "Please configure a model first."
        
        client = AsyncOpenAI(api_key=config.api_key, base_url=config.base_url)
        
        tools = await self.get_tools_for_llm()
        app_config = load_config()
        messages = history or []
        if app_config.system_prompt:
            messages = [{"role": "system", "content": app_config.system_prompt}] + messages
        messages.append({"role": "user", "content": user_query})
        
        # 1. Ask LLM what to do
        print("\n" + "="*50)
        print(">>> [LLM REQUEST] Full Prompt:")
        print(json.dumps(messages, indent=2, ensure_ascii=False))
        print("="*50)

        response = await client.chat.completions.create(
            model=config.name,
            messages=messages,
            tools=tools if tools else None,
            tool_choice="auto" if tools else None
        )
        
        response_message = response.choices[0].message
        print("\n<<< [LLM RESPONSE] Message:")
        print(response_message.content or "[Tool Call Requested]")
        if response_message.tool_calls:
            print(f"Tool Calls: {[tc.function.name for tc in response_message.tool_calls]}")
        print("="*50 + "\n")
        
        # Convert to dict for easier handling and serialization
        assistant_msg_dict = response_message.model_dump()
        # Some providers don't like null content in assistant messages even with tool_calls
        if assistant_msg_dict.get("content") is None:
            assistant_msg_dict["content"] = ""
        messages.append(assistant_msg_dict)
        
        # 2. Handle tool calls
        if response_message.tool_calls:
            for tool_call in response_message.tool_calls:
                # ... existing logic ...
                function_name = tool_call.function.name
                arguments = json.loads(tool_call.function.arguments)
                
                # Split function name to get server and tool name
                server_name, tool_name = function_name.split("__", 1)
                
                try:
                    tool_result = await self.mcp_manager.call_mcp_tool(server_name, tool_name, arguments)
                    # Extract text content from MCP result
                    content_list = tool_result.get("content", [])
                    text_parts = []
                    for item in content_list:
                        if isinstance(item, dict) and item.get("type") == "text":
                            text_parts.append(item.get("text", ""))
                        else:
                            text_parts.append(str(item))
                    
                    final_content = "\n".join(text_parts) if text_parts else "No result returned from tool."
                    
                    messages.append({
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "content": final_content
                    })
                except Exception as e:
                    messages.append({
                        "tool_call_id": tool_call.id,
                        "role": "tool",
                        "content": f"Error calling tool: {e}"
                    })
            
            # 3. Final response from LLM
            print("\n" + "="*50)
            print(">>> [LLM FINAL REQUEST] Full Prompt with Tool Results:")
            print(json.dumps(messages, indent=2, ensure_ascii=False))
            print("="*50)

            second_response = await client.chat.completions.create(
                model=config.name,
                messages=messages
            )
            print("\n<<< [LLM FINAL RESPONSE] Content:")
            print(second_response.choices[0].message.content)
            print("="*50 + "\n")
            return second_response.choices[0].message.content
            
        return response_message.content
