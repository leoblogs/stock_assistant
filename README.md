# Stock Agent - 股票智能分析系统

基于 LLM + MCP 协议构建的智能股票分析助手。通过自然语言与 AI 对话，即可获取实时股票行情、财务数据、技术指标分析，并以图表方式直观展示。

## 功能特性

- **自然语言交互** — 用自然语言提问，AI 自动调用合适的工具获取数据并分析
- **实时行情** — 获取 A 股实时股价、大盘指数、板块行情
- **K 线与技术分析** — K 线数据、技术指标、盘中异动
- **基本面分析** — 主营业务、经营评述、核心财务数据
- **估值与评级** — 机构评级、估值分析、杜邦分析、成长性对比
- **资金与市场** — 历史资金流向、龙虎榜、板块资金流向、宏观经济研究
- **智能评分** — 主力控盘分析、参与意愿、智能评分排行
- **数据可视化** — 股价趋势图、多数据系列对比、响应式图表、双 Y 轴支持

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.12+、FastAPI、OpenAI SDK、MCP Protocol |
| 前端 | React 19、Vite、Tailwind CSS、Recharts |
| MCP 服务 | FastMCP、Pandas、Requests |

## 项目结构

```
stock/
├── backend/                  # 后端服务（FastAPI）
│   ├── agent.py              # ReAct 模式核心代理
│   ├── config.py             # 配置加载与管理
│   ├── main.py               # API 路由入口
│   └── mcp_client.py         # MCP 客户端（stdio/HTTP）
├── frontend/                 # 前端应用（React + Vite）
│   ├── src/
│   │   ├── App.jsx           # 主应用组件
│   │   └── components/
│   │       └── StockChart.jsx
│   ├── package.json
│   └── vite.config.js
├── mcp_servers/              # MCP 工具服务
│   ├── mcp_test_tool.py      # MCP 工具测试脚本
│   └── real-time-stock-mcp-service/
│       └── src/stock_mcp/
│           ├── mcp_tools/    # 34 个股票分析工具
│           └── crawler/      # 数据爬虫
├── pyproject.toml            # 项目依赖配置（uv workspace）
├── uv.lock                   # 依赖锁定文件
├── config.example.json       # 配置模板（提交到 Git）
├── config.json               # 运行时配置（已 gitignore）
└── start.sh                  # 一键启动脚本
```

## 快速开始

### 1. 环境要求

- **Python** >= 3.12
- **Node.js** >= 18
- **uv** — Python 包管理器（[安装指南](https://docs.astral.sh/uv/getting-started/installation/)）

### 2. 配置 API Key

项目使用 `config.json` 作为运行时配置文件，该文件已被 `.gitignore` 忽略，不会提交到仓库。

首次使用时，从模板文件复制并填入你的真实配置：

```bash
cp config.example.json config.json
```

然后编辑 `config.json`，将占位符替换为你的真实信息：

```json
{
  "models": [
    {
      "name": "your-model-name",
      "api_key": "your-api-key-here",
      "base_url": "https://your-api-base-url/v3"
    }
  ],
  "mcp_servers": [
    {
      "name": "real-time-stock-mcp",
      "command": "uv",
      "args": [
        "run",
        "real-time-stock-mcp-service"
      ],
      "type": "stdio"
    }
  ],
  "current_model": "your-model-name"
}
```

**配置字段说明：**

| 字段 | 说明 |
|------|------|
| `models[].name` | 模型名称，如 `gpt-4o`、`deepseek-chat` 等 |
| `models[].api_key` | 模型服务商提供的 API Key |
| `models[].base_url` | API 接口地址，如 `https://api.openai.com/v1` |
| `current_model` | 当前使用的模型名称，需与 `models[].name` 匹配 |
| `mcp_servers` | MCP 工具服务配置，一般无需修改 |

### 3. 启动服务

#### 方式一：一键启动（推荐）

```bash
chmod +x start.sh
./start.sh
```

启动脚本会自动完成以下操作：
- `uv sync` 同步 Python 依赖（首次会自动下载 Python 3.12+）
- 启动后端服务（端口 8000）
- 安装前端 Node 依赖
- 启动前端开发服务器（端口 3000）

#### 方式二：手动分步启动

**启动后端：**

```bash
uv sync
PYTHONPATH=. uv run python -m backend.main
```

**启动前端（新终端）：**

```bash
cd frontend
npm install
npm run dev
```

### 4. 访问应用

启动完成后，浏览器打开 [http://localhost:3000](http://localhost:3000) 即可使用。

## 使用示例

```
用户：帮我查一下贵州茅台的实时股价
用户：分析一下腾讯最近的财务状况
用户：比较阿里巴巴和京东过去一年的股价走势
用户：宁德时代的机构评级怎么样
```

AI 助手会自动调用相应的 MCP 工具获取数据，进行分析并返回结果。涉及数据对比时，会自动生成可视化图表。

## 测试

运行 MCP 工具测试脚本，验证所有工具是否正常工作：

```bash
uv run python mcp_servers/mcp_test_tool.py
```

控制台会输出各工具的通过/失败状态，详细日志写入 `mcp_servers/mcp_test.log`。

## 故障排查

| 问题 | 排查方向 |
|------|----------|
| 前端页面报 `Failed to fetch config` | 确认后端服务已在 8000 端口启动 |
| MCP 工具调用失败 | 检查 `config.json` 中 MCP 服务器配置是否正确 |
| MCP 服务器启动失败 | 确认 Python >= 3.12，且已安装 `uv` |
| 模型调用无响应 | 检查 `api_key` 和 `base_url` 是否正确，网络是否可达 |

## 许可证

MIT License
