"""
Prompt 管理模块

负责管理和组装 agent 的 prompt，支持：
- 从 Markdown 文件读取 pre_system_prompt
- 灵活的 prompt 组装和拼接
"""

import os
from typing import Optional
from backend.config import load_config


class PromptManager:
    """
    Prompt 管理器。
    
    负责组装完整的系统提示词，包括：
    - 从 MD 文件读取的 pre_system_prompt（前缀）
    - 额外的指令（如图表输出）
    """
    
    def __init__(self, prompt_dir: Optional[str] = None):
        """
        初始化 Prompt 管理器。
        
        Args:
            prompt_dir: 存放 prompt 文件的目录，默认为项目根目录下的 prompts 文件夹
        """
        self.config = load_config()
        self.prompt_dir = prompt_dir or self._get_default_prompt_dir()
        self._ensure_prompt_dir()
        
        # 缓存已加载的 prompt
        self._prompt_cache: dict[str, str] = {}
    
    def _get_default_prompt_dir(self) -> str:
        """获取默认的 prompt 目录。"""
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(backend_dir, "prompts")
    
    def _ensure_prompt_dir(self):
        """确保 prompt 目录存在。"""
        if not os.path.exists(self.prompt_dir):
            os.makedirs(self.prompt_dir, exist_ok=True)
    
    def load_prompt_from_file(self, filename: str) -> str:
        """
        从文件加载 prompt 内容。
        
        Args:
            filename: prompt 文件名（不含路径）
            
        Returns:
            prompt 内容字符串
        """
        # 检查缓存
        if filename in self._prompt_cache:
            return self._prompt_cache[filename]
        
        filepath = os.path.join(self.prompt_dir, filename)
        
        if not os.path.exists(filepath):
            # 如果文件不存在，返回空字符串
            print(f"[WARNING] Prompt file not found: {filepath}")
            return ""
        
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()
            
            # 缓存结果
            self._prompt_cache[filename] = content
            return content
        except Exception as e:
            print(f"[ERROR] Failed to load prompt from {filepath}: {e}")
            return ""
    
    def get_pre_system_prompt(self) -> str:
        """
        获取 pre_system_prompt，从 pre_system_prompt.md 文件读取。
        
        Returns:
            pre_system_prompt 内容
        """
        return self.load_prompt_from_file("pre_system_prompt.md")
    
    def get_chart_instruction(self) -> str:
        """
        获取图表输出指令，从 chart_instruction.md 文件读取。
        
        Returns:
            图表输出指令内容
            
        Raises:
            FileNotFoundError: 如果 chart_instruction.md 文件不存在
        """
        chart_instruction = self.load_prompt_from_file("chart_instruction.md")
        
        # 如果文件不存在，直接报错
        if not chart_instruction:
            raise FileNotFoundError(
                f"chart_instruction.md not found in {self.prompt_dir}"
            )
        
        return chart_instruction
    
    def build_system_prompt(
        self,
        include_chart: bool = False,
        custom_suffix: Optional[str] = None
    ) -> str:
        """
        构建完整的系统提示词。
        
        组装顺序：
        1. pre_system_prompt (从 MD 文件读取)
        2. chart_instruction (如果 include_chart=True)
        3. custom_suffix (如果提供)
        
        Args:
            include_chart: 是否包含图表输出指令
            custom_suffix: 可选的自定义后缀
            
        Returns:
            完整的系统提示词
        """
        parts = []
        
        # 1. pre_system_prompt (前缀)
        pre_prompt = self.get_pre_system_prompt()
        if pre_prompt:
            parts.append(pre_prompt)
        
        # 2. chart_instruction
        if include_chart:
            chart_instruction = self.get_chart_instruction()
            parts.append(chart_instruction)
        
        # 3. custom_suffix
        if custom_suffix:
            parts.append(custom_suffix)
        
        # 拼接所有部分
        return "\n\n".join(parts)
    
    def clear_cache(self):
        """清除 prompt 缓存。"""
        self._prompt_cache.clear()
    
    def get_prompt_file_path(self, filename: str) -> str:
        """获取 prompt 文件的完整路径。"""
        return os.path.join(self.prompt_dir, filename)
