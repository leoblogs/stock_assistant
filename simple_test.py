import asyncio
import sys
import os

# Add the project root to the Python path
sys.path.insert(0, os.path.abspath('.'))

from backend.mcp_client import MCPManager
from backend.config import load_config

async def test_simple():
    print("Loading config...")
    config = load_config()
    print(f"Config loaded with {len(config.mcp_servers)} MCP servers")
    for server in config.mcp_servers:
        print(f"  - {server.name}: {server.type} - {server.command} {' '.join(server.args)}")

if __name__ == "__main__":
    asyncio.run(test_simple())
