"""
API 入口模块（流式版）

基于 FastAPI 的 Web 服务，提供以下接口：
  - GET  /health  — 健康检查
  - POST /chat    — 智能对话（流式输出）
  - GET  /config  — 获取当前应用配置
  - POST /config  — 更新应用配置
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import json

from backend.config import load_config, save_config, AppConfig, ModelConfig, MCPServerConfig
from backend.agent import StockAgent

app = FastAPI()

# 添加 CORS 中间件，允许前端跨域请求
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局代理实例，在应用生命周期内复用
agent = StockAgent()


class ChatRequest(BaseModel):
    """对话请求体：包含用户查询和可选的历史消息。"""
    query: str
    history: Optional[List[dict]] = None


# 事件类型
class EventType:
    THINKING = "thinking"           # 正在思考/规划
    TOOL_CALL = "tool_call"         # 正在调用工具
    TOOL_RESULT = "tool_result"     # 工具返回结果
    FINAL_RESPONSE = "final_response"  # 最终响应
    ERROR = "error"                 # 错误


def create_event(event_type: str, data: dict) -> str:
    """创建 SSE 格式的事件"""
    return f"data: {json.dumps({'type': event_type, 'data': data}, ensure_ascii=False)}\n\n"


async def chat_stream_generator(query: str, history: Optional[List[dict]] = None):
    """流式对话生成器"""
    try:
        async for event_type, data in agent.chat_stream(query, history):
            yield create_event(event_type, data)
    except Exception as e:
        yield create_event(EventType.ERROR, {
            "content": str(e)
        })


@app.get("/health")
async def health():
    """健康检查接口，用于探活。"""
    return {"status": "ok"}


@app.post("/chat")
async def chat(request: ChatRequest):
    """智能对话接口：流式输出。"""
    try:
        return StreamingResponse(
            chat_stream_generator(request.query, request.history),
            media_type="text/event-stream"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/config")
async def get_config():
    """获取当前应用配置（模型、MCP 服务器、系统提示词等）。"""
    return load_config()


@app.post("/config")
async def update_config(config: AppConfig):
    """更新应用配置并持久化到 config.json。"""
    save_config(config)
    return {"status": "success"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
