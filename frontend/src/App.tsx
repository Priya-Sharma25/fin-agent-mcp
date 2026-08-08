import React, { useState, useRef, useEffect, useMemo, useCallback } from 'react';
import { Send, Terminal, Loader2, Code2, Database, AlertCircle, CheckCircle2, LineChart as LineChartIcon, WifiOff } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import Papa from 'papaparse';

type TraceEvent = {
  id: string;
  type: 'token' | 'tool_call_chunk' | 'tool_start' | 'tool_end' | 'error' | 'done';
  tool?: string;
  input?: any;
  output?: string;
  content?: string;
  args?: string;
};

type Message = {
  id: string;
  role: 'user' | 'agent';
  content: string;
};

const ChartViewer = ({ csvData }: { csvData: string }) => {
  const chartData = useMemo(() => {
    if (!csvData) return [];
    try {
      const parsed = Papa.parse(csvData.trim(), { header: true, skipEmptyLines: true });
      return parsed.data.map((row: any) => ({
        Date: row.Date ? row.Date.split(' ')[0] : row.Datetime ? row.Datetime.split(' ')[0] : '',
        Close: parseFloat(row.Close)
      })).filter((row: any) => !isNaN(row.Close));
    } catch (e) {
      return [];
    }
  }, [csvData]);

  if (chartData.length === 0) return <div className="text-xs text-slate-500">No chart data available.</div>;

  return (
    <div className="h-48 w-full mt-3 bg-slate-950 rounded-lg p-2 border border-emerald-900/30">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 5, right: 5, bottom: 5, left: -20 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" vertical={false} />
          <XAxis dataKey="Date" stroke="#475569" fontSize={10} tickMargin={8} minTickGap={20} />
          <YAxis stroke="#475569" fontSize={10} domain={['auto', 'auto']} />
          <Tooltip 
            contentStyle={{ backgroundColor: '#0f172a', border: '1px solid #334155', borderRadius: '8px', fontSize: '12px', color: '#f8fafc' }}
            itemStyle={{ color: '#34d399' }}
          />
          <Line type="monotone" dataKey="Close" stroke="#10b981" strokeWidth={2} dot={false} activeDot={{ r: 4 }} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default function App() {
  const [messages, setMessages] = useState<Message[]>([
    { id: '1', role: 'agent', content: 'Hello! I am your Autonomous Financial Research Agent. I can fetch live stock data and execute quantitative python scripts. What would you like to analyze?' }
  ]);
  const [input, setInput] = useState('');
  const [traces, setTraces] = useState<TraceEvent[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [connectionError, setConnectionError] = useState(false);

  const socketRef = useRef<WebSocket | null>(null);
  const isProcessingRef = useRef(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const tracesEndRef = useRef<HTMLDivElement>(null);

  // Keep the ref in sync with the state
  useEffect(() => {
    isProcessingRef.current = isProcessing;
  }, [isProcessing]);

  const scrollToBottom = (ref: React.RefObject<HTMLDivElement>) => {
    ref.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom(messagesEndRef);
  }, [messages]);

  useEffect(() => {
    scrollToBottom(tracesEndRef);
  }, [traces]);

  // WebSocket connection — runs ONCE on mount, no dependency on isProcessing
  useEffect(() => {
    const ws = new WebSocket('ws://127.0.0.1:8000/ws/chat');
    
    ws.onopen = () => {
      console.log('Connected to agent WebSocket');
      socketRef.current = ws;
      setIsConnected(true);
      setConnectionError(false);
    };
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        const traceEvent: TraceEvent = { ...data, id: Math.random().toString(36).substr(2, 9) };
        
        if (data.type === 'token') {
          setMessages((prev) => {
            const lastMsg = prev[prev.length - 1];
            // Use ref to read isProcessing without stale closure
            if (lastMsg && lastMsg.role === 'agent' && isProcessingRef.current) {
              return [
                ...prev.slice(0, -1),
                { ...lastMsg, content: lastMsg.content + data.content }
              ];
            } else if (isProcessingRef.current) {
              return [...prev, { id: traceEvent.id, role: 'agent', content: data.content }];
            }
            return prev;
          });
        } else if (data.type === 'done' || data.type === 'error') {
          setIsProcessing(false);
          setTraces((prev) => [...prev, traceEvent]);
        } else {
          setTraces((prev) => [...prev, traceEvent]);
        }
      } catch (err) {
        console.error('Failed to parse websocket message', err);
      }
    };
    
    ws.onerror = () => {
      console.error('WebSocket connection failed');
      setConnectionError(true);
      setIsConnected(false);
    };

    ws.onclose = () => {
      console.log('Disconnected from agent WebSocket');
      socketRef.current = null;
      setIsConnected(false);
      setIsProcessing(false);
    };

    return () => {
      ws.close();
    };
  }, []); // Empty dependency array — connect once on mount

  const handleSubmit = useCallback((e: React.FormEvent) => {
    e.preventDefault();
    const ws = socketRef.current;
    if (!input.trim() || !ws || ws.readyState !== WebSocket.OPEN) return;
    
    const newMessage: Message = { id: Date.now().toString(), role: 'user', content: input };
    setMessages((prev) => [...prev, newMessage]);
    setInput('');
    setIsProcessing(true);
    setTraces([]);
    
    setMessages((prev) => [...prev, { id: 'temp-agent', role: 'agent', content: '' }]);
    ws.send(JSON.stringify({ query: newMessage.content }));
  }, [input]);

  const renderTraceIcon = (type: string, toolName?: string) => {
    if (type === 'error') return <AlertCircle className="w-4 h-4 text-rose-500" />;
    if (type === 'done') return <CheckCircle2 className="w-4 h-4 text-emerald-500" />;
    if (toolName === 'fetch_historical_prices') return <LineChartIcon className="w-4 h-4 text-purple-400" />;
    if (toolName?.includes('code') || toolName?.includes('python')) return <Code2 className="w-4 h-4 text-blue-400" />;
    return <Database className="w-4 h-4 text-amber-400" />;
  };

  return (
    <div className="flex h-screen bg-slate-950 text-slate-200 overflow-hidden font-sans">
      
      {/* Main Chat Area */}
      <div className="flex flex-col flex-1 border-r border-slate-800">
        <header className="px-6 py-4 border-b border-slate-800 bg-slate-900/50 backdrop-blur-sm flex items-center justify-between">
          <div>
            <h1 className="text-xl font-semibold bg-gradient-to-r from-blue-400 to-emerald-400 bg-clip-text text-transparent">
              Autonomous Financial Agent
            </h1>
            <p className="text-sm text-slate-400">Powered by LangGraph & MCP</p>
          </div>
          {/* Connection status indicator */}
          <div className="flex items-center space-x-2">
            <span className={`inline-flex h-2.5 w-2.5 rounded-full ${isConnected ? 'bg-emerald-500' : 'bg-rose-500'}`}></span>
            <span className="text-xs text-slate-400">{isConnected ? 'Connected' : 'Disconnected'}</span>
          </div>
        </header>

        {/* Connection error banner */}
        {connectionError && (
          <div className="mx-4 mt-4 px-4 py-3 bg-rose-950/50 border border-rose-900/50 rounded-lg flex items-center space-x-3">
            <WifiOff className="w-5 h-5 text-rose-400 flex-shrink-0" />
            <div>
              <p className="text-sm text-rose-300 font-medium">Cannot connect to backend</p>
              <p className="text-xs text-rose-400/80">Make sure the FastAPI server is running on port 8000.</p>
            </div>
          </div>
        )}
        
        <div className="flex-1 overflow-y-auto p-6 space-y-6">
          {messages.map((msg) => (
            <div key={msg.id} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-2xl px-5 py-3.5 shadow-sm ${
                msg.role === 'user' 
                  ? 'bg-blue-600 text-white rounded-br-none' 
                  : 'bg-slate-800 text-slate-200 rounded-bl-none border border-slate-700'
              }`}>
                <p className="whitespace-pre-wrap leading-relaxed text-[15px]">{msg.content}</p>
                {msg.role === 'agent' && msg.content === '' && isProcessing && (
                  <div className="flex items-center space-x-2 text-slate-400 h-6">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span className="text-sm animate-pulse">Thinking...</span>
                  </div>
                )}
              </div>
            </div>
          ))}
          <div ref={messagesEndRef} />
        </div>

        <div className="p-4 bg-slate-900 border-t border-slate-800">
          <form onSubmit={handleSubmit} className="relative flex items-center">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={isProcessing || !isConnected}
              placeholder={!isConnected ? "Waiting for backend..." : isProcessing ? "Agent is working..." : "Analyze AAPL's 1-month trend..."}
              className="w-full bg-slate-950 border border-slate-700 rounded-full py-3.5 pl-6 pr-14 text-slate-200 placeholder:text-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:border-blue-500 transition-all shadow-inner"
            />
            <button
              type="submit"
              disabled={isProcessing || !input.trim() || !isConnected}
              className="absolute right-2 p-2.5 rounded-full bg-blue-600 text-white hover:bg-blue-500 disabled:opacity-50 disabled:hover:bg-blue-600 transition-colors"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>

      {/* Trace Visualizer Side Panel */}
      <div className="w-[450px] flex flex-col bg-slate-900 shadow-[-10px_0_30px_-15px_rgba(0,0,0,0.5)] z-10 relative">
        <header className="px-6 py-4 border-b border-slate-800 flex items-center space-x-2 bg-slate-900/80 backdrop-blur-sm sticky top-0">
          <Terminal className="w-5 h-5 text-emerald-400" />
          <h2 className="text-lg font-medium text-slate-200">Trace Visualizer</h2>
          {isProcessing && <span className="flex h-2 w-2 relative ml-auto">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
          </span>}
        </header>

        <div className="flex-1 overflow-y-auto p-4 space-y-4 font-mono text-sm">
          {traces.length === 0 && !isProcessing && (
            <div className="h-full flex flex-col items-center justify-center text-slate-500 space-y-3 opacity-50">
              <Terminal className="w-12 h-12" />
              <p>No active execution traces.</p>
            </div>
          )}
          
          {traces.map((trace) => {
            if (trace.type === 'tool_start') {
              return (
                <div key={trace.id} className="bg-slate-950/50 border border-slate-800 rounded-lg p-3 hover:border-slate-700 transition-colors">
                  <div className="flex items-center space-x-2 mb-2">
                    {renderTraceIcon(trace.type, trace.tool)}
                    <span className="font-semibold text-slate-300">Executing: {trace.tool}</span>
                  </div>
                  {trace.input && (
                    <div className="mt-2 pl-3 border-l-2 border-slate-700 text-slate-400 text-xs break-words">
                      {JSON.stringify(trace.input, null, 2)}
                    </div>
                  )}
                </div>
              );
            }
            if (trace.type === 'tool_end') {
              const isChartData = trace.tool === 'fetch_historical_prices' && trace.output;
              return (
                <div key={trace.id} className="bg-emerald-950/20 border border-emerald-900/30 rounded-lg p-3">
                  <div className="flex items-center space-x-2 mb-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                    <span className="font-semibold text-emerald-400">Completed: {trace.tool}</span>
                  </div>
                  {isChartData ? (
                    <ChartViewer csvData={trace.output!} />
                  ) : (
                    <div className="max-h-[150px] overflow-y-auto mt-2 pl-3 border-l-2 border-emerald-800/50 text-slate-400 text-xs custom-scrollbar">
                      {trace.output}
                    </div>
                  )}
                </div>
              );
            }
            if (trace.type === 'error') {
              return (
                <div key={trace.id} className="bg-rose-950/30 border border-rose-900/50 rounded-lg p-3">
                  <div className="flex items-center space-x-2 mb-2">
                    {renderTraceIcon(trace.type)}
                    <span className="font-semibold text-rose-400">Error Occurred</span>
                  </div>
                  <div className="text-rose-300/80 text-xs mt-1 whitespace-pre-wrap">
                    {trace.content}
                  </div>
                </div>
              );
            }
            if (trace.type === 'done') {
              return (
                <div key={trace.id} className="flex items-center justify-center space-x-2 py-4 text-emerald-500 opacity-80">
                  <CheckCircle2 className="w-4 h-4" />
                  <span className="text-xs font-semibold uppercase tracking-wider">Execution Complete</span>
                </div>
              );
            }
            return null;
          })}
          <div ref={tracesEndRef} />
        </div>
      </div>

    </div>
  );
}
