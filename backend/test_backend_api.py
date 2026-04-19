#!/usr/bin/env python3
"""
测试后端 API 是否正常工作
"""

import asyncio
import sys
import os

# 获取项目根目录（因为这个文件在 backend/ 目录下）
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
sys.path.insert(0, PROJECT_ROOT)

from backend.agent import StockAgent


async def test_agent():
    print("=" * 60)
    print("1. 测试 StockAgent")
    print("=" * 60)
    
    agent = StockAgent()
    
    print("\n[1] 初始化成功")
    
    # 测试简单的对话
    print("\n[2] 测试简单对话...")
    try:
        response = await agent.chat("你好")
        print(f"✅ 对话成功！响应:")
        print(f"{response}")
    except Exception as e:
        print(f"❌ 对话失败: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_agent())
