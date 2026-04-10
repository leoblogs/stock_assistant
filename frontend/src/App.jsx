import React, { useState, useEffect } from 'react';
import { Send, Settings, User, Bot, Plus, Trash2, Save } from 'lucide-react';

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [config, setConfig] = useState(null);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const res = await fetch('/api/config');
      const data = await res.json();
      setConfig(data);
    } catch (e) {
      console.error('Failed to fetch config', e);
    }
  };

  const handleSendMessage = async () => {
    if (!input.trim() || loading) return;

    const newMessages = [...messages, { role: 'user', content: input }];
    setMessages(newMessages);
    setInput('');
    setLoading(true);

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: input,
          history: messages.map(m => ({ role: m.role === 'bot' ? 'assistant' : 'user', content: m.content }))
        })
      });
      const data = await res.json();
      setMessages([...newMessages, { role: 'bot', content: data.response }]);
    } catch (e) {
      setMessages([...newMessages, { role: 'bot', content: 'Error: Failed to connect to backend.' }]);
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
      alert('Config saved!');
      setShowSettings(false);
    } catch (e) {
      alert('Failed to save config');
    }
  };

  return (
    <div className="flex h-screen bg-gray-100">
      {/* Sidebar/Main Content */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <header className="bg-white border-b px-6 py-4 flex justify-between items-center shadow-sm">
          <h1 className="text-xl font-bold text-blue-600">Stock Agent</h1>
          <button 
            onClick={() => setShowSettings(!showSettings)}
            className="p-2 hover:bg-gray-100 rounded-full transition-colors"
          >
            <Settings size={20} className="text-gray-600" />
          </button>
        </header>

        {/* Chat Area */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {messages.length === 0 && (
            <div className="text-center text-gray-500 mt-20">
              <Bot size={48} className="mx-auto mb-4 opacity-20" />
              <p>Hello! Ask me about stocks or market data.</p>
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
                <div className="whitespace-pre-wrap">{m.content}</div>
              </div>
            </div>
          ))}
          {loading && (
            <div className="flex justify-start">
              <div className="bg-white text-gray-800 shadow-sm rounded-2xl px-4 py-2 animate-pulse">
                Thinking...
              </div>
            </div>
          )}
        </div>

        {/* Input Area */}
        <div className="bg-white border-t p-4">
          <div className="max-w-4xl mx-auto flex gap-4">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
              placeholder="Ask about stocks (e.g., AAPL price, TSLA analysis)..."
              className="flex-1 border rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              onClick={handleSendMessage}
              disabled={loading}
              className="bg-blue-600 text-white p-2 rounded-lg hover:bg-blue-700 disabled:opacity-50 transition-colors"
            >
              <Send size={20} />
            </button>
          </div>
        </div>
      </div>

      {/* Settings Modal/Sidebar */}
      {showSettings && (
        <div className="w-96 bg-white border-l shadow-xl overflow-y-auto p-6 transition-all">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-bold">Settings</h2>
            <button onClick={() => setShowSettings(false)} className="text-gray-400 hover:text-gray-600">×</button>
          </div>

          {config && (
            <div className="space-y-8">
              {/* Models */}
              <div>
                <h3 className="font-semibold mb-3 flex items-center gap-2">
                  <span>Models</span>
                  <button 
                    onClick={() => setConfig({...config, models: [...config.models, {name: 'new-model', api_key: ''}]})}
                    className="text-blue-500 hover:text-blue-700"
                  >
                    <Plus size={16} />
                  </button>
                </h3>
                <div className="space-y-4">
                  {config.models.map((m, i) => (
                    <div key={i} className="p-3 border rounded-lg bg-gray-50 relative group">
                      <button 
                        onClick={() => {
                          const newModels = config.models.filter((_, idx) => idx !== i);
                          setConfig({...config, models: newModels});
                        }}
                        className="absolute top-2 right-2 text-red-400 hover:text-red-600 opacity-0 group-hover:opacity-100 transition-opacity"
                      >
                        <Trash2 size={14} />
                      </button>
                      <input
                        className="w-full bg-transparent font-medium mb-1 focus:outline-none"
                        value={m.name || ''}
                        onChange={(e) => {
                          const newModels = [...config.models];
                          newModels[i].name = e.target.value;
                          setConfig({...config, models: newModels});
                        }}
                      />
                      <input
                        type="password"
                        placeholder="API Key"
                        className="w-full text-xs p-1 border rounded mb-1"
                        value={m.api_key || ''}
                        onChange={(e) => {
                          const newModels = [...config.models];
                          newModels[i].api_key = e.target.value;
                          setConfig({...config, models: newModels});
                        }}
                      />
                      <input
                        placeholder="Base URL (optional)"
                        className="w-full text-xs p-1 border rounded"
                        value={m.base_url || ''}
                        onChange={(e) => {
                          const newModels = [...config.models];
                          newModels[i].base_url = e.target.value;
                          setConfig({...config, models: newModels});
                        }}
                      />
                    </div>
                  ))}
                </div>
              </div>

              {/* MCP Servers */}
              <div>
                <h3 className="font-semibold mb-3 flex items-center gap-2">
                  <span>MCP Servers</span>
                  <button 
                    onClick={() => setConfig({...config, mcp_servers: [...config.mcp_servers, {name: 'new-server', command: 'python3', args: []}]})}
                    className="text-blue-500 hover:text-blue-700"
                  >
                    <Plus size={16} />
                  </button>
                </h3>
                <div className="space-y-4">
                  {config.mcp_servers.map((s, i) => (
                    <div key={i} className="p-3 border rounded-lg bg-gray-50 relative group">
                      <button 
                         onClick={() => {
                          const newServers = config.mcp_servers.filter((_, idx) => idx !== i);
                          setConfig({...config, mcp_servers: newServers});
                        }}
                        className="absolute top-2 right-2 text-red-400 hover:text-red-600 opacity-0 group-hover:opacity-100 transition-opacity"
                      >
                        <Trash2 size={14} />
                      </button>
                      <input
                        className="w-full bg-transparent font-medium mb-1 focus:outline-none"
                        value={s.name || ''}
                        onChange={(e) => {
                          const newServers = [...config.mcp_servers];
                          newServers[i].name = e.target.value;
                          setConfig({...config, mcp_servers: newServers});
                        }}
                      />
                      <input
                        placeholder="Command (e.g. python3)"
                        className="w-full text-xs p-1 border rounded mb-1"
                        value={s.command || ''}
                        onChange={(e) => {
                          const newServers = [...config.mcp_servers];
                          newServers[i].command = e.target.value;
                          setConfig({...config, mcp_servers: newServers});
                        }}
                      />
                      <input
                        placeholder="Args (comma separated)"
                        className="w-full text-xs p-1 border rounded mb-1"
                        value={(s.args || []).join(',')}
                        onChange={(e) => {
                          const newServers = [...config.mcp_servers];
                          newServers[i].args = e.target.value.split(',').filter(a => a.trim());
                          setConfig({...config, mcp_servers: newServers});
                        }}
                      />
                      <select
                        className="w-full text-xs p-1 border rounded mb-1 bg-white"
                        value={s.type || 'stdio'}
                        onChange={(e) => {
                          const newServers = [...config.mcp_servers];
                          newServers[i].type = e.target.value;
                          setConfig({...config, mcp_servers: newServers});
                        }}
                      >
                        <option value="stdio">stdio (Local)</option>
                        <option value="streamable_http">streamable_http (Remote)</option>
                      </select>
                      {s.type === 'streamable_http' && (
                        <input
                          placeholder="HTTP URL"
                          className="w-full text-xs p-1 border rounded"
                          value={s.url || ''}
                          onChange={(e) => {
                            const newServers = [...config.mcp_servers];
                            newServers[i].url = e.target.value;
                            setConfig({...config, mcp_servers: newServers});
                          }}
                        />
                      )}
                    </div>
                  ))}
                </div>
              </div>

              {/* Current Model Select */}
              <div>
                <h3 className="font-semibold mb-3">Active Model</h3>
                <select 
                  className="w-full p-2 border rounded-lg bg-white"
                  value={config.current_model}
                  onChange={(e) => setConfig({...config, current_model: e.target.value})}
                >
                  {config.models.map(m => (
                    <option key={m.name} value={m.name}>{m.name}</option>
                  ))}
                </select>
              </div>

              <button 
                onClick={handleSaveConfig}
                className="w-full bg-green-600 text-white py-3 rounded-lg flex items-center justify-center gap-2 hover:bg-green-700 transition-colors"
              >
                <Save size={18} />
                Save All Settings
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
