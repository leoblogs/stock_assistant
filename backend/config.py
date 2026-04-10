import json
import os
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config.json")

class ModelConfig(BaseModel):
    name: str
    api_key: str
    base_url: Optional[str] = None

class MCPServerConfig(BaseModel):
    name: str
    command: Optional[str] = None
    args: List[str] = Field(default_factory=list)
    type: Optional[str] = "stdio"
    url: Optional[str] = None
    headers: Optional[Dict[str, str]] = None
    tools: Optional[List[Dict[str, Any]]] = None

class AppConfig(BaseModel):
    models: List[ModelConfig]
    mcp_servers: List[MCPServerConfig]
    current_model: str
    system_prompt: Optional[str] = None

def load_config() -> AppConfig:
    if not os.path.exists(CONFIG_PATH):
        # Default config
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
    with open(CONFIG_PATH, "w") as f:
        json.dump(config.model_dump(), f, indent=2)

def get_current_model_config() -> Optional[ModelConfig]:
    config = load_config()
    for model in config.models:
        if model.name == config.current_model:
            return model
    return None
