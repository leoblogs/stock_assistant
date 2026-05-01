"""
智能代理模块（流式版）

实现基于 LLM + MCP 工具调用的股票分析代理。采用 ReAct 模式：
  思考 (LLM 推理) → 行动 (调用 MCP 工具) → 观察 (获取结果) → 循环

新增功能：
  - 流式回调支持，可在各阶段发送事件
  - 中间状态反馈，提升用户体验

核心组件：
  - AgentState:   对话状态管理（消息历史、可用工具、模型配置）
  - ToolHandler:  MCP 工具的格式转换与调用代理
  - LLMClient:    LLM API 客户端封装
  - StockAgent:   顶层代理，编排完整的多轮对话流程
"""

import json
from typing import List, Dict, Any, Optional, Callable, AsyncGenerator, Tuple
from openai import AsyncOpenAI
from backend.config import load_config, get_current_model_config, get_model_config, ModelConfig
from backend.mcp_client import MCPManager
from backend.prompt_manager import PromptManager


# 流式回调类型定义
StreamCallback = Optional[Callable[[str, Dict[str, Any]], None]]


class AgentState:
    """
    对话状态容器。

    在一次 chat 调用的生命周期内保存：
    - messages:     完整的消息列表（system / user / assistant / tool）
    - tools:        经 OpenAI function calling 格式化后的工具列表
    - model_config: 当前使用的 LLM 模型配置
    - app_config:   应用全局配置
    """
    def __init__(self):
        self.messages: List[Dict[str, Any]] = []
        self.tools: List[Dict[str, Any]] = []
        self.model_config: Optional[ModelConfig] = None
        self.app_config = load_config()


class ToolHandler:
    """
    MCP 工具调用处理器。

    职责：
    1. 将 MCP 工具列表转换为 OpenAI function calling 格式（get_tools_for_llm）
    2. 解析 LLM 返回的 function call，路由到对应 MCP 服务器执行（handle_tool_call）

    工具名称约定: "{server_name}__{tool_name}"，双下划线分隔服务器与工具名。
    """
    def __init__(self, mcp_manager: MCPManager):
        self.mcp_manager = mcp_manager

    async def get_tools_for_llm(self) -> List[Dict[str, Any]]:
        """
        获取所有 MCP 工具并转换为 OpenAI function calling 格式。

        返回的每个工具格式:
        {
            "type": "function",
            "function": {
                "name": "{server}__{tool}",
                "description": "...",
                "parameters": { inputSchema }
            }
        }
        """
        try:
            mcp_tools = await self.mcp_manager.get_all_tools()
            return [
                {
                    "type": "function",
                    "function": {
                        "name": f"{tool['server']}__{tool['name']}",
                        "description": tool["description"],
                        "parameters": tool["inputSchema"]
                    }
                }
                for tool in mcp_tools
            ]
        except Exception as e:
            print(f"Error getting tools: {e}")
            return []

    async def handle_tool_call(self, function_name: str, arguments: Dict[str, Any]) -> str:
        """
        执行单次工具调用并返回文本结果。

        Args:
            function_name: "{server}__{tool}" 格式的函数名
            arguments:     工具调用参数字典

        Returns:
            MCP 返回内容中所有 text 类型项拼接的文本，供 LLM 作为 tool message 消费
        """
        try:
            # Split function name to get server and tool name
            server_name, tool_name = function_name.split("__", 1)
            tool_result = await self.mcp_manager.call_mcp_tool(server_name, tool_name, arguments)
            
            # Extract text content from MCP result
            content_list = tool_result.get("content", [])
            text_parts = []
            for item in content_list:
                if item.get("type") == "text":
                    text_parts.append(item.get("text", ""))
            return "\n".join(text_parts)
        except Exception as e:
            return f"Error calling tool {function_name}: {str(e)}"


class LLMClient:
    """
    LLM API 客户端封装。

    使用 AsyncOpenAI 客户端与兼容 OpenAI API 的模型服务通信。
    """
    def __init__(self, model_config: ModelConfig):
        self.model_config = model_config
        self.client = AsyncOpenAI(
            api_key=model_config.api_key,
            base_url=model_config.base_url
        )

    async def chat_completion(self, messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]):
        """
        执行单次 LLM 对话请求，支持 function calling。

        Args:
            messages: 消息历史
            tools:    function calling 工具列表

        Returns:
            OpenAI chat completion 响应对象
        """
        return await self.client.chat.completions.create(
            model=self.model_config.name,
            messages=messages,
            tools=tools,
            temperature=0.7
        )

    async def chat_completion_stream(self, messages: List[Dict[str, Any]], tools: List[Dict[str, Any]]):
        """
        执行流式 LLM 对话请求，支持 function calling。

        Args:
            messages: 消息历史
            tools:    function calling 工具列表

        Returns:
            Async generator of chat completion chunks
        """
        stream = await self.client.chat.completions.create(
            model=self.model_config.name,
            messages=messages,
            tools=tools,
            temperature=0.7,
            stream=True
        )
        return stream


class StockAgent:
    """
    股票分析智能代理（流式版）。

    整合 LLM 推理、MCP 工具调用和状态管理，提供端到端的对话能力。

    新增：stream_callback 回调函数，可在各阶段发送事件
    """
    def __init__(self):
        self.mcp_manager = MCPManager()
        self.prompt_manager = PromptManager()

    async def chat(self, query: str, history: Optional[List[Dict[str, Any]]] = None, stream_callback: StreamCallback = None) -> str:
        """
        执行完整的对话流程（同步版），并支持流式回调。

        流程：
        1. 初始化并加载配置
        2. 构建初始状态（system prompt + 历史消息 + 用户输入）
        3. 进入 ReAct 循环：
           - 调用 LLM 获取响应/工具调用
           - 若有工具调用，执行并观察结果
           - 若无工具调用，返回最终响应

        Args:
            query:         用户输入
            history:       可选历史消息列表
            stream_callback: 流式回调函数 (event_type, data)

        Returns:
            最终文本响应
        """
        # 使用异步生成器实现
        final_response = ""
        async for event_type, data in self.chat_stream(query, history):
            if stream_callback:
                stream_callback(event_type, data)
            if event_type == "final_response":
                final_response = data.get("content", "")
        return final_response

    async def chat_stream(self, query: str, history: Optional[List[Dict[str, Any]]] = None, model_name: Optional[str] = None) -> AsyncGenerator[Tuple[str, Dict[str, Any]], None]:
        """
        执行完整的对话流程（流式版），生成事件流。

        Args:
            query:      用户输入
            history:    可选历史消息
            model_name: 可选模型名，不传则使用 config 中的 current_model

        Yields:
            (event_type, data) 元组
        """
        # 发送开始事件
        yield "thinking", {"content": "正在初始化分析引擎..."}

        yield "thinking", {"content": "正在加载分析工具..."}

        # Step 2: 构建状态
        state = AgentState()
        state.model_config = get_model_config(model_name) if model_name else get_current_model_config()
        
        tool_handler = ToolHandler(self.mcp_manager)
        state.tools = await tool_handler.get_tools_for_llm()
        
        llm_client = LLMClient(state.model_config)

        # 构建系统提示词
        yield "thinking", {"content": "正在构建分析上下文..."}
        system_prompt = self.prompt_manager.build_system_prompt(include_chart=True)
        state.messages = [{"role": "system", "content": system_prompt}]

        # 添加历史消息
        if history:
            state.messages.extend(history)

        # 添加当前用户输入
        state.messages.append({"role": "user", "content": query})

        # Step 3: ReAct 循环
        max_iterations = 10
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            yield "thinking", {"content": f"正在思考（第 {iteration} 步）..."}

            # 调用 LLM（流式模式，实时将内容推送到前端）
            stream = await llm_client.chat_completion_stream(state.messages, state.tools)

            # 收集流式响应——边接收边推送，实现真正的实时流式输出
            full_content = ""
            full_reasoning = ""
            tool_calls = []

            async for chunk in stream:
                choice = chunk.choices[0]
                delta = choice.delta

                # 部分 LLM 提供商的流式响应可能发送 delta=None 的终止 chunk
                if delta is None:
                    continue

                # 收集模型推理内容（DeepSeek thinking mode）
                # 必须保存 reasoning_content 并在后续请求中回传
                if hasattr(delta, 'reasoning_content') and delta.reasoning_content:
                    full_reasoning += delta.reasoning_content
                    yield "reasoning", {"content": delta.reasoning_content, "done": False}

                # 实时推送文本内容（真正的流式体验）
                if delta.content:
                    full_content += delta.content
                    yield "final_response", {"content": full_content, "done": False}

                # 收集 function call
                if delta.tool_calls:
                    for tool_call_delta in delta.tool_calls:
                        while len(tool_calls) <= tool_call_delta.index:
                            tool_calls.append({
                                "id": "",
                                "type": "function",
                                "function": {
                                    "name": "",
                                    "arguments": ""
                                }
                            })
                        tc = tool_calls[tool_call_delta.index]
                        if tool_call_delta.id:
                            tc["id"] = tool_call_delta.id
                        if tool_call_delta.function:
                            if tool_call_delta.function.name:
                                tc["function"]["name"] += tool_call_delta.function.name
                            if tool_call_delta.function.arguments:
                                tc["function"]["arguments"] += tool_call_delta.function.arguments

            # 推理流结束
            if full_reasoning:
                yield "reasoning", {"content": full_reasoning, "done": True}

            # 构建完整消息追加到对话历史
            if full_content or full_reasoning or tool_calls:
                assistant_message = {
                    "role": "assistant",
                    "content": full_content if full_content else None
                }
                # DeepSeek thinking mode: 必须回传 reasoning_content
                if full_reasoning:
                    assistant_message["reasoning_content"] = full_reasoning
                if tool_calls:
                    assistant_message["tool_calls"] = tool_calls
                state.messages.append(assistant_message)

            # 检查是否有工具调用
            if not tool_calls or len(tool_calls) == 0:
                # 无工具调用，标记流式输出完成
                if full_content:
                    yield "final_response", {"content": full_content, "done": True}
                else:
                    yield "final_response", {"content": "", "done": True}
                return

            # 有工具调用，执行工具
            for tool_call in tool_calls:
                function_name = tool_call["function"]["name"]
                arguments = json.loads(tool_call["function"]["arguments"])

                # 友好的工具名称显示
                tool_display_name = self._get_tool_display_name(function_name, arguments)
                yield "tool_call", {"content": f"正在调用: {tool_display_name}"}

                # 执行工具调用
                tool_result = await tool_handler.handle_tool_call(function_name, arguments)

                # 添加工具响应消息
                state.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["id"],
                    "content": tool_result
                })

                yield "tool_result", {"content": f"获取数据完成: {tool_display_name}"}

        # 超过最大迭代次数
        yield "error", {"content": "分析过程超时，请稍后重试"}

    def _get_tool_display_name(self, function_name: str, arguments: Dict[str, Any]) -> str:
        """将工具名称转换为更友好的显示"""
        try:
            _, tool_name = function_name.split("__", 1)
            
            # 常用工具的友好名称映射
            tool_name_map = {
                "search_stock": "搜索股票",
                "get_real_time_data": "获取实时行情",
                "get_kline_data": "获取K线数据",
                "get_fundamental_data": "获取基本面数据",
                "get_financial_analysis": "获取财务分析",
                "get_valuation_data": "获取估值分析",
                "get_market_sector": "获取板块行情",
                "get_smart_review": "获取智能分析"
            }
            
            display_name = tool_name_map.get(tool_name, tool_name)
            
            # 添加参数信息
            if "stock_code" in arguments:
                display_name += f" ({arguments['stock_code']})"
            elif "keyword" in arguments:
                display_name += f" ({arguments['keyword']})"
            
            return display_name
        except:
            return function_name
