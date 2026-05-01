"""
配置管理模块

负责应用配置的数据模型定义、加载与持久化。
配置文件为项目根目录下的 config.json，包含 LLM 模型配置、MCP 服务器配置等。
"""

import json
import os
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

# 配置文件路径，指向项目根目录下的 config.json
CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")


class ModelConfig(BaseModel):
    """LLM 模型配置，定义模型名称、API 密钥和接口地址。"""
    name: str                        # 模型名称 / 端点 ID
    api_key: str                     # API 密钥
    base_url: Optional[str] = None   # API 基础地址（兼容 OpenAI 接口的第三方服务）


class MCPServerConfig(BaseModel):
    """MCP 服务器配置，支持 stdio 和 streamable_http 两种传输方式。"""
    name: str                                           # 服务器唯一标识
    command: Optional[str] = None                       # stdio 模式启动命令（如 "uv"）
    args: List[str] = Field(default_factory=list)       # 启动命令参数
    type: Optional[str] = "stdio"                       # 传输类型: "stdio" | "streamable_http"
    url: Optional[str] = None                           # streamable_http 模式的远程 URL
    headers: Optional[Dict[str, str]] = None            # HTTP 请求自定义头（如 Authorization）
    tools: Optional[List[Dict[str, Any]]] = None        # 静态声明的工具列表（可选，跳过远程发现）


class AppConfig(BaseModel):
    """应用全局配置，聚合模型和 MCP 服务器。"""
    models: List[ModelConfig]               # 可用的 LLM 模型列表
    mcp_servers: List[MCPServerConfig]      # MCP 服务器列表
    current_model: str                      # 当前选用的模型名称


def load_config() -> AppConfig:
    """从 config.json 加载配置，若文件不存在则创建默认配置并返回。"""
    if not os.path.exists(CONFIG_PATH):
        config = AppConfig(
            models=[ModelConfig(name="gpt-4o", api_key="sk-...")],
            mcp_servers=[],
            current_model="gpt-4o"
        )
        save_config(config)
        return config
    
    with open(CONFIG_PATH, "r") as f:
        return AppConfig(**json.load(f))


def save_config(config: AppConfig):
    """将配置对象序列化后写入 config.json。"""
    with open(CONFIG_PATH, "w") as f:
        json.dump(config.model_dump(), f, indent=2)


def get_current_model_config() -> Optional[ModelConfig]:
    """获取当前选用的模型配置，若未找到匹配模型则返回 None。"""
    config = load_config()
    for model in config.models:
        if model.name == config.current_model:
            return model
    return None


def get_model_config(name: str) -> Optional[ModelConfig]:
    """按名称查找模型配置，未找到返回 None。"""
    config = load_config()
    for model in config.models:
        if model.name == name:
            return model
    return None
