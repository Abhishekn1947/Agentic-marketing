import { useEffect, useRef, useState, useCallback, Fragment } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  Send, Bot, CheckCircle, XCircle, Sparkles, X,
  ChevronDown, ChevronUp, Wrench, Clock, Zap,
  AlertTriangle, TrendingUp, Eye, EyeOff,
} from 'lucide-react';
import api from '../api/client';
import type { AgentActivity } from '../types';

// ---------------------------------------------------------------------------
// Inline styles (injected once)
// ---------------------------------------------------------------------------

const CUSTOM_STYLES = `
/* Typing dots */
@keyframes typingBounce {
  0%, 60%, 100% { transform: translateY(0); }
  30% { transform: translateY(-6px); }
}
.typing-dot {
  width: 7px; height: 7px; border-radius: 50%;
  background: #94a3b8;
  animation: typingBounce 1.2s ease-in-out infinite;
}
.typing-dot:nth-child(2) { animation-delay: 0.15s; }
.typing-dot:nth-child(3) { animation-delay: 0.3s; }

/* Message entrance */
@keyframes msgIn {
  from { opacity: 0; transform: translateY(12px); }
  to   { opacity: 1; transform: translateY(0); }
}
.msg-enter { animation: msgIn 0.35s ease-out both; }

/* Pulse glow for typing container */
@keyframes pulseGlow {
  0%, 100% { box-shadow: 0 0 0 0 rgba(99,102,241,0.15); }
  50%      { box-shadow: 0 0 0 8px rgba(99,102,241,0); }
}
.pulse-glow { animation: pulseGlow 2s ease-in-out infinite; }

/* Skeleton shimmer */
@keyframes shimmer {
  0%   { background-position: -200% 0; }
  100% { background-position: 200% 0; }
}
.skeleton {
  background: linear-gradient(90deg, #f1f5f9 25%, #e2e8f0 50%, #f1f5f9 75%);
  background-size: 200% 100%;
  animation: shimmer 1.5s ease-in-out infinite;
  border-radius: 6px;
}

/* Markdown tables inside agent messages */
.agent-markdown table {
  width: 100%; border-collapse: collapse; margin: 8px 0; font-size: 0.8rem;
}
.agent-markdown th,
.agent-markdown td {
  border: 1px solid #cbd5e1; padding: 6px 10px; text-align: left;
}
.agent-markdown th { background: #f1f5f9; font-weight: 600; }
.agent-markdown tr:nth-child(even) { background: #f8fafc; }

/* Markdown basics */
.agent-markdown h1, .agent-markdown h2, .agent-markdown h3 {
  font-weight: 700; margin: 10px 0 4px;
}
.agent-markdown h1 { font-size: 1.1rem; }
.agent-markdown h2 { font-size: 1rem; }
.agent-markdown h3 { font-size: 0.9rem; }
.agent-markdown ul, .agent-markdown ol { padding-left: 1.3em; margin: 4px 0; }
.agent-markdown li { margin: 2px 0; }
.agent-markdown code {
  background: #f1f5f9; padding: 1px 5px; border-radius: 4px; font-size: 0.82em;
}
.agent-markdown pre {
  background: #1e293b; color: #e2e8f0; padding: 12px; border-radius: 8px;
  overflow-x: auto; margin: 8px 0; font-size: 0.82em;
}
.agent-markdown pre code { background: none; padding: 0; color: inherit; }
.agent-markdown p { margin: 4px 0; }
.agent-markdown strong { font-weight: 700; }
.agent-markdown blockquote {
  border-left: 3px solid #6366f1; padding-left: 12px; margin: 6px 0;
  color: #475569; font-style: italic;
}

/* Acronym tooltip */
.acronym-tip {
  position: relative; cursor: help;
  border-bottom: 1px dashed currentColor;
}
.acronym-tip::after {
  content: attr(data-tip);
  position: absolute; bottom: 100%; left: 50%; transform: translateX(-50%);
  background: #1e293b; color: #f8fafc; padding: 4px 10px; border-radius: 6px;
  font-size: 0.7rem; white-space: nowrap; pointer-events: none;
  opacity: 0; transition: opacity 0.15s;
  z-index: 50;
}
.acronym-tip:hover::after { opacity: 1; }

/* Approve/reject button pop */
@keyframes popIn {
  0%   { transform: scale(1); }
  50%  { transform: scale(1.12); }
  100% { transform: scale(1); }
}
.btn-pop { animation: popIn 0.3s ease-out; }

/* Recommendation card status transition */
.rec-card { transition: all 0.4s ease; }
`;

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface ChatMessage {
  role: 'user' | 'agent';
  content: string;
  agent_used?: string;
  tools_called?: string[];
  timestamp: Date;
}

// ---------------------------------------------------------------------------
// Agent name + color map
// ---------------------------------------------------------------------------

const AGENT_META: Record<string, { label: string; bg: string; text: string; ring: string }> = {
  budget:          { label: 'Budget Optimizer',  bg: 'bg-amber-100',   text: 'text-amber-700',   ring: 'ring-amber-300' },
  campaign_health: { label: 'Campaign Health',   bg: 'bg-red-100',     text: 'text-red-700',     ring: 'ring-red-300' },
  customer:        { label: 'Customer Intel',    bg: 'bg-emerald-100', text: 'text-emerald-700', ring: 'ring-emerald-300' },
  funnel:          { label: 'Funnel Analyst',    bg: 'bg-purple-100',  text: 'text-purple-700',  ring: 'ring-purple-300' },
  forecast:        { label: 'Forecaster',        bg: 'bg-blue-100',    text: 'text-blue-700',    ring: 'ring-blue-300' },
};

function getAgentMeta(agent: string) {
  return AGENT_META[agent] ?? { label: agent.replace(/_/g, ' '), bg: 'bg-slate-100', text: 'text-slate-700', ring: 'ring-slate-300' };
}

function AgentBadge({ agent }: { agent: string }) {
  const m = getAgentMeta(agent);
  return (
    <span className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold ring-1 ${m.bg} ${m.text} ${m.ring}`}>
      <Bot size={12} />
      {m.label}
    </span>
  );
}

// ---------------------------------------------------------------------------
// Marketing acronym tooltip helper
// ---------------------------------------------------------------------------

const ACRONYMS: Record<string, string> = {
  ROAS: 'Return on Ad Spend',
  CPA:  'Cost per Acquisition',
  CTR:  'Click-Through Rate',
  CVR:  'Conversion Rate',
  AOV:  'Average Order Value',
  CPC:  'Cost per Click',
  CPM:  'Cost per Mille (1k impressions)',
  LTV:  'Lifetime Value',
};

const ACRONYM_REGEX = new RegExp(`\\b(${Object.keys(ACRONYMS).join('|')})\\b`, 'g');

function enrichAcronyms(text: string): (string | React.ReactNode)[] {
  const parts: (string | React.ReactNode)[] = [];
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  const re = new RegExp(ACRONYM_REGEX);
  while ((match = re.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const acr = match[1];
    parts.push(
      <span key={`${match.index}-${acr}`} className="acronym-tip" data-tip={ACRONYMS[acr]}>
        {acr}
      </span>
    );
    lastIndex = re.lastIndex;
  }
  if (lastIndex < text.length) parts.push(text.slice(lastIndex));
  return parts;
}

// ---------------------------------------------------------------------------
// Activity helpers
// ---------------------------------------------------------------------------

const ACTIVITY_ICON: Record<string, React.ReactNode> = {
  routing:           <Zap size={13} className="text-amber-500" />,
  agent_selected:    <Bot size={13} className="text-blue-500" />,
  tools_used:        <Wrench size={13} className="text-purple-500" />,
  response_complete: <CheckCircle size={13} className="text-emerald-500" />,
  error:             <AlertTriangle size={13} className="text-red-500" />,
};

const ACTIVITY_STYLES: Record<string, string> = {
  routing:           'border-l-amber-400 bg-amber-50/70',
  agent_selected:    'border-l-blue-400 bg-blue-50/70',
  tools_used:        'border-l-purple-400 bg-purple-50/70',
  response_complete: 'border-l-emerald-400 bg-emerald-50/70',
  error:             'border-l-red-400 bg-red-50/70',
};

function formatTime(ts: string | Date): string {
  const d = typeof ts === 'string' ? new Date(ts) : ts;
  return d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
}

// ---------------------------------------------------------------------------
// Suggested prompts
// ---------------------------------------------------------------------------

const SUGGESTED_PROMPTS = [
  'How should I reallocate my budget across channels?',
  'Are there any campaigns with performance issues?',
  'Tell me about our gift buyer segment',
  'Where are we losing customers in the funnel?',
  'What budget for Mother\'s Day promotions?',
];

// ---------------------------------------------------------------------------
// Chat Section
// ---------------------------------------------------------------------------

function ChatSection() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [expandedTools, setExpandedTools] = useState<Set<number>>(new Set());
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessions, setSessions] = useState<{session_id: string; first_message: string; message_count: number; last_active: string}[]>([]);
  const [showHistory, setShowHistory] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Load conversation sessions
  useEffect(() => {
    api.get('/agents/conversations').then(r => setSessions(r.data)).catch(() => {});
  }, [messages.length]);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, []);

  useEffect(() => { scrollToBottom(); }, [messages, isTyping, scrollToBottom]);

  function toggleTools(idx: number) {
    setExpandedTools(prev => {
      const next = new Set(prev);
      next.has(idx) ? next.delete(idx) : next.add(idx);
      return next;
    });
  }

  async function handleSend(text?: string) {
    const msg = (text ?? input).trim();
    if (!msg || isTyping) return;

    const userMsg: ChatMessage = { role: 'user', content: msg, timestamp: new Date() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsTyping(true);

    try {
      const res = await api.post('/agents/chat', { message: msg, session_id: sessionId });
      if (!sessionId) setSessionId(res.data.session_id);
      const agentMsg: ChatMessage = {
        role: 'agent',
        content: res.data.response,
        agent_used: res.data.agent_used,
        tools_called: res.data.tools_called,
        timestamp: new Date(),
      };
      setMessages(prev => [...prev, agentMsg]);
    } catch {
      setMessages(prev => [...prev, {
        role: 'agent',
        content: 'Something went wrong. Please try again.',
        timestamp: new Date(),
      }]);
    } finally {
      setIsTyping(false);
      inputRef.current?.focus();
    }
  }

  function handleKeyDown(e: React.KeyboardEvent) {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  }

  return (
    <div className="bg-white rounded-2xl shadow-md border border-slate-200/60 flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="px-6 py-4 border-b border-slate-100 flex items-center gap-3 bg-gradient-to-r from-indigo-50/60 to-white">
        <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-sm">
          <Sparkles size={18} className="text-white" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-slate-800">AI Marketing Agents</h2>
          <p className="text-[11px] text-slate-400">5 specialized agents at your service</p>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <button
            onClick={() => setShowHistory(!showHistory)}
            className="text-xs px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-600 transition-colors flex items-center gap-1"
          >
            <Clock size={12} />
            History {sessions.length > 0 && `(${sessions.length})`}
          </button>
          <button
            onClick={() => { setMessages([]); setSessionId(null); setExpandedTools(new Set()); }}
            className="text-xs px-2.5 py-1 rounded-lg bg-indigo-50 hover:bg-indigo-100 text-indigo-600 transition-colors"
          >
            + New Chat
          </button>
        </div>
      </div>

      {/* Conversation history dropdown */}
      {showHistory && sessions.length > 0 && (
        <div className="border-b border-slate-100 bg-slate-50/80 px-4 py-2 max-h-48 overflow-y-auto">
          <p className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-1">Previous Conversations</p>
          {sessions.map(s => (
            <button
              key={s.session_id}
              onClick={async () => {
                try {
                  const res = await api.get(`/agents/conversations/${s.session_id}`);
                  const loaded: ChatMessage[] = res.data.map((m: any) => ({
                    role: m.role, content: m.content,
                    agent_used: m.agent_used, tools_called: m.tools_called,
                    timestamp: new Date(m.created_at),
                  }));
                  setMessages(loaded);
                  setSessionId(s.session_id);
                  setShowHistory(false);
                } catch { /* ignore */ }
              }}
              className={`w-full text-left px-3 py-1.5 rounded-lg text-xs hover:bg-white transition-colors mb-0.5 ${
                sessionId === s.session_id ? 'bg-white shadow-sm ring-1 ring-indigo-200' : ''
              }`}
            >
              <span className="font-medium text-slate-700 truncate block">{s.first_message || 'Conversation'}</span>
              <span className="text-[10px] text-slate-400">{s.message_count} msgs</span>
            </button>
          ))}
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-5 py-4 space-y-5 min-h-0 bg-gradient-to-b from-slate-50/40 to-white">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full gap-5">
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-100 to-purple-100 flex items-center justify-center">
              <Bot size={32} className="text-indigo-400" />
            </div>
            <div className="text-center">
              <p className="text-sm font-medium text-slate-600">Ask anything about your marketing data</p>
              <p className="text-xs text-slate-400 mt-1">Our AI agents will route your question to the best specialist</p>
            </div>
            <div className="flex flex-wrap gap-2 mt-1 max-w-lg justify-center">
              {SUGGESTED_PROMPTS.map(q => (
                <button
                  key={q}
                  onClick={() => handleSend(q)}
                  className="text-xs bg-white border border-slate-200 hover:border-indigo-300 hover:bg-indigo-50 text-slate-600 hover:text-indigo-700 px-3.5 py-2 rounded-xl transition-all duration-200 shadow-sm hover:shadow"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'} msg-enter`}>
            <div className={`max-w-[85%] ${msg.role === 'user' ? '' : ''}`}>
              {/* Agent badge */}
              {msg.role === 'agent' && msg.agent_used && (
                <div className="mb-1.5 flex items-center gap-2">
                  <AgentBadge agent={msg.agent_used} />
                </div>
              )}

              {/* Bubble */}
              <div
                className={`rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-gradient-to-br from-indigo-600 to-blue-600 text-white rounded-br-md shadow-md'
                    : 'bg-white border border-slate-200 text-slate-800 rounded-bl-md shadow-sm'
                }`}
              >
                {msg.role === 'agent' ? (
                  <div className="agent-markdown">
                    <ReactMarkdown
                      components={{
                        // Enrich text nodes with acronym tooltips
                        p: ({ children }) => (
                          <p>
                            {Array.isArray(children)
                              ? children.map((child, ci) =>
                                  typeof child === 'string'
                                    ? <Fragment key={ci}>{enrichAcronyms(child)}</Fragment>
                                    : child
                                )
                              : typeof children === 'string'
                              ? enrichAcronyms(children)
                              : children}
                          </p>
                        ),
                        li: ({ children }) => (
                          <li>
                            {Array.isArray(children)
                              ? children.map((child, ci) =>
                                  typeof child === 'string'
                                    ? <Fragment key={ci}>{enrichAcronyms(child)}</Fragment>
                                    : child
                                )
                              : typeof children === 'string'
                              ? enrichAcronyms(children)
                              : children}
                          </li>
                        ),
                        td: ({ children }) => (
                          <td>
                            {Array.isArray(children)
                              ? children.map((child, ci) =>
                                  typeof child === 'string'
                                    ? <Fragment key={ci}>{enrichAcronyms(child)}</Fragment>
                                    : child
                                )
                              : typeof children === 'string'
                              ? enrichAcronyms(children)
                              : children}
                          </td>
                        ),
                      }}
                    >
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                ) : (
                  <p className="whitespace-pre-wrap">{msg.content}</p>
                )}
              </div>

              {/* Meta row */}
              <div className={`flex items-center gap-2 mt-1.5 ${msg.role === 'user' ? 'justify-end' : ''}`}>
                <Clock size={10} className="text-slate-300" />
                <span className="text-[10px] text-slate-400">{formatTime(msg.timestamp)}</span>

                {/* Tools called — collapsible */}
                {msg.role === 'agent' && msg.tools_called && msg.tools_called.length > 0 && (
                  <button
                    onClick={() => toggleTools(i)}
                    className="flex items-center gap-1 text-[10px] text-purple-500 hover:text-purple-700 transition-colors ml-1"
                  >
                    <Wrench size={10} />
                    {msg.tools_called.length} tool{msg.tools_called.length > 1 ? 's' : ''} used
                    {expandedTools.has(i) ? <ChevronUp size={10} /> : <ChevronDown size={10} />}
                  </button>
                )}
              </div>

              {/* Expanded tools list */}
              {msg.role === 'agent' && expandedTools.has(i) && msg.tools_called && msg.tools_called.length > 0 && (
                <div className="mt-1.5 flex flex-wrap gap-1.5 msg-enter">
                  {msg.tools_called.map(t => (
                    <span key={t} className="inline-flex items-center gap-1 text-[10px] bg-purple-50 text-purple-600 border border-purple-200 px-2 py-0.5 rounded-lg font-medium">
                      <Wrench size={9} />
                      {t}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}

        {/* Typing indicator */}
        {isTyping && (
          <div className="flex justify-start msg-enter">
            <div className="bg-white border border-slate-200 rounded-2xl rounded-bl-md px-5 py-3.5 shadow-sm pulse-glow">
              <div className="flex gap-1.5 items-center">
                <div className="typing-dot" />
                <div className="typing-dot" />
                <div className="typing-dot" />
                <span className="text-[10px] text-slate-400 ml-2">Agent is thinking...</span>
              </div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input area */}
      <div className="p-4 border-t border-slate-100 bg-white">
        <div className="flex gap-3 items-end">
          <textarea
            ref={inputRef}
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask the AI agents anything..."
            rows={1}
            className="flex-1 px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500/40 focus:border-indigo-400 placeholder-slate-400 resize-none transition-all"
          />
          <button
            onClick={() => handleSend()}
            disabled={!input.trim() || isTyping}
            className="px-5 py-2.5 bg-gradient-to-r from-indigo-600 to-blue-600 text-white rounded-xl hover:from-indigo-700 hover:to-blue-700 disabled:opacity-40 disabled:cursor-not-allowed transition-all flex items-center gap-2 text-sm font-semibold shadow-md hover:shadow-lg active:scale-[0.97]"
          >
            <Send size={15} />
            Send
          </button>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Activity Log
// ---------------------------------------------------------------------------

function ActivityLog() {
  const [events, setEvents] = useState<AgentActivity[]>([]);
  const [connected, setConnected] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  // Load persisted history on mount
  useEffect(() => {
    api.get('/agents/activity').then(res => {
      if (Array.isArray(res.data) && res.data.length > 0) {
        setEvents(res.data);
      }
    }).catch(() => {});
  }, []);

  useEffect(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/agent-activity`;
    let ws: WebSocket | null = null;
    let retryTimeout: ReturnType<typeof setTimeout>;
    let disposed = false;

    function connect() {
      if (disposed) return;
      ws = new WebSocket(wsUrl);
      ws.onopen = () => { if (!disposed) setConnected(true); };
      ws.onmessage = (event) => {
        if (disposed) return;
        try {
          const data: AgentActivity = JSON.parse(event.data);
          if (!data.timestamp) data.timestamp = new Date().toISOString();
          setEvents(prev => {
            const last = prev[prev.length - 1];
            if (last && last.type === data.type && last.detail === data.detail
                && last.timestamp === data.timestamp) return prev;
            return [...prev.slice(-99), data];
          });
        } catch { /* ignore */ }
      };
      ws.onclose = () => { if (!disposed) { setConnected(false); retryTimeout = setTimeout(connect, 3000); } };
      ws.onerror = () => ws?.close();
    }

    connect();
    return () => { disposed = true; clearTimeout(retryTimeout); ws?.close(); };
  }, []);

  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [events]);

  return (
    <div className="bg-white rounded-2xl shadow-md border border-slate-200/60 flex flex-col h-full overflow-hidden">
      <div className="px-4 py-3 border-b border-slate-100 flex items-center gap-2">
        <Zap size={14} className="text-amber-500" />
        <h3 className="text-sm font-bold text-slate-800">Agent Activity</h3>
        <div className="ml-auto flex items-center gap-2">
          {events.length > 0 && (
            <button onClick={() => setEvents([])} className="text-[10px] text-slate-400 hover:text-red-500 transition-colors" title="Clear activity">✕</button>
          )}
          <span className={`flex items-center gap-1.5 text-xs font-medium ${connected ? 'text-emerald-600' : 'text-slate-400'}`}>
            <span className={`w-2 h-2 rounded-full ${connected ? 'bg-emerald-500 animate-pulse' : 'bg-slate-300'}`} />
            {connected ? 'Live' : 'Reconnecting...'}
          </span>
        </div>
      </div>
      <div ref={scrollRef} className="flex-1 overflow-y-auto p-3 space-y-2 min-h-0">
        {events.length === 0 && (
          <div className="flex flex-col items-center justify-center py-8 text-slate-400 gap-2">
            <Clock size={24} className="text-slate-300" />
            <p className="text-xs">Waiting for agent activity...</p>
          </div>
        )}
        {events.map((evt, i) => (
          <div
            key={i}
            className={`border-l-4 rounded-r-xl px-3 py-2.5 msg-enter ${ACTIVITY_STYLES[evt.type] || 'border-l-slate-400 bg-slate-50/70'}`}
          >
            <div className="flex items-center gap-2 mb-0.5">
              {ACTIVITY_ICON[evt.type] ?? <Clock size={13} className="text-slate-400" />}
              <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500">
                {evt.type.replace(/_/g, ' ')}
              </span>
              {evt.agent && (
                <span className="text-[10px] ml-1">
                  <AgentBadge agent={evt.agent} />
                </span>
              )}
              <span className="text-[10px] text-slate-400 ml-auto tabular-nums">{formatTime(evt.timestamp)}</span>
            </div>
            <p className="text-xs text-slate-700 leading-relaxed mt-0.5">{evt.detail}</p>
            {evt.tools && evt.tools.length > 0 && (
              <div className="flex gap-1 mt-1.5 flex-wrap">
                {evt.tools.map(t => (
                  <span key={t} className="inline-flex items-center gap-0.5 text-[10px] bg-white/80 text-purple-600 border border-purple-200 px-1.5 py-0.5 rounded-md font-medium">
                    <Wrench size={9} /> {t}
                  </span>
                ))}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Recommendations Panel
// ---------------------------------------------------------------------------

interface FullRec {
  id: number; agent: string; title: string;
  reasoning: string; action: string; expected_outcome: string;
  impact_value: string; impact_level: string;
  data_points: Record<string, number>;
  status: string; approval_note?: string;
}

// Modal for recommendation detail
function RecModal({ rec, onClose, onAction }: { rec: FullRec; onClose: () => void; onAction: (id: number, s: 'approved' | 'rejected') => void }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 backdrop-blur-sm" onClick={onClose}>
      <div className="bg-white rounded-2xl shadow-2xl border border-slate-200 w-full max-w-lg mx-4 max-h-[85vh] overflow-y-auto" onClick={e => e.stopPropagation()}>
        {/* Header */}
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between bg-gradient-to-r from-indigo-50 to-white rounded-t-2xl">
          <div className="flex items-center gap-3">
            <AgentBadge agent={rec.agent} />
            <div className="flex items-center gap-1.5">
              <span className={`text-[9px] font-bold uppercase tracking-wide px-2 py-0.5 rounded-full ring-1 ${
                rec.impact_level === 'critical' ? 'bg-red-100 text-red-700 ring-red-200'
                : rec.impact_level === 'high' ? 'bg-orange-100 text-orange-700 ring-orange-200'
                : 'bg-amber-100 text-amber-700 ring-amber-200'
              }`}>{rec.impact_level}</span>
              {rec.impact_value && <span className="text-[10px] font-bold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded-full">{rec.impact_value}</span>}
            </div>
          </div>
          <button onClick={onClose} className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400"><X size={18} /></button>
        </div>

        <div className="p-6 space-y-4">
          <h3 className="text-lg font-bold text-slate-800">{rec.title}</h3>

          <div className="bg-slate-50 rounded-xl p-4 border border-slate-100">
            <p className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2">💡 Why this recommendation</p>
            <p className="text-sm text-slate-700 leading-relaxed">{rec.reasoning}</p>
          </div>

          <div className="bg-blue-50 rounded-xl p-4 border border-blue-100">
            <p className="text-xs font-bold uppercase tracking-wider text-blue-400 mb-2">🎯 Recommended action</p>
            <p className="text-sm text-blue-800 leading-relaxed font-medium">{rec.action}</p>
          </div>

          <div className="bg-emerald-50 rounded-xl p-4 border border-emerald-100">
            <p className="text-xs font-bold uppercase tracking-wider text-emerald-400 mb-2">
              {rec.status === 'approved' ? '✅ What will happen (approved)' : '📊 Expected outcome if approved'}
            </p>
            <p className="text-sm text-emerald-800 leading-relaxed">{rec.expected_outcome}</p>
          </div>

          {rec.data_points && Object.keys(rec.data_points).length > 0 && (
            <div className="bg-violet-50 rounded-xl p-4 border border-violet-100">
              <p className="text-xs font-bold uppercase tracking-wider text-violet-400 mb-2">📈 Supporting data</p>
              <div className="flex flex-wrap gap-2">
                {Object.entries(rec.data_points).map(([k, v]) => (
                  <span key={k} className="text-xs bg-white border border-violet-200 text-violet-700 px-2.5 py-1 rounded-lg">
                    {k.replace(/_/g, ' ')}: <strong>{typeof v === 'number' ? v.toLocaleString() : v}</strong>
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Footer actions */}
        <div className="px-6 py-4 border-t border-slate-100 bg-slate-50/50 rounded-b-2xl">
          {rec.status === 'pending' && (
            <div className="flex gap-3">
              <button onClick={() => { onAction(rec.id, 'approved'); onClose(); }}
                className="flex-1 flex items-center justify-center gap-2 px-4 py-2.5 bg-emerald-600 text-white rounded-xl text-sm font-semibold hover:bg-emerald-700 transition-all active:scale-[0.98] shadow-sm">
                <CheckCircle size={16} /> Approve & Execute
              </button>
              <button onClick={() => { onAction(rec.id, 'rejected'); onClose(); }}
                className="flex items-center gap-2 px-4 py-2.5 bg-white border border-slate-200 text-slate-600 rounded-xl text-sm font-medium hover:bg-red-50 hover:text-red-700 hover:border-red-200 transition-all active:scale-[0.98]">
                <XCircle size={16} /> Reject
              </button>
            </div>
          )}
          {rec.status === 'approved' && (
            <div className="flex items-center gap-2 text-sm text-emerald-700 bg-emerald-100 px-4 py-2.5 rounded-xl">
              <CheckCircle size={16} /> <strong>Approved</strong> — Action will be executed automatically via n8n workflow
            </div>
          )}
          {rec.status === 'rejected' && (
            <div className="flex items-center gap-2 text-sm text-red-600 bg-red-100 px-4 py-2.5 rounded-xl">
              <XCircle size={16} /> Rejected — No action taken
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function RecommendationsPanel() {
  const [recs, setRecs] = useState<FullRec[]>([]);
  const [loadState, setLoadState] = useState<'init' | 'loaded' | 'empty'>('init');
  const [generating, setGenerating] = useState(false);
  const [modalRec, setModalRec] = useState<FullRec | null>(null);

  // On mount: load from DB. If DB has recs, show them. If empty, show generate button.
  useEffect(() => {
    api.get('/agents/recommendations').then(r => {
      const data = Array.isArray(r.data) ? r.data : [];
      setRecs(data);
      setLoadState(data.length > 0 ? 'loaded' : 'empty');
    }).catch(() => {
      setLoadState('empty');
    });
  }, []);

  async function handleGenerate() {
    setGenerating(true);
    try {
      await api.post('/agents/recommendations/generate?count=5');
      // Fetch the newly generated recs
      const r = await api.get('/agents/recommendations');
      const data = Array.isArray(r.data) ? r.data : [];
      setRecs(data);
      setLoadState(data.length > 0 ? 'loaded' : 'empty');
    } catch { /* */ }
    finally { setGenerating(false); }
  }

  async function handleAction(id: number, status: 'approved' | 'rejected') {
    try {
      await api.put(`/agents/recommendations/${id}`, { status });
      setRecs(prev => prev.map(r => (r.id === id ? { ...r, status } : r)));
    } catch { /* */ }
  }

  function handleClear() {
    setRecs([]);
    setLoadState('empty');
  }

  const levelColor: Record<string, string> = {
    critical: 'bg-red-100 text-red-700 ring-red-200',
    high: 'bg-orange-100 text-orange-700 ring-orange-200',
    medium: 'bg-amber-100 text-amber-700 ring-amber-200',
    low: 'bg-blue-100 text-blue-700 ring-blue-200',
  };

  return (
    <>
      {/* Modal */}
      {modalRec && <RecModal rec={modalRec} onClose={() => setModalRec(null)} onAction={handleAction} />}

      <div className="bg-white rounded-2xl shadow-md border border-slate-200/60 flex flex-col h-full overflow-hidden">
        {/* Header — show when we have recs */}
        {loadState === 'loaded' && recs.length > 0 && (
          <div className="px-4 py-3 border-b border-slate-100">
            <div className="flex items-center gap-2">
              <TrendingUp size={14} className="text-indigo-500" />
              <h3 className="text-sm font-bold text-slate-800">AI Recommendations</h3>
              {recs.filter(r => r.status === 'pending').length > 0 && (
                <span className="text-[9px] bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full font-bold">{recs.filter(r => r.status === 'pending').length} pending</span>
              )}
              <div className="ml-auto flex items-center gap-1.5">
                <button onClick={handleClear} className="text-[10px] font-medium px-2 py-1 rounded-lg bg-slate-100 text-slate-400 hover:bg-red-100 hover:text-red-600 transition-colors" title="Clear view">✕</button>
                <button onClick={handleGenerate} disabled={generating}
                  className={`text-[10px] font-semibold px-2.5 py-1 rounded-lg transition-all ${generating ? 'bg-indigo-200 text-indigo-400 animate-pulse' : 'bg-indigo-100 text-indigo-700 hover:bg-indigo-200'}`}>
                  {generating ? '⏳' : '↻'} Regenerate
                </button>
              </div>
            </div>
          </div>
        )}

        <div className="flex-1 overflow-y-auto min-h-0 custom-scrollbar">
          {/* Loading from DB on initial mount */}
          {loadState === 'init' && (
            <div className="p-3 space-y-3">
              {[1,2,3].map(n => <div key={n} className="skeleton h-16 w-full rounded-xl" />)}
            </div>
          )}

          {/* Empty state — no recs in DB, show generate button */}
          {loadState === 'empty' && !generating && (
            <div className="flex flex-col items-center justify-center h-full gap-4 p-6">
              <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-indigo-100 to-purple-100 flex items-center justify-center">
                <Sparkles size={28} className="text-indigo-500" />
              </div>
              <div className="text-center">
                <h4 className="text-sm font-bold text-slate-700">AI-Powered Recommendations</h4>
                <p className="text-xs text-slate-400 mt-1 max-w-[220px]">Analyze live marketing data and get actionable recommendations with full reasoning</p>
              </div>
              <button onClick={handleGenerate}
                className="px-5 py-2.5 bg-gradient-to-r from-indigo-500 to-purple-600 text-white rounded-xl text-sm font-semibold hover:from-indigo-600 hover:to-purple-700 shadow-md hover:shadow-lg transition-all active:scale-95">
                ✨ Generate Recommendations
              </button>
              <p className="text-[9px] text-slate-400">Uses Sonnet · ~$0.03 · Analyzes 6 data dimensions</p>
            </div>
          )}

          {/* Generating state */}
          {generating && (
            <div className="flex flex-col items-center justify-center h-full gap-3 p-6">
              <div className="loading-spinner" />
              <p className="text-xs text-slate-500 animate-pulse">Analyzing channel, campaign, funnel & customer data...</p>
            </div>
          )}

          {/* Recommendation cards — loaded from DB or just generated */}
          {loadState === 'loaded' && !generating && (
            <div className="p-3 space-y-2">
              {recs.map(rec => (
                <div key={rec.id}
                  onClick={() => setModalRec(rec)}
                  className={`border rounded-xl p-3 cursor-pointer transition-all hover:shadow-sm ${
                    rec.status === 'approved' ? 'border-emerald-200 bg-emerald-50/30'
                    : rec.status === 'rejected' ? 'border-red-200 bg-red-50/30 opacity-50'
                    : 'border-slate-200 hover:border-indigo-300'
                  }`}>
                  <div className="flex items-center justify-between gap-2 mb-1">
                    <AgentBadge agent={rec.agent} />
                    <div className="flex items-center gap-1">
                      <span className={`text-[8px] font-bold uppercase px-1.5 py-0.5 rounded-full ring-1 ${levelColor[rec.impact_level] || levelColor.medium}`}>{rec.impact_level}</span>
                      {rec.status !== 'pending' && (
                        rec.status === 'approved'
                          ? <CheckCircle size={14} className="text-emerald-500" />
                          : <XCircle size={14} className="text-red-400" />
                      )}
                    </div>
                  </div>
                  <h4 className="text-xs font-semibold text-slate-800 mt-1">{rec.title}</h4>
                  <p className="text-[10px] text-slate-400 mt-0.5 line-clamp-1">{rec.reasoning}</p>
                  {rec.impact_value && (
                    <span className="text-[9px] font-bold text-indigo-600 mt-1 inline-block">{rec.impact_value}</span>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </>
  );
}

// ---------------------------------------------------------------------------
// Main Page
// ---------------------------------------------------------------------------

const AGENT_INFO = [
  { key: 'budget', label: 'Budget Optimizer', desc: 'Analyzes ROAS, recommends budget shifts across channels', model: 'Haiku', color: 'amber', icon: '💰' },
  { key: 'campaign_health', label: 'Campaign Health', desc: 'Detects CPA spikes, creative fatigue, anomalies', model: 'Haiku', color: 'red', icon: '🩺' },
  { key: 'customer', label: 'Customer Intel', desc: 'RAG-powered profiles, gift buyer analysis, product recs', model: 'Sonnet', color: 'emerald', icon: '👥' },
  { key: 'funnel', label: 'Funnel Analyst', desc: 'Conversion drop-off analysis by device & source', model: 'Haiku', color: 'purple', icon: '🔄' },
  { key: 'forecast', label: 'Forecaster', desc: 'Seasonal trends, holiday budget planning', model: 'Haiku', color: 'blue', icon: '📈' },
];

const AGENT_COLORS: Record<string, { bg: string; border: string; text: string }> = {
  amber:   { bg: 'bg-amber-50',   border: 'border-amber-200',   text: 'text-amber-700' },
  red:     { bg: 'bg-red-50',     border: 'border-red-200',     text: 'text-red-700' },
  emerald: { bg: 'bg-emerald-50', border: 'border-emerald-200', text: 'text-emerald-700' },
  purple:  { bg: 'bg-purple-50',  border: 'border-purple-200',  text: 'text-purple-700' },
  blue:    { bg: 'bg-blue-50',    border: 'border-blue-200',    text: 'text-blue-700' },
};

export default function AgentsPage() {
  const [showAgents, setShowAgents] = useState(true);

  return (
    <>
      <style>{CUSTOM_STYLES}</style>
      <div className="flex flex-col gap-4 h-[calc(100vh-8rem)]">

        {/* Agent cards banner */}
        <div className="flex items-center gap-2">
          <button onClick={() => setShowAgents(!showAgents)}
            className="text-xs px-2.5 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-600 transition-colors flex items-center gap-1 shrink-0">
            {showAgents ? <EyeOff size={12} /> : <Eye size={12} />}
            {showAgents ? 'Hide' : 'Show'} Agents
          </button>
          {!showAgents && (
            <div className="flex gap-2 overflow-x-auto">
              {AGENT_INFO.map(a => {
                const c = AGENT_COLORS[a.color];
                return (
                  <span key={a.key} className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium ${c.bg} ${c.text} border ${c.border} whitespace-nowrap`}>
                    {a.icon} {a.label}
                  </span>
                );
              })}
            </div>
          )}
        </div>

        {showAgents && (
          <div className="grid grid-cols-5 gap-3 shrink-0 fade-in">
            {AGENT_INFO.map(a => {
              const c = AGENT_COLORS[a.color];
              return (
                <div key={a.key} className={`${c.bg} border ${c.border} rounded-xl p-3 transition-all hover:shadow-md`}>
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-lg">{a.icon}</span>
                    <span className={`text-xs font-bold ${c.text}`}>{a.label}</span>
                  </div>
                  <p className="text-[10px] text-slate-500 leading-tight">{a.desc}</p>
                  <span className={`inline-block mt-1.5 text-[9px] font-semibold px-1.5 py-0.5 rounded ${
                    a.model === 'Sonnet' ? 'bg-pink-100 text-pink-700' : 'bg-blue-100 text-blue-700'
                  }`}>{a.model}</span>
                </div>
              );
            })}
          </div>
        )}

        {/* Main layout */}
        <div className="flex gap-4 flex-1 min-h-0">
          <div className="w-[60%] flex flex-col min-h-0">
            <ChatSection />
          </div>
          <div className="w-[40%] flex flex-col gap-3 min-h-0">
            <div className="flex-1 min-h-0">
              <ActivityLog />
            </div>
            <div className="flex-1 min-h-0">
              <RecommendationsPanel />
            </div>
          </div>
        </div>
      </div>
    </>
  );
}
