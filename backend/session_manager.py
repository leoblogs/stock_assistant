"""
会话管理模块

基于 JSON 文件的会话持久化存储，支持：
- 创建、查询、删除会话
- 会话内消息的追加与查询
- 会话标题自动生成与更新

存储路径：项目根目录下的 sessions.json
"""

import json
import os
import uuid
import threading
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

# 会话文件路径
STORAGE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "sessions.json")


def _utcnow() -> str:
    """返回 ISO 8601 格式的 UTC 时间字符串。"""
    return datetime.now(timezone.utc).isoformat()


class SessionManager:
    """会话管理器，线程安全的 JSON 文件存储。"""

    def __init__(self, storage_path: str = STORAGE_PATH):
        self._storage_path = storage_path
        self._lock = threading.Lock()
        self._ensure_storage()

    def _ensure_storage(self):
        """确保存储文件存在。"""
        if not os.path.exists(self._storage_path):
            self._write({"sessions": {}})

    def _read(self) -> dict:
        """读取完整存储数据。"""
        try:
            with open(self._storage_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if "sessions" not in data:
                    data["sessions"] = {}
                return data
        except (FileNotFoundError, json.JSONDecodeError):
            return {"sessions": {}}

    def _write(self, data: dict):
        """写入完整存储数据。"""
        with open(self._storage_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def _generate_title(self, messages: List[dict]) -> str:
        """从第一条用户消息自动生成会话标题（截取前 30 个字符）。"""
        for msg in messages:
            if msg.get("role") == "user":
                content = msg.get("content", "").strip()
                if content:
                    return content[:30] + ("..." if len(content) > 30 else "")
        return "新对话"

    # ── 公开 API ──────────────────────────────────────────────

    def create_session(self, title: str = "") -> str:
        """
        创建新会话，返回 session_id。

        如果未提供 title，初始标题为「新对话」。
        """
        session_id = str(uuid.uuid4())
        now = _utcnow()
        session = {
            "id": session_id,
            "title": title or "新对话",
            "messages": [],
            "created_at": now,
            "updated_at": now,
        }
        with self._lock:
            data = self._read()
            data["sessions"][session_id] = session
            self._write(data)
        return session_id

    def get_session(self, session_id: str) -> Optional[dict]:
        """获取指定会话的完整信息，不存在返回 None。"""
        data = self._read()
        return data["sessions"].get(session_id)

    def list_sessions(self) -> List[dict]:
        """
        列出所有会话摘要（不含完整消息列表）。

        返回按更新时间倒序排列的会话列表，每项包含：
        id, title, message_count, created_at, updated_at
        """
        data = self._read()
        sessions = []
        for sid, s in data["sessions"].items():
            sessions.append({
                "id": sid,
                "title": s.get("title", "新对话"),
                "message_count": len(s.get("messages", [])),
                "created_at": s.get("created_at", ""),
                "updated_at": s.get("updated_at", ""),
            })
        sessions.sort(key=lambda x: x["updated_at"], reverse=True)
        return sessions

    def delete_session(self, session_id: str) -> bool:
        """删除指定会话，返回是否成功。"""
        with self._lock:
            data = self._read()
            if session_id in data["sessions"]:
                del data["sessions"][session_id]
                self._write(data)
                return True
        return False

    def add_message(self, session_id: str, message: dict) -> bool:
        """
        向指定会话追加一条消息，自动更新标题和修改时间。

        message 格式: {"role": "user|assistant|system", "content": "..."}
        首次添加用户消息时，自动从该消息生成会话标题。
        """
        with self._lock:
            data = self._read()
            session = data["sessions"].get(session_id)
            if not session:
                return False

            session["messages"].append(message)
            session["updated_at"] = _utcnow()

            # 首次收到用户消息时自动更新标题
            if session["title"] == "新对话" and message.get("role") == "user":
                session["title"] = self._generate_title(session["messages"])

            self._write(data)
            return True

    def get_messages(self, session_id: str) -> List[dict]:
        """获取指定会话的所有消息，会话不存在返回空列表。"""
        session = self.get_session(session_id)
        if not session:
            return []
        return session.get("messages", [])

    def update_title(self, session_id: str, title: str) -> bool:
        """更新会话标题。"""
        with self._lock:
            data = self._read()
            session = data["sessions"].get(session_id)
            if not session:
                return False
            session["title"] = title
            session["updated_at"] = _utcnow()
            self._write(data)
            return True


# 全局单例
session_manager = SessionManager()
