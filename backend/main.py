"""
API 入口模块（流式版 + 会话管理）

基于 FastAPI 的 Web 服务，提供以下接口：
  - GET  /health           — 健康检查
  - POST /chat             — 智能对话（流式输出，支持会话上下文）
  - GET  /config           — 获取当前应用配置
  - POST /config           — 更新应用配置
  - POST /sessions         — 创建新会话
  - GET  /sessions         — 列出所有会话
  - GET  /sessions/{id}    — 获取会话详情（含消息列表）
  - PATCH /sessions/{id}   — 更新会话标题
  - DELETE /sessions/{id}  — 删除会话
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import json

from backend.config import load_config, save_config, AppConfig, ModelConfig, MCPServerConfig
from backend.agent import StockAgent
from backend.session_manager import session_manager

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
    """对话请求体：用户查询、会话 ID、可选模型和历史。"""
    query: str
    session_id: Optional[str] = None      # 关联的会话 ID
    model: Optional[str] = None           # 模型名称（不传则用 config 中的 current_model）
    history: Optional[List[dict]] = None  # 可选历史消息（无会话时使用）


class UpdateSessionRequest(BaseModel):
    """更新会话请求体。"""
    title: str


# 事件类型
class EventType:
    REASONING = "reasoning"             # 模型推理/思考链（DeepSeek thinking mode）
    THINKING = "thinking"               # Agent 正在思考/规划
    TOOL_CALL = "tool_call"             # 正在调用工具
    TOOL_RESULT = "tool_result"         # 工具返回结果
    FINAL_RESPONSE = "final_response"   # 最终响应
    ERROR = "error"                     # 错误


def create_event(event_type: str, data: dict) -> str:
    """创建 SSE 格式的事件"""
    return f"data: {json.dumps({'type': event_type, 'data': data}, ensure_ascii=False)}\n\n"


async def chat_stream_generator(query: str, session_id: Optional[str] = None, history: Optional[List[dict]] = None, model: Optional[str] = None):
    """
    流式对话生成器。

    当提供 session_id 时：
      - 自动从会话中加载历史消息作为上下文
      - 完成后将用户消息和助手回复写入会话
    """
    # 立即保存用户消息到会话
    if session_id:
        session_manager.add_message(session_id, {"role": "user", "content": query})

    final_content = ""
    thinking_items = []
    reasoning_buffer = ""
    reasoning_content = ""

    try:
        async for event_type, data in agent.chat_stream(query, history, model_name=model):
            if event_type == "final_response":
                final_content = data.get("content", "")
            elif event_type == "reasoning":
                if data.get("done"):
                    if reasoning_buffer:
                        thinking_items.append({"type": "reasoning", "content": reasoning_buffer})
                    reasoning_buffer = ""
                else:
                    reasoning_buffer += data.get("content", "")
                    reasoning_content += data.get("content", "")
            elif event_type in ("thinking", "tool_call", "tool_result"):
                thinking_items.append({"type": event_type, "content": data.get("content", "")})
            yield create_event(event_type, data)

        if reasoning_buffer:
            thinking_items.append({"type": "reasoning", "content": reasoning_buffer})

        # 完成后保存助手回复（含思考过程和 DeepSeek reasoning_content）
        if session_id and final_content:
            msg = {"role": "assistant", "content": final_content}
            if thinking_items:
                msg["thinking_items"] = thinking_items
            if reasoning_content:
                msg["reasoning_content"] = reasoning_content
            session_manager.add_message(session_id, msg)
    except Exception as e:
        yield create_event(EventType.ERROR, {"content": str(e)})


# ── 会话管理接口 ──────────────────────────────────────────────
# 注意：Vite dev proxy 将 /api/* 重写为 /*，因此后端路由不加 /api 前缀。

@app.post("/sessions")
async def create_session():
    """创建新会话，返回会话 ID。"""
    session_id = session_manager.create_session()
    session = session_manager.get_session(session_id)
    return session


@app.get("/sessions")
async def list_sessions():
    """列出所有会话（摘要信息，不含消息详情）。"""
    return session_manager.list_sessions()


@app.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """获取指定会话详情，包含完整消息列表。"""
    session = session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@app.patch("/sessions/{session_id}")
async def update_session(session_id: str, request: UpdateSessionRequest):
    """更新会话标题。"""
    ok = session_manager.update_title(session_id, request.title)
    if not ok:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "success"}


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """删除指定会话。"""
    ok = session_manager.delete_session(session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "success"}


# ── 核心接口 ──────────────────────────────────────────────────

@app.get("/health")
async def health():
    """健康检查接口，用于探活。"""
    return {"status": "ok"}


@app.post("/chat")
async def chat(request: ChatRequest):
    """
    智能对话接口：流式输出。

    支持两种模式：
    1. 会话模式（推荐）：提供 session_id，自动从会话加载历史上下文，
       完成后将消息持久化到会话。
    2. 无状态模式：提供 history，不关联会话（向后兼容）。
    """
    # 确定使用的历史消息
    history = request.history
    if request.session_id:
        session = session_manager.get_session(request.session_id)
        if session:
            # 使用会话中的消息作为上下文
            history = session.get("messages", [])

    return StreamingResponse(
        chat_stream_generator(request.query, request.session_id, history, request.model),
        media_type="text/event-stream"
    )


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
