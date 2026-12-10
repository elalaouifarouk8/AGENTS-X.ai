import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  Send, Mic, MicOff, Paperclip, Sun, Moon, Settings, ShieldAlert,
  Terminal, Brain, FolderOpen, Plus, Trash2, CheckCircle, XCircle, Loader2
} from 'lucide-react';

const API_BASE = 'http://localhost:8000/api';

export default function App() {
  const [darkMode, setDarkMode] = useState(true);
  const [sessionId, setSessionId] = useState(() => `session-${Date.now()}`);
  const [sessions, setSessions] = useState([]);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  // Agent Activity & Security State
  const [activityLog, setActivityLog] = useState([]);
  const [pendingAction, setPendingAction] = useState(null);
  const [lastPrompt, setLastPrompt] = useState('');

  // Files, Memories & Settings
  const [attachedFiles, setAttachedFiles] = useState([]);
  const [workspaceFiles, setWorkspaceFiles] = useState([]);
  const [memories, setMemories] = useState([]);
  const [showSettings, setShowSettings] = useState(false);
  const [apiKey, setApiKey] = useState(() => sessionStorage.getItem('gemini_api_key') || '');
  const [model, setModel] = useState('gemini-2.5-flash');

  // Voice Input State
  const [isListening, setIsListening] = useState(false);
  const recognitionRef = useRef(null);
  const chatEndRef = useRef(null);

  useEffect(() => {
    document.documentElement.classList.toggle('dark', darkMode);
  }, [darkMode]);

  useEffect(() => {
    refreshSidebarData();
  }, [sessionId]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const refreshSidebarData = async () => {
    try {
      const [sessRes, memRes, wsRes, histRes] = await Promise.all([
        fetch(`${API_BASE}/sessions`).then(r => r.json()),
        fetch(`${API_BASE}/memories`).then(r => r.json()),
        fetch(`${API_BASE}/workspace`).then(r => r.json()),
        fetch(`${API_BASE}/history/${sessionId}`).then(r => r.json())
      ]);
      setSessions(sessRes.sessions || []);
      setMemories(memRes.memories || []);
      setWorkspaceFiles(JSON.parse(wsRes.files || '[]'));
      setMessages(histRes.messages || []);
    } catch (err) {
      console.error('Failed to sync backend:', err);
    }
  };

  // Web Speech API Voice Recognition
  const toggleVoiceInput = () => {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert('Speech recognition is not supported in this browser.');
      return;
    }
    if (isListening) {
      recognitionRef.current?.stop();
      setIsListening(false);
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.onresult = (e) => {
      const transcript = e.results[0][0].transcript;
      setInput(prev => (prev ? `${prev} ${transcript}` : transcript));
    };
    recognition.onend = () => setIsListening(false);
    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await fetch(`${API_BASE}/upload`, { method: 'POST', body: formData });
      const data = await res.json();
      setAttachedFiles(prev => [...prev, data.filename]);
      refreshSidebarData();
    } catch (err) {
      alert('File upload failed.');
    }
  };

  const sendMessage = async (overridePrompt = null, approvedAction = null) => {
    const promptToSend = overridePrompt ?? input.trim();
    if (!promptToSend && !approvedAction) return;

    if (!approvedAction) {
      setMessages(prev => [...prev, { role: 'user', content: promptToSend }]);
      setLastPrompt(promptToSend);
      setInput('');
    }
    setPendingAction(null);
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: sessionId,
          message: promptToSend,
          api_key: apiKey || null,
          model,
          attached_files: attachedFiles,
          approved_action: approvedAction
        })
      });

      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || 'Request failed');

      setActivityLog(data.activity_log || []);
      setAttachedFiles([]);

      if (data.status === 'approval_required') {
        setPendingAction(data.pending_action);
      } else {
        setMessages(prev => [
          ...prev,
          { role: 'assistant', content: data.reply, activity_log: data.activity_log }
        ]);
        refreshSidebarData();
      }
    } catch (err) {
      setMessages(prev => [...prev, { role: 'assistant', content: `**Error:** ${err.message}` }]);
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteMemory = async (id) => {
    await fetch(`${API_BASE}/memories/${id}`, { method: 'DELETE' });
    refreshSidebarData();
  };

  const saveSettings = () => {
    if (apiKey) sessionStorage.setItem('gemini_api_key', apiKey);
    else sessionStorage.removeItem('gemini_api_key');
    setShowSettings(false);
  };

  return (
    <div className="flex h-screen bg-gray-50 text-gray-900 dark:bg-gray-950 dark:text-gray-100 font-sans">
      {/* LEFT SIDEBAR: Conversations, Memory & Workspace */}
      <aside className="w-72 border-r border-gray-200 dark:border-gray-800 flex flex-col bg-white dark:bg-gray-900">
        <div className="p-4 border-b border-gray-200 dark:border-gray-800 flex items-center justify-between">
          <div className="flex items-center gap-2 font-bold text-lg tracking-tight">
            <Brain className="w-6 h-6 text-indigo-500" />
            <span>NEXUS AGENT</span>
          </div>
          <button
            onClick={() => setSessionId(`session-${Date.now()}`)}
            className="p-1.5 rounded-lg bg-indigo-600 text-white hover:bg-indigo-500"
            title="New Session"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-6">
          {/* Conversation History */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">History</h3>
            <div className="space-y-1">
              {sessions.map(s => (
                <button
                  key={s}
                  onClick={() => setSessionId(s)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-sm truncate ${
                    s === sessionId
                      ? 'bg-indigo-50 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400 font-medium'
                      : 'hover:bg-gray-100 dark:hover:bg-gray-800'
                  }`}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          {/* Long-Term Memory */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2">Long-Term Memory</h3>
            {memories.length === 0 ? (
              <p className="text-xs text-gray-500">No stored memories yet.</p>
            ) : (
              <div className="space-y-2">
                {memories.map(m => (
                  <div key={m.id} className="p-2 rounded bg-gray-100 dark:bg-gray-800 text-xs flex justify-between items-start gap-2">
                    <div>
                      <span className="font-semibold text-indigo-500">[{m.category}]</span> {m.content}
                    </div>
                    <button onClick={() => handleDeleteMemory(m.id)} className="text-gray-400 hover:text-red-500">
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Sandbox Files */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-gray-400 mb-2 flex items-center gap-1">
              <FolderOpen className="w-3.5 h-3.5" /> Workspace Files
            </h3>
            <ul className="text-xs space-y-1 text-gray-600 dark:text-gray-400">
              {workspaceFiles.length === 0 ? <li>Empty</li> : workspaceFiles.map(f => <li key={f}>• {f}</li>)}
            </ul>
          </div>
        </div>

        {/* Bottom Controls */}
        <div className="p-3 border-t border-gray-200 dark:border-gray-800 flex justify-between">
          <button
            onClick={() => setDarkMode(!darkMode)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
          >
            {darkMode ? <Sun className="w-4 h-4" /> : <Moon className="w-4 h-4" />}
            {darkMode ? 'Light' : 'Dark'}
          </button>
          <button
            onClick={() => setShowSettings(true)}
            className="flex items-center gap-2 px-3 py-1.5 rounded-lg text-sm hover:bg-gray-100 dark:hover:bg-gray-800"
          >
            <Settings className="w-4 h-4" /> Settings
          </button>
        </div>
      </aside>

      {/* CENTER: Main Chat Interface */}
      <main className="flex-1 flex flex-col">
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.length === 0 && (
            <div className="max-w-xl mx-auto text-center mt-20 space-y-3">
              <h2 className="text-2xl font-bold">Unified Autonomous AI Agent</h2>
              <p className="text-sm text-gray-500 dark:text-gray-400">
                Ask me to research markets, write & test Python/web apps, analyze uploaded files, manage tasks, or automate workflows.
              </p>
            </div>
          )}

          {messages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div
                className={`max-w-3xl rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-indigo-600 text-white'
                    : 'bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 prose dark:prose-invert max-w-none'
                }`}
              >
                <ReactMarkdown>{msg.content}</ReactMarkdown>
              </div>
            </div>
          ))}

          {/* Security Authorization Gate Banner */}
          {pendingAction && (
            <div className="max-w-2xl mx-auto p-4 rounded-xl border border-amber-500/50 bg-amber-500/10 space-y-3">
              <div className="flex items-center gap-2 text-amber-500 font-semibold">
                <ShieldAlert className="w-5 h-5" />
                <span>Action Authorization Required</span>
              </div>
              <p className="text-sm">
                The agent requests permission to execute <strong>{pendingAction.tool}</strong> with arguments:
                <code className="block mt-1 p-2 rounded bg-black/20 text-xs">{JSON.stringify(pendingAction.args)}</code>
              </p>
              <div className="flex gap-3">
                <button
                  onClick={() => sendMessage(lastPrompt, pendingAction)}
                  className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-emerald-600 text-white text-sm hover:bg-emerald-500"
                >
                  <CheckCircle className="w-4 h-4" /> Approve & Execute
                </button>
                <button
                  onClick={() => {
                    setPendingAction(null);
                    setMessages(prev => [...prev, { role: 'assistant', content: 'Action denied by user.' }]);
                  }}
                  className="flex items-center gap-1.5 px-4 py-1.5 rounded-lg bg-red-600 text-white text-sm hover:bg-red-500"
                >
                  <XCircle className="w-4 h-4" /> Deny
                </button>
              </div>
            </div>
          )}

          {loading && (
            <div className="flex items-center gap-2 text-sm text-indigo-500">
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Agent planning, invoking tools, and verifying results...</span>
            </div>
          )}
          <div ref={chatEndRef} />
        </div>

        {/* Input Bar */}
        <div className="p-4 border-t border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900">
          {attachedFiles.length > 0 && (
            <div className="flex gap-2 mb-2 text-xs">
              {attachedFiles.map(f => (
                <span key={f} className="px-2 py-1 rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/30">
                  Attached: {f}
                </span>
              ))}
            </div>
          )}
          <div className="max-w-4xl mx-auto flex items-center gap-2">
            <label className="p-2.5 rounded-xl hover:bg-gray-100 dark:hover:bg-gray-800 cursor-pointer" title="Upload File">
              <Paperclip className="w-5 h-5 text-gray-500" />
              <input type="file" className="hidden" onChange={handleFileUpload} />
            </label>

            <button
              onClick={toggleVoiceInput}
              className={`p-2.5 rounded-xl ${isListening ? 'bg-red-500 text-white' : 'hover:bg-gray-100 dark:hover:bg-gray-800 text-gray-500'}`}
              title="Voice Input"
            >
              {isListening ? <MicOff className="w-5 h-5" /> : <Mic className="w-5 h-5" />}
            </button>

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
              placeholder="Assign a goal, research topic, coding task, or workflow..."
              className="flex-1 bg-gray-100 dark:bg-gray-800 rounded-xl px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />

            <button
              onClick={() => sendMessage()}
              disabled={loading}
              className="p-2.5 rounded-xl bg-indigo-600 text-white hover:bg-indigo-500 disabled:opacity-50"
            >
              <Send className="w-5 h-5" />
            </button>
          </div>
        </div>
      </main>

      {/* RIGHT PANEL: Real-Time Agent Activity & Execution Trace */}
      <aside className="w-80 border-l border-gray-200 dark:border-gray-800 bg-white dark:bg-gray-900 flex flex-col">
        <div className="p-4 border-b border-gray-200 dark:border-gray-800 flex items-center gap-2 font-semibold text-sm">
          <Terminal className="w-4 h-4 text-emerald-500" />
          <span>Agent Activity & Tool Trace</span>
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-3 text-xs font-mono">
          {activityLog.length === 0 ? (
            <p className="text-gray-500 font-sans">Tool calls, code executions, and search steps will appear here in real time.</p>
          ) : (
            activityLog.map((step, i) => (
              <div key={i} className="p-2.5 rounded-lg bg-gray-100 dark:bg-gray-800/80 border border-gray-200 dark:border-gray-700 space-y-1">
                <div className="font-bold text-indigo-500 uppercase">{step.type}: {step.tool}</div>
                {step.args && <div className="text-gray-600 dark:text-gray-300 break-all">Args: {JSON.stringify(step.args)}</div>}
                {step.output && (
                  <div className="text-emerald-600 dark:text-emerald-400 max-h-28 overflow-y-auto whitespace-pre-wrap">
                    {step.output}
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </aside>

      {/* SETTINGS MODAL */}
      {showSettings && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50">
          <div className="bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 rounded-2xl p-6 w-full max-w-md space-y-4">
            <h3 className="text-lg font-bold">Agent Configuration</h3>
            <div>
              <label className="block text-xs font-semibold uppercase text-gray-400 mb-1">Gemini API Key (Session Only)</label>
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="AIzaSy... (or leave blank if set in backend .env)"
                className="w-full px-3 py-2 rounded-lg bg-gray-100 dark:bg-gray-800 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold uppercase text-gray-400 mb-1">Reasoning Model</label>
              <select
                value={model}
                onChange={(e) => setModel(e.target.value)}
                className="w-full px-3 py-2 rounded-lg bg-gray-100 dark:bg-gray-800 text-sm"
              >
                <option value="gemini-2.5-flash">Gemini 2.5 Flash (Fast & Capable)</option>
                <option value="gemini-2.5-pro">Gemini 2.5 Pro (Deep Reasoning & Coding)</option>
              </select>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button onClick={() => setShowSettings(false)} className="px-4 py-2 rounded-lg text-sm hover:bg-gray-100 dark:hover:bg-gray-800">
                Cancel
              </button>
              <button onClick={saveSettings} className="px-4 py-2 rounded-lg text-sm bg-indigo-600 text-white hover:bg-indigo-500">
                Save Settings
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
