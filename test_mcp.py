import asyncio
from backend.mcp_client import MCPManager

async def test_mcp_connection():
    mcp_manager = MCPManager()
    
    # Test getting all tools
    print("Testing get_all_tools...")
    try:
        tools = await mcp_manager.get_all_tools()
        print(f"Found {len(tools)} tools:")
        for tool in tools:
            print(f"  - {tool['server']}__{tool['name']}: {tool['description']}")
    except Exception as e:
        print(f"Error getting tools: {e}")
    
    # Test calling a simple tool
    print("\nTesting call_mcp_tool...")
    try:
        result = await mcp_manager.call_mcp_tool(
            "real-time-stock-mcp",
            "search_stock",
            {"query": "阿里巴巴"}
        )
        print(f"Tool result: {result}")
    except Exception as e:
        print(f"Error calling tool: {e}")

if __name__ == "__main__":
    asyncio.run(test_mcp_connection())
