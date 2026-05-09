import { useState, useRef, useEffect } from "react";
import { Send, Loader2 } from "lucide-react";
import { chatQuery, type ChatResponse, type Source } from "../api/client";
import { RouteBadge } from "./RouteBadge";
import { RouteVisualizer } from "./RouteVisualizer";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  response?: ChatResponse;
}

export function ChatPanel() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [expandedVisualizer, setExpandedVisualizer] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async () => {
    const query = input.trim();
    if (!query || loading) return;

    const userMsg: Message = { id: crypto.randomUUID(), role: "user", content: query };
    setMessages((m) => [...m, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const response = await chatQuery(query, conversationId);
      setConversationId(response.conversation_id);

      const assistantMsg: Message = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response.answer,
        response,
      };
      setMessages((m) => [...m, assistantMsg]);
    } catch (err: unknown) {
      const detail =
        err && typeof err === "object" && "response" in err
          ? (err as { response?: { data?: { detail?: string } } }).response?.data?.detail
          : null;
      const message = detail
        ? `Error: ${detail}`
        : "Error: Could not reach the backend. Make sure the server is running.";
      setMessages((m) => [
        ...m,
        { id: crypto.randomUUID(), role: "assistant", content: message },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4 scrollbar-thin">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center text-slate-500 gap-3 pt-20">
            <div className="text-4xl">🧠</div>
            <h2 className="text-lg font-semibold text-slate-400">Adaptive RAG</h2>
            <p className="text-sm max-w-sm">
              Ask anything. The system will intelligently route your query to the best strategy:
              vector store, web search, direct LLM, or hybrid.
            </p>
            <div className="flex gap-2 flex-wrap justify-center mt-2">
              {["What is transformer architecture?", "Latest AI news today?", "Summarize the uploaded PDF", "Compare the doc vs current research"].map(q => (
                <button key={q} onClick={() => setInput(q)}
                  className="text-xs bg-slate-800 hover:bg-slate-700 px-3 py-1.5 rounded-full border border-slate-700 transition-colors text-slate-300">
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div key={msg.id} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
            <div className={`max-w-[80%] space-y-2 ${msg.role === "user" ? "items-end" : "items-start"} flex flex-col`}>
              <div className={`rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap ${
                msg.role === "user"
                  ? "bg-blue-600 text-white rounded-br-sm"
                  : "bg-slate-800 text-slate-200 rounded-bl-sm"
              }`}>
                {msg.content}
              </div>

              {msg.response && (
                <div className="w-full space-y-2">
                  {/* Route badge + sources */}
                  <div className="flex items-center gap-2 flex-wrap">
                    <RouteBadge route={msg.response.route} confidence={msg.response.confidence} size="sm" />
                    {msg.response.retries > 0 && (
                      <span className="text-xs text-amber-400">Self-corrected</span>
                    )}
                  </div>

                  {/* Sources */}
                  {msg.response.sources.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {msg.response.sources.map((s, i) => (
                        <SourceChip key={i} source={s} />
                      ))}
                    </div>
                  )}

                  {/* Route visualizer toggle */}
                  <button
                    onClick={() => setExpandedVisualizer(expandedVisualizer === msg.id ? null : msg.id)}
                    className="text-xs text-slate-500 hover:text-slate-300 transition-colors"
                  >
                    {expandedVisualizer === msg.id ? "Hide" : "Show"} routing trace →
                  </button>

                  {expandedVisualizer === msg.id && (
                    <RouteVisualizer
                      routeLog={msg.response.route_log}
                      route={msg.response.route}
                      confidence={msg.response.confidence}
                      retries={msg.response.retries}
                    />
                  )}
                </div>
              )}
            </div>
          </div>
        ))}

        {loading && (
          <div className="flex justify-start">
            <div className="bg-slate-800 rounded-2xl rounded-bl-sm px-4 py-3 flex items-center gap-2 text-slate-400 text-sm">
              <Loader2 className="w-4 h-4 animate-spin" />
              Processing query...
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      {/* Input */}
      <div className="p-4 border-t border-slate-700/50">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && send()}
            placeholder="Ask anything..."
            className="flex-1 bg-slate-800 border border-slate-700 rounded-xl px-4 py-3 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/20 transition-all"
          />
          <button
            onClick={send}
            disabled={loading || !input.trim()}
            className="bg-blue-600 hover:bg-blue-500 disabled:opacity-40 disabled:cursor-not-allowed px-4 py-3 rounded-xl transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
    </div>
  );
}

function SourceChip({ source }: { source: Source }) {
  const isWeb = source.source_type === "web_search";
  const label = source.title || source.source;
  const display = label.length > 40 ? label.slice(0, 40) + "…" : label;

  return (
    <span className={`text-xs px-2 py-0.5 rounded-full border ${
      isWeb
        ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/30"
        : "bg-blue-500/10 text-blue-400 border-blue-500/30"
    }`}>
      {isWeb ? "🌐" : "📄"} {display}
    </span>
  );
}
