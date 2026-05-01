import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Send, Settings, Trash2, Loader2, Database,
  Plus, MessageSquare, PanelLeftClose, PanelLeft, Sparkles,
  ChevronRight, X, BrainCircuit,
  Search, TrendingUp, BarChart3, LineChart
} from 'lucide-react';
import StockChart from './components/StockChart';

// ═══════════════════════════════════════════════════════════════
// 内联 Markdown 渲染器
// ═══════════════════════════════════════════════════════════════

const InlineParser = ({ text }) => {
  const parts = [];
  let remaining = text;
  let key = 0;
  const tokenRe = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*|\[([^\]]+)\]\(([^)]+)\))/g;
  let lastIdx = 0, match;

  while ((match = tokenRe.exec(remaining)) !== null) {
    if (match.index > lastIdx) parts.push(remaining.slice(lastIdx, match.index));
    const raw = match[0];
    if (raw.startsWith('`') && raw.endsWith('`')) {
      parts.push(<code key={key++}>{raw.slice(1, -1)}</code>);
    } else if (raw.startsWith('**') && raw.endsWith('**')) {
      parts.push(<strong key={key++}>{raw.slice(2, -2)}</strong>);
    } else if (raw.startsWith('*') && raw.endsWith('*')) {
      parts.push(<em key={key++}>{raw.slice(1, -1)}</em>);
    } else if (raw.startsWith('[')) {
      parts.push(<a key={key++} href={match[2]} target="_blank" rel="noopener noreferrer">{match[1]}</a>);
    }
    lastIdx = match.index + raw.length;
  }
  if (lastIdx < remaining.length) parts.push(remaining.slice(lastIdx));
  return parts.length === 0 ? text : parts;
};

const MarkdownBlock = ({ text }) => {
  const lines = text.split('\n');
  const elements = [];
  let i = 0, key = 0;

  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }

    // Code block
    const cbMatch = line.match(/^```(\w*)$/);
    if (cbMatch) {
      const lang = cbMatch[1];
      const codeLines = [];
      i++;
      while (i < lines.length && !lines[i].match(/^```\s*$/)) { codeLines.push(lines[i]); i++; }
      i++;
      elements.push(
        <pre key={key++}>
          {lang && <div style={{color:'#888',fontSize:'0.75em',marginBottom:'0.25em'}}>{lang}</div>}
          <code>{codeLines.join('\n')}</code>
        </pre>
      );
      continue;
    }

    // Heading
    const hMatch = line.match(/^(#{1,6})\s+(.+)$/);
    if (hMatch) {
      const Tag = `h${hMatch[1].length}`;
      elements.push(<Tag key={key++}><InlineParser text={hMatch[2]} /></Tag>);
      i++; continue;
    }

    // HR
    if (/^(-{3,}|\*{3,}|_{3,})\s*$/.test(line)) {
      elements.push(<hr key={key++} />); i++; continue;
    }

    // Unordered list
    if (line.match(/^(\s*)[-*+]\s+(.+)$/)) {
      const items = [];
      while (i < lines.length && lines[i].match(/^(\s*)[-*+]\s+(.+)$/)) {
        items.push(<li key={key++}><InlineParser text={lines[i].replace(/^(\s*)[-*+]\s+/, '')} /></li>);
        i++;
      }
      elements.push(<ul key={key++}>{items}</ul>);
      continue;
    }

    // Ordered list
    if (line.match(/^(\s*)\d+\.\s+(.+)$/)) {
      const items = [];
      while (i < lines.length && lines[i].match(/^(\s*)\d+\.\s+(.+)$/)) {
        items.push(<li key={key++}><InlineParser text={lines[i].replace(/^(\s*)\d+\.\s+/, '')} /></li>);
        i++;
      }
      elements.push(<ol key={key++}>{items}</ol>);
      continue;
    }

    // Table
    if (line.startsWith('|') && line.endsWith('|')) {
      const rows = [line.split('|').slice(1, -1).map(c => c.trim())];
      i++;
      if (i < lines.length && /^\|[\s\-:|]+\|$/.test(lines[i])) {
        i++;
        while (i < lines.length && lines[i].startsWith('|') && lines[i].endsWith('|')) {
          rows.push(lines[i].split('|').slice(1, -1).map(c => c.trim()));
          i++;
        }
      }
      elements.push(
        <table key={key++}>
          <thead><tr>{rows[0].map((c, ci) => <th key={ci}><InlineParser text={c} /></th>)}</tr></thead>
          <tbody>
            {rows.slice(1).map((row, ri) => (
              <tr key={ri}>{row.map((c, ci) => <td key={ci}><InlineParser text={c} /></td>)}</tr>
            ))}
          </tbody>
        </table>
      );
      continue;
    }

    // Paragraph
    const paraLines = [];
    while (i < lines.length && lines[i].trim() && !lines[i].match(/^(#{1,6}\s|```|[-*+]\s|\d+\.\s|\||---|\*{3,}|-{3,}|_{3,})/)) {
      paraLines.push(lines[i]); i++;
    }
    if (paraLines.length > 0) {
      elements.push(<p key={key++}><InlineParser text={paraLines.join('\n')} /></p>);
      continue;
    }
    i++;
  }
  return <div className="message-content">{elements.length > 0 ? elements : <span>{text}</span>}</div>;
};

const MessageContent = ({ content }) => {
  if (!content) return null;
  try {
    const parts = content.split(/```chart([\s\S]*?)```/);
    if (parts.length === 1) return <MarkdownBlock text={content} />;
    return (
      <div className="flex flex-col gap-4">
        {parts.map((part, i) => {
          if (i % 2 === 1) {
            try {
              const cfg = JSON.parse(part.trim());
              if (!cfg.data || !Array.isArray(cfg.data)) return null;
              return <StockChart key={i} data={cfg.data} series={cfg.series} title={cfg.title} />;
            } catch { return <pre key={i} className="text-red-500 text-xs">Invalid chart data</pre>; }
          }
          return part.trim() ? <MarkdownBlock key={i} text={part} /> : null;
        })}
      </div>
    );
  } catch {
    return <div className="whitespace-pre-wrap">{content}</div>;
  }
};

// ═══════════════════════════════════════════════════════════════
// 快捷提问建议
// ═══════════════════════════════════════════════════════════════

const SUGGESTIONS = [
  { icon: <TrendingUp size={16} />, label: '今日市场概览', text: '今天A股市场整体表现如何？哪些板块表现突出？' },
  { icon: <Search size={16} />, label: '个股实时行情', text: '贵州茅台（600519）现在的股价和估值情况？' },
  { icon: <BarChart3 size={16} />, label: '技术分析', text: '分析一下宁德时代（300750）近一个月的K线走势和技术指标' },
  { icon: <LineChart size={16} />, label: '财务分析', text: '对比比亚迪和特斯拉最近的财务数据' },
];

// ═══════════════════════════════════════════════════════════════
// 时间格式化
// ═══════════════════════════════════════════════════════════════

const formatTime = (isoStr) => {
  if (!isoStr) return '';
  const d = new Date(isoStr);
  const now = new Date();
  const diff = now - d;
  if (diff < 60000) return '刚刚';
  if (diff < 3600000) return `${Math.floor(diff / 60000)}m`;
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}h`;
  if (diff < 604800000) return `${Math.floor(diff / 86400000)}d`;
  return d.toLocaleDateString('zh-CN', { month: 'short', day: 'numeric' });
};

// ═══════════════════════════════════════════════════════════════
// App
// ═══════════════════════════════════════════════════════════════

export default function App() {
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [thinkingOpen, setThinkingOpen] = useState({});
  const [showSettings, setShowSettings] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [config, setConfig] = useState(null);
  const [selectedModel, setSelectedModel] = useState('');
  const messagesEndRef = useRef(null);
  const chatContainerRef = useRef(null);
  const textareaRef = useRef(null);
  const abortRef = useRef(null);
  const userScrolledUp = useRef(false);

  const scrollToBottom = useCallback((force = false) => {
    if (!force && userScrolledUp.current) return;
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  // 检测用户是否向上滚动
  const handleChatScroll = useCallback(() => {
    const el = chatContainerRef.current;
    if (!el) return;
    const atBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 60;
    userScrolledUp.current = !atBottom;
  }, []);

  // 新消息或发送时强制滚动到底部
  useEffect(() => { scrollToBottom(true); }, [messages.length]);
  // 流式内容更新时仅当用户在底部才滚动
  useEffect(() => { scrollToBottom(); }, [messages, scrollToBottom]);

  // ── 数据加载 ──────────────────────────

  const loadSessions = useCallback(async () => {
    try {
      const res = await fetch('/api/sessions');
      if (res.ok) setSessions(await res.json());
    } catch (e) { console.error('loadSessions', e); }
  }, []);

  const loadMessages = useCallback(async (sessionId) => {
    try {
      const res = await fetch(`/api/sessions/${sessionId}`);
      if (!res.ok) return;
      const s = await res.json();
      setMessages((s.messages || []).map(m => ({
        ...m,
        role: m.role === 'assistant' ? 'bot' : m.role,
        thinkingItems: m.thinking_items || [],
        thinkingDone: true,
        answerStarted: true
      })));
    } catch (e) { console.error('loadMessages', e); }
  }, []);

  useEffect(() => {
    if (activeSessionId) { loadMessages(activeSessionId); }
    else { setMessages([]); }
  }, [activeSessionId, loadMessages]);

  useEffect(() => {
    loadSessions();
    fetch('/api/config').then(r => r.json()).then(c => { setConfig(c); setSelectedModel(c.current_model || ''); }).catch(() => {});
  }, [loadSessions]);

  // ── 会话操作 ──────────────────────────

  const handleCreateSession = async () => {
    try {
      const res = await fetch('/api/sessions', { method: 'POST' });
      if (!res.ok) return null;
      const s = await res.json();
      await loadSessions();
      setActiveSessionId(s.id);
      return s.id;
    } catch (e) { console.error(e); return null; }
  };

  const handleDeleteRequest = (sid) => {
    setDeleteTarget(sid);
  };

  const handleDeleteConfirm = async () => {
    const sid = deleteTarget;
    if (!sid) return;
    setDeleting(true);
    await fetch(`/api/sessions/${sid}`, { method: 'DELETE' });
    await loadSessions();
    if (activeSessionId === sid) setActiveSessionId(null);
    setDeleteTarget(null);
    setDeleting(false);
  };

  const handleRenameSession = async (sid, title) => {
    await fetch(`/api/sessions/${sid}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title })
    });
    await loadSessions();
  };

  // ── 发送消息 ──────────────────────────

  const handleSend = async (text, overrideSessionId) => {
    const raw = text || input;
    const query = raw.trim().replace(/\n{3,}/g, '\n\n');
    const sid = overrideSessionId || activeSessionId;
    if (!query || loading || !sid) return;

    const newMessages = [...messages, { role: 'user', content: query }];
    setMessages(newMessages);
    setInput('');
    setLoading(true);

    // 中断上一次未完成的请求
    abortRef.current?.abort();
    abortRef.current = new AbortController();

    const botIndex = newMessages.length;

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, session_id: sid, model: selectedModel || undefined }),
        signal: abortRef.current.signal
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let sseBuffer = '';

      const processEvent = (ev) => {
        switch (ev.type) {
          case 'reasoning':
            // 深度思考 — 追加到同一 reasoning 条目
            setMessages(prev => {
              const u = [...prev];
              if (u[botIndex]?.role === 'bot') {
                const items = u[botIndex].thinkingItems || [];
                const last = items.length > 0 && items[items.length - 1].type === 'reasoning'
                  ? { ...items[items.length - 1], content: items[items.length - 1].content + ev.data.content }
                  : null;
                u[botIndex] = {
                  ...u[botIndex],
                  thinkingItems: last
                    ? [...items.slice(0, -1), last]
                    : [...items, { type: 'reasoning', content: ev.data.content, ts: Date.now() }]
                };
              } else {
                u.push({ role: 'bot', content: '', thinkingItems: [
                  { type: 'reasoning', content: ev.data.content, ts: Date.now() }
                ]});
              }
              return u;
            });
            break;

          case 'thinking':
          case 'tool_call':
          case 'tool_result':
            setMessages(prev => {
              const u = [...prev];
              const item = { type: ev.type, content: ev.data.content, ts: Date.now() };
              if (u[botIndex]?.role === 'bot') {
                u[botIndex] = {
                  ...u[botIndex],
                  thinkingItems: [...(u[botIndex].thinkingItems || []), item]
                };
              } else {
                u.push({ role: 'bot', content: '', thinkingItems: [item] });
              }
              return u;
            });
            break;

          case 'final_response':
            if (ev.data.done) {
              setMessages(prev => {
                const u = [...prev];
                if (u[botIndex]?.role === 'bot') {
                  u[botIndex] = { ...u[botIndex], content: ev.data.content, thinkingDone: true };
                } else {
                  u.push({ role: 'bot', content: ev.data.content, thinkingDone: true });
                }
                return u;
              });
            } else {
              setMessages(prev => {
                const u = [...prev];
                if (u[botIndex]?.role === 'bot') {
                  u[botIndex] = { ...u[botIndex], content: ev.data.content, answerStarted: true };
                } else {
                  u.push({ role: 'bot', content: ev.data.content, answerStarted: true });
                }
                return u;
              });
            }
            break;

          case 'error':
            setMessages([...newMessages, { role: 'bot', content: `⚠️ ${ev.data.content}` }]);
            break;
        }
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        sseBuffer += decoder.decode(value, { stream: true });
        const parts = sseBuffer.split('\n\n');
        sseBuffer = parts.pop() || '';
        for (const part of parts) {
          for (const line of part.split('\n')) {
            if (line.startsWith('data: ')) {
              try { processEvent(JSON.parse(line.slice(6))); } catch {}
            }
          }
        }
      }
      if (sseBuffer) {
        for (const line of sseBuffer.split('\n')) {
          if (line.startsWith('data: ')) {
            try { processEvent(JSON.parse(line.slice(6))); } catch {}
          }
        }
      }
      await loadSessions();
    } catch (e) {
      if (e.name === 'AbortError') {
        // 用户主动中断，保留已输出的内容
        setMessages(prev => {
          const u = [...prev];
          if (u[botIndex]?.role === 'bot') {
            u[botIndex] = { ...u[botIndex], thinkingDone: true };
          }
          return u;
        });
      } else {
        setMessages([...newMessages, { role: 'bot', content: `⚠️ 连接错误: ${e.message}` }]);
      }
    } finally {
      setLoading(false);
      abortRef.current = null;
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
  };

  const handleSaveConfig = async () => {
    if (!config) return;
    await fetch('/api/config', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(config)
    });
    setShowSettings(false);
  };

  // ── 渲染 ──────────────────────────────

  return (
    <div className="flex h-screen bg-white text-gray-800">

      {/* ═══ 侧边栏 ═══ */}
      <div className={`${sidebarOpen ? 'w-[260px]' : 'w-0'} transition-all duration-300 bg-[#f9fafb] border-r border-gray-100 flex flex-col overflow-hidden shrink-0`}>
        <div className="p-4 flex items-center gap-3">
          <button
            onClick={() => setSidebarOpen(false)}
            className="p-1.5 hover:bg-gray-200 rounded-lg transition-colors text-gray-400"
          >
            <PanelLeftClose size={18} />
          </button>
          <div className="flex items-center gap-2 select-none">
            <Sparkles size={18} className="text-indigo-500" />
            <span className="font-semibold text-base text-gray-800">Stock Agent</span>
          </div>
        </div>

        <div className="px-3 pb-2">
          <button
            onClick={handleCreateSession}
            className="w-full flex items-center gap-2 px-3 py-2.5 bg-white border border-gray-200 rounded-xl
                       hover:bg-gray-50 hover:border-gray-300 transition-all text-sm font-medium text-gray-700 shadow-sm"
          >
            <Plus size={16} />
            新对话
          </button>
        </div>

        <div className="flex-1 overflow-y-auto px-2">
          {sessions.length === 0 ? (
            <div className="px-4 py-12 text-center text-gray-400 text-sm">
              <MessageSquare size={28} className="mx-auto mb-2 opacity-15" />
              <p>暂无对话</p>
            </div>
          ) : (
            sessions.map(s => (
              <div
                key={s.id}
                onClick={() => setActiveSessionId(s.id)}
                className={`group mx-1 mb-0.5 px-3 py-2.5 rounded-xl cursor-pointer transition-all ${
                  activeSessionId === s.id
                    ? 'bg-white shadow-sm border border-gray-200'
                    : 'hover:bg-gray-100 border border-transparent'
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex-1 min-w-0">
                    <div
                      className="text-sm font-medium text-gray-700 truncate leading-tight"
                      onDoubleClick={(e) => {
                        e.stopPropagation();
                        const t = prompt('新标题', s.title);
                        if (t?.trim()) handleRenameSession(s.id, t.trim());
                      }}
                    >{s.title}</div>
                    <div className="flex items-center gap-1.5 mt-0.5 text-[11px] text-gray-400">
                      <span>{s.message_count} 条</span>
                      <span>·</span>
                      <span>{formatTime(s.updated_at)}</span>
                    </div>
                  </div>
                  <button
                    onClick={(e) => { e.stopPropagation(); handleDeleteRequest(s.id); }}
                    className="p-1 rounded-md opacity-0 group-hover:opacity-100 hover:bg-red-50 hover:text-red-500 transition-all text-gray-300"
                  ><Trash2 size={13} /></button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* ═══ 主区域 ═══ */}
      <div className="flex-1 flex flex-col min-w-0 bg-white">

        {/* 顶部栏 */}
        <header className="h-14 flex items-center justify-between px-4 border-b border-gray-100 shrink-0 bg-white">
          <div className="flex items-center gap-2">
            {!sidebarOpen && (
              <button onClick={() => setSidebarOpen(true)} className="p-1.5 hover:bg-gray-100 rounded-lg text-gray-400">
                <PanelLeft size={18} />
              </button>
            )}
            <span className="text-sm text-gray-400 font-medium">
              {activeSessionId ? (sessions.find(s => s.id === activeSessionId)?.title || '对话') : ''}
            </span>
          </div>
          <button onClick={() => setShowSettings(true)} className="p-2 hover:bg-gray-100 rounded-lg text-gray-400 transition-colors">
            <Settings size={17} />
          </button>
        </header>

        {/* 对话区 */}
        <div className="flex-1 overflow-y-auto" ref={chatContainerRef} onScroll={handleChatScroll}>
          <div className="max-w-3xl mx-auto px-6 py-6">

            {/* 欢迎页 */}
            {!activeSessionId && (
              <div className="flex flex-col items-center justify-center pt-20 pb-12">
                <div className="w-16 h-16 rounded-2xl bg-indigo-50 flex items-center justify-center mb-6">
                  <Sparkles size={28} className="text-indigo-500" />
                </div>
                <h2 className="text-2xl font-bold text-gray-800 mb-2">Stock Agent</h2>
                <p className="text-gray-500 mb-10 text-center leading-relaxed">
                  智能股票分析助手<br/>
                  <span className="text-sm text-gray-400">实时行情 · 技术分析 · 财务评估 · 智能问答</span>
                </p>

                <div className="grid grid-cols-2 gap-3 w-full max-w-lg">
                  {SUGGESTIONS.map((s, i) => (
                    <button
                      key={i}
                      onClick={async () => {
                        const sid = await handleCreateSession();
                        if (sid) {
                          setInput(s.text);
                          setTimeout(() => textareaRef.current?.focus(), 100);
                        }
                      }}
                      className="flex items-start gap-3 p-4 rounded-2xl border border-gray-100 hover:border-indigo-200
                                 hover:bg-indigo-50/30 transition-all text-left group shadow-sm hover:shadow-md"
                    >
                      <div className="w-8 h-8 rounded-lg bg-gray-50 group-hover:bg-indigo-100 flex items-center justify-center shrink-0 mt-0.5">
                        <span className="text-gray-400 group-hover:text-indigo-500 transition-colors">{s.icon}</span>
                      </div>
                      <div>
                        <div className="text-sm font-medium text-gray-700 group-hover:text-indigo-700">{s.label}</div>
                        <div className="text-xs text-gray-400 mt-0.5 line-clamp-2">{s.text}</div>
                      </div>
                    </button>
                  ))}
                </div>

                <button
                  onClick={handleCreateSession}
                  className="mt-8 flex items-center gap-2 px-6 py-3 bg-gray-900 text-white rounded-2xl
                             hover:bg-gray-800 transition-all text-sm font-medium shadow-lg shadow-gray-200"
                >
                  开始对话 <ChevronRight size={15} />
                </button>
              </div>
            )}

            {/* 消息列表 */}
            {messages.map((m, i) => (
              <div key={i} className={`mb-6 ${m.role === 'user' ? 'user-message' : ''}`}>
                {/* 用户消息 */}
                {m.role === 'user' && (
                  <div className="flex justify-end">
                    <div className="max-w-[85%] bg-[#f0f0f5] rounded-2xl px-5 py-3">
                      <div className="whitespace-pre-wrap text-[15px] leading-relaxed text-gray-800">{m.content}</div>
                    </div>
                  </div>
                )}

                {/* AI 消息 */}
                {m.role === 'bot' && (
                  <div className="flex gap-4">
                    <div className="w-7 h-7 rounded-full bg-indigo-50 flex items-center justify-center shrink-0 mt-0.5">
                      <Sparkles size={14} className="text-indigo-500" />
                    </div>
                    <div className="flex-1 min-w-0">

                      {/* 思考脉络图 */}
                      {m.thinkingItems && m.thinkingItems.length > 0 && (
                        <div className="mb-4 border border-gray-100 rounded-xl overflow-hidden bg-gray-50/30">
                          <button
                            onClick={() => setThinkingOpen(prev => ({
                              ...prev,
                              [i]: !prev[i]
                            }))}
                            className="w-full flex items-center gap-2 px-4 py-2.5 text-xs font-medium text-gray-500 hover:bg-gray-100/30 transition-colors"
                          >
                            <BrainCircuit size={13} className="text-indigo-400" />
                            思考过程
                            {!m.thinkingDone ? (
                              !m.answerStarted ? (
                                <Loader2 size={11} className="animate-spin text-indigo-400" />
                              ) : (
                                <span className="text-gray-400">（{m.thinkingItems.length} 步）</span>
                              )
                            ) : (
                              <span className="text-gray-400">（{m.thinkingItems.length} 步）</span>
                            )}
                            <span className="flex-1" />
                            <ChevronRight
                              size={12}
                              className={`transition-transform text-gray-400 ${
                                (thinkingOpen[i] || !m.answerStarted) ? 'rotate-90' : ''
                              }`}
                            />
                          </button>
                          {(thinkingOpen[i] || !m.answerStarted) && (
                            <div className="px-4 pb-3 border-t border-gray-100">
                              <div className="pt-3 max-h-[300px] overflow-y-auto">
                                {m.thinkingItems.map((item, si) => {
                                  const isLast = si === m.thinkingItems.length - 1;
                                  const stepDone = !isLast || m.thinkingDone;
                                  return (
                                    <div key={si} className="flex gap-3">
                                      <div className="flex flex-col items-center shrink-0">
                                        <div className={`w-5 h-5 rounded-full flex items-center justify-center ${
                                          item.type === 'reasoning' ? 'bg-indigo-100' :
                                          item.type === 'thinking' ? 'bg-blue-100' : 'bg-emerald-100'
                                        }`}>
                                          {item.type === 'reasoning' && <BrainCircuit size={10} className="text-indigo-500" />}
                                          {item.type === 'thinking' && (stepDone
                                            ? <span className="text-[9px] text-blue-500">✓</span>
                                            : <Loader2 size={10} className="animate-spin text-blue-500" />
                                          )}
                                          {item.type === 'tool_call' && <span className="text-[9px] text-emerald-600">→</span>}
                                          {item.type === 'tool_result' && <span className="text-[9px] text-emerald-600">✓</span>}
                                        </div>
                                        {!isLast && <div className="w-px flex-1 bg-gray-200 my-0.5" />}
                                      </div>
                                      <div className={`flex-1 min-w-0 ${isLast ? 'pb-2' : 'pb-1'}`}>
                                        {stepDone && !isLast ? (
                                          <span className="text-xs text-gray-400 truncate block cursor-default">
                                            {item.type === 'reasoning' ? '深度思考' : item.content}
                                          </span>
                                        ) : (
                                          <div className={`text-xs whitespace-pre-wrap leading-relaxed ${
                                            item.type === 'reasoning'
                                              ? 'text-gray-600' : 'text-gray-500'
                                          }`}>
                                            {item.content}
                                          </div>
                                        )}
                                      </div>
                                    </div>
                                  );
                                })}
                              </div>
                            </div>
                          )}
                        </div>
                      )}

                      <MessageContent content={m.content} />
                    </div>
                  </div>
                )}
              </div>
            ))}

            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* 输入区 */}
        <div className="shrink-0 bg-white border-t border-gray-100">
          <div className="max-w-3xl mx-auto px-6 py-4">
            {activeSessionId ? (
              <div className="bg-white border border-gray-200 rounded-2xl shadow-sm
                              focus-within:border-indigo-300 focus-within:shadow-md transition-all overflow-hidden">
                {/* 第一行：输入框 */}
                <textarea
                  ref={textareaRef}
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSend();
                    }
                  }}
                  placeholder="输入股票问题，例如：分析贵州茅台近期走势..."
                  disabled={loading}
                  autoFocus
                  rows={1}
                  style={{ minHeight: '48px', maxHeight: '160px', overflow: 'auto', scrollbarWidth: 'none', msOverflowStyle: 'none' }}
                  className="w-full resize-none border-0 bg-transparent px-4 pt-4 pb-2 text-[15px]
                             placeholder:text-gray-300 focus:outline-none disabled:opacity-50
                             leading-relaxed [&::-webkit-scrollbar]:hidden"
                  onInput={(e) => {
                    e.target.style.height = 'auto';
                    e.target.style.height = Math.min(e.target.scrollHeight, 160) + 'px';
                  }}
                />
                {/* 第二行：功能区 */}
                <div className="flex items-center justify-end gap-2 px-3 pb-3">
                  {/* 模型选择器 */}
                  {config?.models?.length > 0 && (
                    <select
                      value={selectedModel}
                      onChange={(e) => setSelectedModel(e.target.value)}
                      className="text-xs border border-gray-200 rounded-lg px-2 py-1.5 bg-gray-50
                                 text-gray-500 focus:outline-none focus:border-indigo-300 cursor-pointer
                                 appearance-none pr-5"
                      style={{
                        backgroundImage: `url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M1 1l4 4 4-4' stroke='%23999' fill='none' stroke-width='1.5'/%3E%3C/svg%3E")`,
                        backgroundRepeat: 'no-repeat',
                        backgroundPosition: 'right 5px center'
                      }}
                    >
                      {config.models.map(m => (
                        <option key={m.name} value={m.name}>{m.name}</option>
                      ))}
                    </select>
                  )}
                  {/* 发送 / 停止按钮 */}
                  {loading ? (
                    <button
                      onClick={handleStop}
                      className="w-7 h-7 rounded-lg bg-red-500 hover:bg-red-600
                                 flex items-center justify-center shrink-0 transition-all"
                      title="停止生成"
                    >
                      <div className="w-3 h-3 bg-white rounded-sm" />
                    </button>
                  ) : (
                    <button
                      onClick={() => handleSend()}
                      disabled={!input.trim()}
                      className="w-7 h-7 rounded-lg bg-gray-900 hover:bg-gray-800 disabled:bg-gray-200
                                 flex items-center justify-center shrink-0 transition-all"
                    >
                      <Send size={12} className="text-white" />
                    </button>
                  )}
                </div>
              </div>
            ) : (
              <div className="bg-gray-50 border border-gray-100 rounded-2xl p-3 opacity-50">
                <div className="px-3 py-2 text-[15px] text-gray-300">
                  请先创建或选择一个对话...
                </div>
                <div className="flex items-center justify-end px-2 pb-1">
                  <div className="w-8 h-8 rounded-lg bg-gray-200 flex items-center justify-center">
                    <Send size={13} className="text-gray-400" />
                  </div>
                </div>
              </div>
            )}
            <p className="text-center text-[11px] text-gray-300 mt-3">
              Stock Agent 可能产生不准确信息，请以官方数据为准
            </p>
          </div>
        </div>

      </div>

      {/* ═══ 设置弹窗 ═══ */}
      {showSettings && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={() => setShowSettings(false)}>
          <div className="bg-white rounded-2xl shadow-2xl w-[420px] max-h-[80vh] overflow-y-auto p-6" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-5">
              <h2 className="text-lg font-bold text-gray-800">设置</h2>
              <button onClick={() => setShowSettings(false)} className="p-1 hover:bg-gray-100 rounded-lg"><X size={18} /></button>
            </div>
            {config && (
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">API Key</label>
                  <input
                    type="password"
                    value={config.models[0]?.api_key || ''}
                    onChange={e => {
                      const c = { ...config };
                      c.models[0].api_key = e.target.value;
                      setConfig(c);
                    }}
                    className="w-full border border-gray-200 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:border-indigo-300"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">Model</label>
                  <input
                    type="text"
                    value={config.models[0]?.name || ''}
                    disabled
                    className="w-full border border-gray-100 rounded-xl px-4 py-2.5 text-sm bg-gray-50 text-gray-400"
                  />
                </div>
                <button
                  onClick={handleSaveConfig}
                  className="w-full bg-gray-900 text-white py-2.5 rounded-xl hover:bg-gray-800 transition-colors text-sm font-medium"
                >保存</button>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ═══ 删除确认弹窗 ═══ */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={() => !deleting && setDeleteTarget(null)}>
          <div className="bg-white rounded-2xl shadow-2xl w-[400px] p-6" onClick={e => e.stopPropagation()}>
            <div className="flex items-center gap-3 mb-4">
              <div className="w-10 h-10 rounded-full bg-red-50 flex items-center justify-center shrink-0">
                <Trash2 size={18} className="text-red-500" />
              </div>
              <h2 className="text-lg font-bold text-gray-800">永久删除对话</h2>
            </div>
            <p className="text-sm text-gray-500 leading-relaxed mb-6">
              删除后，该对话将不可恢复。确认删除吗？
            </p>
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => setDeleteTarget(null)}
                disabled={deleting}
                className="px-5 py-2.5 rounded-xl border border-gray-200 text-sm font-medium text-gray-600
                           hover:bg-gray-50 transition-colors disabled:opacity-50"
              >取消</button>
              <button
                onClick={handleDeleteConfirm}
                disabled={deleting}
                className="px-5 py-2.5 rounded-xl bg-red-500 text-sm font-medium text-white
                           hover:bg-red-600 transition-colors disabled:opacity-50 flex items-center gap-2"
              >
                {deleting && <Loader2 size={14} className="animate-spin" />}
                确认删除
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
