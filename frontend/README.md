# 股票智能分析系统 - 前端技术文档

## 项目概述

基于 React + Vite 构建的现代化前端应用，提供聊天界面、配置管理和数据可视化功能。

## 技术架构图

### 系统架构

```mermaid
graph TB
    User[用户] --> Browser[浏览器]
    
    subgraph "前端应用"
        Browser -->|加载| App[App 主组件]
        App -->|管理状态| State[State Hooks]
        App -->|渲染消息| Chat[聊天界面]
        App -->|渲染图表| StockChart[StockChart 组件]
        App -->|管理设置| Settings[设置面板]
        
        Chat -->|用户消息| UserMsg[用户消息组件]
        Chat -->|助手消息| BotMsg[助手消息组件]
        BotMsg -->|解析内容| MessageContent[消息内容解析器]
        
        Settings -->|编辑配置| ConfigForm[配置表单]
        ConfigForm -->|模型配置| ModelConfig[模型配置]
        ConfigForm -->|MCP配置| MCPServerConfig[MCP服务器配置]
    end
    
    subgraph "API 通信"
        App -->|HTTP请求| API[后端 API]
        API -->|聊天| ChatAPI[POST /chat]
        API -->|配置| ConfigAPI[GET/POST /config]
        API -->|健康| HealthAPI[GET /health]
    end
    
    MessageContent -->|渲染图表| Recharts[Recharts 图表库]
```

### 组件层次结构

```mermaid
graph TB
    App[App.jsx] -->|管理状态| Hooks[React Hooks]
    App -->|渲染布局| Layout[整体布局]
    
    Layout -->|顶部| Header[Header 头部]
    Layout -->|主体| Main[主内容区]
    Layout -->|侧边栏| Sidebar[设置侧边栏]
    
    Main -->|消息列表| MessageList[消息列表]
    Main -->|输入区| InputArea[输入区域]
    
    MessageList -->|消息项| MessageItem[消息项]
    MessageItem -->|用户消息| UserMessage[用户消息]
    MessageItem -->|助手消息| BotMessage[助手消息]
    
    BotMessage -->|内容解析| MessageContent[消息内容解析器]
    MessageContent -->|文本| TextContent[文本内容]
    MessageContent -->|图表| StockChart[StockChart 组件]
    
    StockChart -->|图表库| Recharts[Recharts]
    
    Sidebar -->|设置表单| SettingsForm[设置表单]
    SettingsForm -->|模型配置| ModelConfig[模型配置]
    SettingsForm -->|MCP配置| MCPServerConfig[MCP服务器配置]
    SettingsForm -->|保存按钮| SaveBtn[保存按钮]
```

## 数据流架构

### 用户交互流程

```mermaid
sequenceDiagram
    participant User as 用户
    participant UI as 界面组件
    participant State as 状态管理
    participant API as API调用
    participant Backend as 后端服务

    User->>UI: 输入查询
    UI->>State: 更新输入内容
    User->>UI: 点击发送
    UI->>State: 添加用户消息
    UI->>State: 设置 loading=true
    State->>API: 发送 POST /chat
    API->>Backend: HTTP请求
    
    Backend-->>API: 返回响应
    API-->>State: 设置 loading=false
    State->>State: 添加助手消息
    UI->>UI: 重新渲染
    UI-->>User: 显示回复
    
    Note over UI, State: 如回复包含图表数据
    UI->>MessageContent: 解析内容
    MessageContent->>StockChart: 渲染图表
    StockChart->>UI: 显示图表
```

### 配置管理流程

```mermaid
flowchart LR
    Load[加载配置] -->|GET /config| ConfigState[配置状态]
    ConfigState -->|渲染| SettingsUI[设置界面]
    SettingsUI -->|用户编辑| UpdateState[更新状态]
    UpdateState -->|点击保存| Save[保存配置]
    Save -->|POST /config| Backend[后端服务]
    Backend -->|成功| ShowSuccess[显示成功提示]
    ShowSuccess -->|关闭设置| CloseUI[关闭侧边栏]
```

## 目录结构

```
frontend/
├── src/
│   ├── components/
│   │   └── StockChart.jsx   # 股票图表组件
│   ├── App.jsx              # 主应用组件
│   ├── main.jsx             # 应用入口
│   └── index.css            # 样式文件
├── index.html               # HTML 模板
├── package.json             # 依赖配置
├── vite.config.js           # Vite 配置
├── tailwind.config.js       # Tailwind 配置
├── postcss.config.js        # PostCSS 配置
└── README.md                # 本文档
```

## 核心组件

### 1. App 主组件 ([App.jsx](src/App.jsx))

```mermaid
classDiagram
    class App {
        +State messages
        +State input
        +State loading
        +State showSettings
        +State config
        +handleSendMessage()
        +fetchConfig()
        +handleSaveConfig()
    }
    
    class MessageContent {
        +content
        +render()
        +parseChartConfig()
    }
    
    App *-- MessageContent
    App *-- StockChart
```

**主要状态：**
```javascript
const [messages, setMessages] = useState([])      // 聊天消息
const [input, setInput] = useState('')             // 输入内容
const [loading, setLoading] = useState(false)     // 加载状态
const [showSettings, setShowSettings] = useState(false)  // 设置面板显示
const [config, setConfig] = useState(null)         // 配置数据
```

### 2. StockChart 组件 ([StockChart.jsx](src/components/StockChart.jsx))

基于 Recharts 的股票图表组件。

```mermaid
flowchart LR
    Input[输入数据] -->|data, series, title| Process[数据处理]
    Process -->|渲染| LineChart[LineChart 组件]
    LineChart -->|坐标轴| XAxis[XAxis]
    LineChart -->|坐标轴| YAxis[YAxis left]
    LineChart -->|坐标轴| YAxis2[YAxis right]
    LineChart -->|网格| Grid[CartesianGrid]
    LineChart -->|提示| Tooltip[Tooltip]
    LineChart -->|图例| Legend[Legend]
    
    LineChart -->|数据线| Lines[多条 Line 组件]
    Lines -->|颜色配置| Color[自定义颜色]
    Lines -->|数据绑定| DataKey[dataKey]
```

**图表数据格式：**
```javascript
{
  "title": "图表标题",
  "series": [
    {
      "key": "price",
      "name": "股价",
      "yAxisId": "left",
      "color": "#3b82f6"
    }
  ],
  "data": [
    { "date": "2024-01", "price": 100 },
    { "date": "2024-02", "price": 120 }
  ]
}
```

## 技术栈

| 技术 | 版本 | 用途 |
|------|------|------|
| React | 19 | UI 框架 |
| Vite | 最新 | 构建工具 |
| Tailwind CSS | 最新 | 样式框架 |
| Recharts | 最新 | 图表库 |
| Lucide React | 最新 | 图标库 |
| clsx | 最新 | 类名工具 |
| tailwind-merge | 最新 | 类名合并 |

## API 通信

### 聊天接口

```javascript
const handleSendMessage = async () => {
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        query: input,
        history: messages.map(m => ({
          role: m.role === 'user' ? 'user' : 'assistant',
          content: m.content
        }))
      })
    });
    
    const data = await response.json();
    setMessages([...newMessages, { role: 'bot', content: data.response }]);
  } catch (error) {
    console.error('Error:', error);
  }
};
```

### 配置接口

```javascript
// 获取配置
const fetchConfig = async () => {
  const response = await fetch('/api/config');
  const data = await response.json();
  setConfig(data);
};

// 保存配置
const handleSaveConfig = async () => {
  await fetch('/api/config', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(config)
  });
};
```

## 消息渲染流程

### 消息内容解析

```mermaid
flowchart TD
    Input[消息内容字符串] --> Split[按图表标签分割]
    
    Split -->|文本部分| Text[渲染文本]
    Split -->|图表部分| ParseJSON[尝试解析 JSON]
    
    ParseJSON -->|成功| RenderChart[渲染 StockChart]
    ParseJSON -->|失败| ShowError[显示错误提示]
    
    RenderChart --> Output[组合输出]
    Text --> Output
```

**代码实现：**
```javascript
const MessageContent = ({ content }) => {
  if (!content) return null;
  
  const parts = content.split(/```chart([\s\S]*?)```/);
  if (parts.length === 1) {
    return <div className="whitespace-pre-wrap">{content}</div>;
  }
  
  return (
    <div className="flex flex-col gap-4">
      {parts.map((part, i) => {
        if (i % 2 === 1) {
          try {
            const chartConfig = JSON.parse(part);
            return <StockChart key={i} data={chartConfig.data} ... />;
          } catch (e) {
            return <pre key={i} className="text-red-500">Invalid chart data</pre>;
          }
        }
        return <div key={i} className="whitespace-pre-wrap">{part}</div>;
      })}
    </div>
  );
};
```

## 样式架构

### Tailwind CSS 配置

项目使用 Tailwind CSS 进行样式管理。

```mermaid
flowchart LR
    Config[tailwind.config.js] -->|主题| Theme[自定义主题]
    Config -->|内容路径| Content[内容文件路径]
    
    CSS[index.css] -->|导入| Tailwind[@tailwind directives]
    
    React[React组件] -->|使用类名| Classnames[Tailwind类名]
    Classnames -->|合并| TailwindMerge[tailwind-merge]
    TailwindMerge -->|输出| DOM[DOM样式]
```

### 组件样式示例

```javascript
// 聊天消息样式
<div className={`max-w-[80%] rounded-2xl px-4 py-2 flex gap-3 ${
  role === 'user' ? 'bg-blue-600 text-white' : 'bg-white text-gray-800 shadow-sm'
}`}>
```

## 开发说明

### 启动开发环境

```bash
# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

### 生产构建

```bash
# 构建生产版本
npm run build

# 预览构建结果
npm run preview
```

### 开发工具

- **Vite**: 快速的 HMR 和构建
- **React DevTools**: 组件调试
- **Tailwind IntelliSense**: 类名自动补全

## 组件扩展

### 添加新组件

1. 在 `src/components/` 创建新文件
2. 在 `App.jsx` 导入和使用
3. 使用 Tailwind CSS 进行样式开发

### 自定义图表

```javascript
import { BarChart, PieChart, AreaChart } from 'recharts';

// 在 StockChart 中添加新图表类型
const StockChart = ({ data, series, title, type = 'line' }) => {
  if (type === 'bar') {
    return <BarChart data={data} ... />;
  }
  // 默认 LineChart
};
```

## 性能优化

### 1. 组件优化

```javascript
// 使用 useMemo 缓存计算结果
import { useMemo } from 'react';

const MemoizedChart = useMemo(() => (
  <StockChart data={data} series={series} title={title} />
), [data, series, title]);
```

### 2. 虚拟滚动

对于大量消息列表，考虑使用虚拟滚动：

```javascript
import { FixedSizeList as List } from 'react-window';

const MessageList = ({ messages }) => (
  <List height={600} itemCount={messages.length} itemSize={100}>
    {({ index, style }) => <div style={style}>{messages[index]}</div>}
  </List>
);
```

### 3. 图片懒加载

```javascript
// 使用原生懒加载
<img src="..." loading="lazy" alt="..." />
```

## 部署说明

### 静态部署

```bash
# 构建
npm run build

# dist 目录可部署到任何静态服务器
```

### 与后端集成

前端通常与后端部署在同一个服务器，使用反向代理：

```nginx
server {
    location / {
        root /path/to/frontend/dist;
        try_files $uri $uri/ /index.html;
    }
    
    location /api {
        proxy_pass http://localhost:8000;
    }
}
```

## 安全建议

1. **XSS 防护**：对用户输入进行适当的转义
2. **CSP 配置**：配置 Content Security Policy
3. **HTTPS**：生产环境使用 HTTPS
4. **输入验证**：在发送 API 请求前验证输入

## 常见问题

### Q: 图表不显示？

A: 检查图表数据格式是否正确，确保 data 和 series 字段符合要求。

### Q: 样式不生效？

A: 检查 Tailwind 配置的内容路径，确保包含所有组件文件。

### Q: 如何添加新的图表类型？

A: 在 StockChart 组件中引入 Recharts 的其他图表组件，如 BarChart、PieChart 等。

### Q: API 请求失败？

A: 检查后端服务是否运行，以及 API 地址是否正确配置。
