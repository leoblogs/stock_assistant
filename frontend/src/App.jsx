import React, { useState, useEffect, useRef } from 'react';
import { Send, Settings, User, Bot, Trash2, Loader2, Database } from 'lucide-react';
import StockChart from './components/StockChart';

const MessageContent = ({ content }) => {
  if (!content) return null;

  try {
    const parts = content.split(/```chart([\s\S]*?)```/);
    if (parts.length === 1) {
      return <div className="whitespace-pre-wrap">{content}</div>;
    }

    return (
      <div className="flex flex-col gap-4">
        {parts.map((part, i) => {
          if (i % 2 === 1) {
            try {
              const trimmedPart = part.trim();
              if (!trimmedPart) {
                return null;
              }
              const chartConfig = JSON.parse(trimmedPart);
              
              // 验证必要字段
              if (!chartConfig.data || !Array.isArray(chartConfig.data)) {
                console.warn('Chart config missing or invalid data field');
                return <pre key={i} className="text-yellow-700 bg-yellow-50 p-2 rounded text-sm">Invalid chart data: missing data array</pre>;
              }
              
              return (
                <StockChart 
                  key={i} 
                  data={chartConfig.data} 
                  series={chartConfig.series} 
                  title={chartConfig.title} 
                />
              );
            } catch (e) {
              console.error('Failed to parse chart config', e);
              return <pre key={i} className="text-red-500 bg-red-50 p-2 rounded text-sm">Invalid chart data</pre>;
            }
          }
          
          // 忽略空文本块
          if (part.trim()) {
            return <div key={i} className="whitespace-pre-wrap">{part}</div>;
          }
          return null;
        })}
      </div>
    );
  } catch (e) {
    console.error('Error rendering message content:', e);
    return <div className="whitespace-pre-wrap">{content}</div>;
  }
};

// 状态指示器组件
const StatusIndicator = ({ status }) => {
  if (!status) return null;
  
  const getIcon = () => {
    switch (status.type) {
      case 'thinking':
        return <Loader2 className="w-4 h-4 animate-spin text-blue-500" />;
      case 'tool_call':
        return <Database className="w-4 h-4 text-green-500" />;
      case 'tool_result':
        return <Database className="w-4 h-4 text-green-600" />;
      default:
        return <Bot className="w-4 h-4 text-gray-500" />;
    }
  };
  
  return (
    <div className="flex items-start gap-2 p-3 bg-gray-50 rounded-lg text-sm text-gray-600">
      {getIcon()}
      <span>{status.content}</span>
    </div>
  );
};

export default function App() {
  const [messages, setMessages] = useState(() => {
    // 从 localStorage 加载消息历史
    const saved = localStorage.getItem('stock_agent_messages');
    return saved ? JSON.parse(saved) : [];
  });
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [currentStatus, setCurrentStatus] = useState(null);
  const [showSettings, setShowSettings] = useState(false);
  const [config, setConfig] = useState(null);
  const [currentSteps, setCurrentSteps] = useState([]);
  const currentStepsRef = useRef([]);  // 用 ref 避免闭包过期问题
  const [expandedSteps, setExpandedSteps] = useState({});
  const messagesEndRef = useRef(null);

  // 自动滚动到底部
  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, currentStatus]);

  // 保存消息到 localStorage
  useEffect(() => {
    if (messages.length > 0) {
      localStorage.setItem('stock_agent_messages', JSON.stringify(messages));
    }
  }, [messages]);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const res = await fetch('/api/config');
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`);
      }
      const data = await res.json();
      setConfig(data);
    } catch (e) {
      console.error('Failed to fetch config', e);
    }
  };

  const handleSendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMessage = input.trim();
    const newMessages = [...messages, { role: 'user', content: userMessage }];
    setMessages(newMessages);
    setInput('');
    setLoading(true);
    setCurrentStatus({ type: 'thinking', content: '正在连接服务器...' });
    // 重置当前步骤
    setCurrentSteps([]);
    currentStepsRef.current = [];

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: userMessage,
          history: messages.map(m => ({
            role: m.role === 'bot' ? 'assistant' : 'user',
            content: m.content
          }))
        })
      });

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}: ${res.statusText}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let streamedContent = '';
      let botMessageIndex = newMessages.length;
      let typingTimeout = null;

      // SSE 事件缓冲区：解决跨 chunk 截断问题
      let sseBuffer = '';

      const processStreamEvent = (event) => {
        switch (event.type) {
          case 'thinking':
          case 'tool_call':
          case 'tool_result':
            setCurrentStatus({ type: event.type, content: event.data.content });
            // 保存执行步骤，同时更新 ref
            setCurrentSteps(prev => {
              const updated = [...prev, {
                type: event.type,
                content: event.data.content,
                timestamp: Date.now()
              }];
              currentStepsRef.current = updated;
              return updated;
            });
            break;
          case 'final_response':
            const fullContent = event.data.content;
            if (event.data.done) {
              setCurrentStatus(null);
              // 完成时将步骤与消息关联，使用 ref 获取最新步骤避免闭包过期
              const finalSteps = currentStepsRef.current;
              setMessages(prev => {
                const updated = [...prev];
                if (updated[botMessageIndex] && updated[botMessageIndex].role === 'bot') {
                  updated[botMessageIndex] = {
                    ...updated[botMessageIndex],
                    content: fullContent,
                    steps: finalSteps
                  };
                } else {
                  updated.push({
                    role: 'bot',
                    content: fullContent,
                    steps: finalSteps
                  });
                }
                return updated;
              });
              // 重置步骤
              setCurrentSteps([]);
              currentStepsRef.current = [];
              // 清除打字超时
              if (typingTimeout) {
                clearTimeout(typingTimeout);
                typingTimeout = null;
              }
            } else {
              // 实现打字机效果：直接更新消息内容，不做逐字动画
              // 后端已经分 chunk 发送，前端直接展示即可
              if (typingTimeout) {
                clearTimeout(typingTimeout);
                typingTimeout = null;
              }
              setMessages(prev => {
                const updated = [...prev];
                if (updated[botMessageIndex] && updated[botMessageIndex].role === 'bot') {
                  updated[botMessageIndex] = {
                    ...updated[botMessageIndex],
                    content: fullContent
                  };
                } else {
                  updated.push({
                    role: 'bot',
                    content: fullContent
                  });
                }
                return updated;
              });
            }
            break;
          case 'error':
            setCurrentStatus(null);
            const errorSteps = currentStepsRef.current;
            setMessages([...newMessages, {
              role: 'bot',
              content: `错误: ${event.data.content}`,
              steps: errorSteps
            }]);
            setCurrentSteps([]);
            currentStepsRef.current = [];
            if (typingTimeout) {
              clearTimeout(typingTimeout);
              typingTimeout = null;
            }
            break;
        }
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        sseBuffer += chunk;

        // SSE 协议用 \n\n 分隔事件，最后一个片段可能不完整，保留在缓冲中
        const parts = sseBuffer.split('\n\n');
        sseBuffer = parts.pop() || '';

        for (const part of parts) {
          const lines = part.split('\n');
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              const dataStr = line.slice(6);
              if (dataStr) {
                try {
                  const event = JSON.parse(dataStr);
                  processStreamEvent(event);
                } catch (e) {
                  console.error('Failed to parse SSE event:', e);
                }
              }
            }
          }
        }
      }

      // 处理缓冲区中剩余的数据（连接关闭后可能还有未处理的事件）
      if (sseBuffer) {
        const lines = sseBuffer.split('\n');
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            const dataStr = line.slice(6);
            if (dataStr) {
              try {
                const event = JSON.parse(dataStr);
                processStreamEvent(event);
              } catch (e) {
                console.error('Failed to parse SSE event from buffer:', e);
              }
            }
          }
        }
      }

    } catch (e) {
      console.error('Error:', e);
      setCurrentStatus(null);
      setMessages([...newMessages, {
        role: 'bot',
        content: `连接错误: ${e.message}`,
        steps: currentStepsRef.current
      }]);
      setCurrentSteps([]);
      currentStepsRef.current = [];
    } finally {
      setLoading(false);
    }
  };

  const handleSaveConfig = async () => {
    if (!config) return;
    try {
      await fetch('/api/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      alert('配置已保存！');
      setShowSettings(false);
    } catch (e) {
      alert('保存配置失败');
    }
  };

  return (
    <div className="flex h-screen bg-gray-100">
      {/* Sidebar/Main Content */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <header className="bg-white border-b px-6 py-4 flex justify-between items-center shadow-sm">
          <h1 className="text-xl font-bold text-blue-600">Stock Agent</h1>
          <div className="flex items-center gap-2">
            {messages.length > 0 && (
              <button 
                onClick={() => {
                  if (confirm('确定要清除所有聊天记录吗？')) {
                    setMessages([]);
                    localStorage.removeItem('stock_agent_messages');
                  }
                }}
                className="p-2 hover:bg-gray-100 rounded-full transition-colors text-gray-500 hover:text-red-500"
                title="清除聊天记录"
              >
                <Trash2 size={18} />
              </button>
            )}
            <button 
              onClick={() => setShowSettings(!showSettings)}
              className="p-2 hover:bg-gray-100 rounded-full transition-colors"
            >
              <Settings size={20} className="text-gray-600" />
            </button>
          </div>
        </header>

        {/* Chat Area */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.length === 0 && !loading && (
            <div className="text-center text-gray-500 mt-20">
              <Bot size={48} className="mx-auto mb-4 opacity-20" />
              <p>你好！可以问我关于股票或市场数据的问题。</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-2xl px-4 py-2 flex gap-3 ${
                m.role === 'user' ? 'bg-blue-600 text-white' : 'bg-white text-gray-800 shadow-sm'
              }`}>
                <div className="mt-1">
                  {m.role === 'user' ? <User size={16} /> : <Bot size={16} />}
                </div>
                <div className="flex-1 min-w-0">
                  <MessageContent content={m.content} />
                </div>
              </div>
              
              {/* 执行步骤展示 - 只显示 bot 消息的步骤 */}
              {m.role === 'bot' && m.steps && m.steps.length > 0 && (
                <div className="ml-10 mt-1 max-w-[75%]">
                  <div 
                    className="bg-white rounded-lg shadow-sm overflow-hidden"
                    style={{ borderTop: '2px solid #f0f0f0' }}
                  >
                    <div 
                      className="flex items-center justify-between p-2 border-b cursor-pointer hover:bg-gray-50"
                      onClick={() => setExpandedSteps(prev => ({
                        ...prev,
                        [i]: !prev[i]
                      }))}
                    >
                      <div className="flex items-center gap-2">
                        <Database size={14} className="text-blue-500" />
                        <span className="text-xs font-medium text-gray-700">执行步骤 ({m.steps.length})</span>
                      </div>
                      <div className="text-gray-500 text-xs">
                        {expandedSteps[i] ? '▼' : '▶'}
                      </div>
                    </div>
                    {expandedSteps[i] && (
                      <div className="p-2 space-y-1">
                        {m.steps.map((step, index) => (
                          <div key={index} className="flex items-start gap-2">
                            <div className="mt-1">
                              {step.type === 'thinking' && <Loader2 className="w-2.5 h-2.5 text-blue-500" />}
                              {step.type === 'tool_call' && <Database className="w-2.5 h-2.5 text-green-500" />}
                              {step.type === 'tool_result' && <Database className="w-2.5 h-2.5 text-green-600" />}
                            </div>
                            <span className="text-xs text-gray-600">{step.content}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          ))}
          {currentStatus && (
            <div className="flex justify-start">
              <div className="max-w-[80%]">
                <StatusIndicator status={currentStatus} />
              </div>
            </div>
          )}
          
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="bg-white border-t p-4">
          <div className="max-w-4xl mx-auto flex gap-4">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
              placeholder="询问关于股票的问题（例如：贵州茅台股价、宁德时代分析）..."
              disabled={loading}
              className="flex-1 border rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50"
            />
            <button
              onClick={handleSendMessage}
              disabled={loading || !input.trim()}
              className="bg-blue-600 text-white p-2 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors flex items-center gap-2"
            >
              {loading ? <Loader2 size={20} className="animate-spin" /> : <Send size={20} />}
              {loading ? '' : ''}
            </button>
          </div>
        </div>
      </div>

      {/* Settings Modal/Sidebar */}
      {showSettings && (
        <div className="w-96 bg-white border-l shadow-xl overflow-y-auto p-6 transition-all">
          <h2 className="text-lg font-bold mb-4">配置</h2>
          {config && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-2">API Key</label>
                <input
                  type="password"
                  value={config.models[0]?.api_key || ''}
                  onChange={(e) => {
                    const newConfig = { ...config };
                    newConfig.models[0].api_key = e.target.value;
                    setConfig(newConfig);
                  }}
                  className="w-full border rounded px-3 py-2"
                />
              </div>
              <button
                onClick={handleSaveConfig}
                className="w-full bg-blue-600 text-white py-2 rounded hover:bg-blue-700"
              >
                保存
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
