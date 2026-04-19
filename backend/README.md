# 股票智能分析系统 - 后端技术文档

## 项目概述

基于 FastAPI 构建的高性能后端服务，提供 LLM 对话、MCP 工具调用和配置管理功能。

## 技术架构图

### 系统架构

```mermaid
graph TB
    Client[前端应用] -->|HTTP/JSON| API[FastAPI 接口层]
    
    subgraph "后端服务"
        API -->|调用| Agent[StockAgent 代理层]
        Agent -->|管理| State[AgentState 状态管理]
        Agent -->|工具调用| ToolHandler[ToolHandler 工具处理器]
        Agent -->|LLM 交互| LLMClient[LLMClient 大模型客户端]
        
        ToolHandler -->|MCP 协议| MCPManager[MCPManager MCP 管理器]
        LLMClient -->|OpenAI API| Model[LLM 模型服务]
        
        API -->|读写| Config[配置管理]
        MCPManager -->|进程通信| MCPServer[MCP 服务器]
    end
    
    MCPServer -->|网络爬虫| StockData[股票数据源]
    Config -->|JSON文件| ConfigFile[config.json]
```

### 请求处理流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant Frontend as 前端
    participant API as FastAPI
    participant Agent as StockAgent
    participant LLM as LLMClient
    participant MCP as MCPManager
    participant Server as MCP服务器

    User->>Frontend: 发送查询
    Frontend->>API: POST /chat
    API->>Agent: agent.chat(query, history)
    
    activate Agent
    Agent->>Agent: 初始化状态和工具
    Agent->>MCP: 获取可用工具列表
    MCP-->>Agent: 返回工具元数据
    
    loop 工具调用循环
        Agent->>LLM: 发送提示 + 历史记录 + 工具
        LLM-->>Agent: 返回响应（可能包含工具调用）
        
        alt 需要工具调用
            Agent->>MCP: 调用 MCP 工具
            MCP->>Server: 启动进程并调用工具
            Server-->>MCP: 返回工具执行结果
            MCP-->>Agent: 返回工具结果
            Agent->>Agent: 将工具结果添加到对话历史
        else 不需要工具调用
            Agent-->>API: 返回最终响应
        end
    end
    
    API-->>Frontend: {"response": "..."}
    Frontend-->>User: 显示结果
    
    deactivate Agent
```

## 目录结构

```
backend/
├── __init__.py
├── main.py              # FastAPI 入口文件
├── agent.py             # StockAgent 核心代理
├── config.py            # 配置管理模块
├── mcp_client.py        # MCP 客户端实现
├── requirements.txt     # Python 依赖
└── README.md            # 本文档
```

## 核心模块

### 1. FastAPI 服务层 ([main.py](main.py))

提供 RESTful API 接口，处理前端请求。

```python
@app.get("/health")          # 健康检查
@app.post("/chat")           # 聊天接口
@app.get("/config")          # 获取配置
@app.post("/config")         # 更新配置
```

### 2. StockAgent 代理层 ([agent.py](agent.py))

核心代理类，管理对话流程和工具调用。

```mermaid
classDiagram
    class StockAgent {
        -MCPManager mcp_manager
        -ToolHandler tool_handler
        -LLMClient llm_client
        +chat(query, history) string
    }
    
    class AgentState {
        +List messages
        +List tools
        +ModelConfig model_config
    }
    
    class ToolHandler {
        +get_tools_for_llm() List
        +handle_tool_call(name, args) string
    }
    
    class LLMClient {
        -AsyncOpenAI client
        +generate_response(messages, tools) (response, has_tools)
    }
    
    StockAgent *-- AgentState
    StockAgent *-- ToolHandler
    StockAgent *-- LLMClient
```

### 3. MCP 客户端 ([mcp_client.py](mcp_client.py))

管理 MCP 服务器的通信，支持两种模式：

```mermaid
flowchart LR
    Start[MCPManager 调用工具] --> Mode{服务器类型}
    
    Mode -->|stdio| Local[本地进程模式]
    Local --> Process[启动子进程]
    Process --> Stdio[通过 stdio 通信]
    Stdio --> JSON[解析 JSON-RPC 消息]
    
    Mode -->|streamable_http| Remote[HTTP 模式]
    Remote --> HTTP[发送 HTTP 请求]
    HTTP --> Session[管理会话 ID]
    
    JSON --> Result[返回结果]
    Session --> Result
```

### 4. 配置管理 ([config.py](config.py))

基于 Pydantic 的类型安全配置管理。

```mermaid
classDiagram
    class AppConfig {
        +List~ModelConfig~ models
        +List~MCPServerConfig~ mcp_servers
        +string current_model
    }
    
    class ModelConfig {
        +string name
        +string api_key
        +string base_url
    }
    
    class MCPServerConfig {
        +string name
        +string command
        +List args
        +string type
        +string url
        +Dict headers
    }
    
    AppConfig *-- ModelConfig
    AppConfig *-- MCPServerConfig
```

## 数据流架构

### 完整数据流程

```mermaid
flowchart TD
    Input[用户输入] -->|query, history| Chat[POST /chat]
    
    Chat -->|初始化| Agent[StockAgent]
    
    Agent -->|加载配置| Config[config.json]
    Config -->|模型配置| LLM[LLMClient]
    Config -->|MCP 配置| MCP[MCPManager]
    
    Agent -->|获取工具| MCP
    MCP -->|启动进程| Server[MCP服务器]
    Server -->|返回工具| Tools[工具列表]
    Tools --> Agent
    
    Agent -->|构建提示| Prompt[系统提示 + 历史 + 查询]
    Prompt --> LLM
    
    LLM -->|响应| Response{是否需要工具}
    
    Response -->|否| Output[返回用户]
    Response -->|是| ToolCall[调用工具]
    
    ToolCall -->|发送请求| MCP
    MCP -->|启动进程| Server
    Server -->|执行工具| Crawler[股票爬虫]
    Crawler -->|获取数据| DataSource[数据源]
    
    DataSource -->|原始数据| Server
    Server -->|格式化结果| MCP
    MCP -->|返回结果| Agent
    
    Agent -->|添加到历史| Loop[循环]
    Loop --> LLM
```

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.9+ | 主要编程语言 |
| FastAPI | 最新 | Web 框架 |
| Uvicorn | 最新 | ASGI 服务器 |
| Pydantic | 最新 | 数据验证和序列化 |
| OpenAI SDK | 最新 | LLM API 客户端 |
| Asyncio | 标准库 | 异步编程 |
| JSON-RPC | 2.0 | MCP 通信协议 |

## API 接口文档

### 1. 健康检查

```
GET /health
```

**响应：**
```json
{
  "status": "ok"
}
```

### 2. 聊天接口

```
POST /chat
Content-Type: application/json
```

**请求体：**
```json
{
  "query": "腾讯股价怎么样？",
  "history": [
    {
      "role": "user",
      "content": "你好"
    },
    {
      "role": "assistant",
      "content": "你好！有什么可以帮你？"
    }
  ]
}
```

**响应：**
```json
{
  "response": "腾讯控股（00700）今日股价..."
}
```

### 3. 配置接口

```
GET /config
POST /config
Content-Type: application/json
```

**配置结构：**
```json
{
  "models": [...],
  "mcp_servers": [...],
  "current_model": "gpt-4o"
}
```

## 部署说明

### 本地开发

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python main.py
```

### 生产部署

```bash
# 使用 Uvicorn 生产级服务器
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 4

# 或使用 Gunicorn + UvicornWorker
gunicorn backend.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8000
```

## 监控和调试

### 日志输出

后端包含详细的日志输出，便于调试：

```
[LLM REQUEST] 完整请求
[LLM RESPONSE] 响应内容
[MCP CALL] 工具调用
[MCP OUTPUT] 工具结果
```

### 测试工具

项目提供了测试脚本用于验证功能：

- [combined_mcp_test.py](../combined_mcp_test.py) - 综合 MCP 测试
- [start_and_test_mcp.py](../start_and_test_mcp.py) - 启动和测试 MCP

## 性能优化建议

1. **连接池**：配置数据库和 API 连接池
2. **缓存**：对频繁访问的股票数据进行缓存
3. **异步处理**：充分利用 FastAPI 的异步特性
4. **日志级别**：生产环境调整为 INFO 或 WARNING

## 安全注意事项

1. **API 密钥保护**：使用环境变量存储敏感信息
2. **CORS 配置**：生产环境限制允许的来源
3. **输入验证**：所有输入都经过严格验证
4. **速率限制**：防止 API 滥用
5. **HTTPS**：生产环境强制使用 HTTPS

## 扩展功能

### 添加新工具

在 MCP 服务器中添加工具，后端会自动发现和使用。

### 自定义代理逻辑

继承或修改 `StockAgent` 类以扩展功能。

## 常见问题

### Q: 如何添加新的 LLM 模型？

A: 在 config.json 的 models 数组中添加新模型配置。

### Q: MCP 服务器连接失败怎么办？

A: 检查命令路径、权限和 Python 版本（需要 3.12+）。

### Q: 工具调用超时如何处理？

A: 在 MCP 服务器配置中调整超时参数，或优化工具执行速度。
