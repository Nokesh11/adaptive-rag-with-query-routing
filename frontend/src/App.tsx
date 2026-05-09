import { useState, useEffect } from "react";
import { MessageSquare, FolderOpen, BarChart2, Zap, AlertCircle } from "lucide-react";
import { api } from "./api/client";
import { ChatPanel } from "./components/ChatPanel";
import { DocumentPanel } from "./components/DocumentPanel";
import { RouteLogsPanel } from "./components/RouteLogsPanel";
import "./index.css";

type Tab = "chat" | "documents" | "analytics";

const TABS: { id: Tab; label: string; icon: typeof MessageSquare }[] = [
  { id: "chat", label: "Chat", icon: MessageSquare },
  { id: "documents", label: "Documents", icon: FolderOpen },
  { id: "analytics", label: "Route Analytics", icon: BarChart2 },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>("chat");
  const [demoMode, setDemoMode] = useState(false);

  useEffect(() => {
    api.get("/health").then(({ data }) => {
      if (data.demo_mode) setDemoMode(true);
    }).catch(() => {});
  }, []);

  return (
    <div className="flex flex-col h-screen bg-[#0f1117]">
      {/* Header */}
      <header className="border-b border-slate-800 px-6 py-4 flex items-center justify-between shrink-0">
        <div className="flex items-center gap-3">
          <div className="bg-blue-500/10 border border-blue-500/30 rounded-xl p-2">
            <Zap className="w-5 h-5 text-blue-400" />
          </div>
          <div>
            <h1 className="text-base font-semibold text-slate-100">Adaptive RAG</h1>
            <p className="text-xs text-slate-500">Intelligent query routing · LangGraph · ChromaDB · Tavily</p>
          </div>
        </div>

        <div className="flex items-center gap-1 bg-slate-800/50 rounded-xl p-1 border border-slate-700/50">
          {TABS.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  activeTab === tab.id
                    ? "bg-blue-600 text-white shadow-lg"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-700/50"
                }`}
              >
                <Icon className="w-4 h-4" />
                {tab.label}
              </button>
            );
          })}
        </div>
      </header>

      {/* Demo mode banner */}
      {demoMode && (
        <div className="bg-amber-500/10 border-b border-amber-500/20 px-6 py-2 flex items-center gap-2 text-xs text-amber-400">
          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
          Demo mode — uploaded documents reset on server restart. Web search and direct LLM always work.
        </div>
      )}

      {/* Route legend */}
      <div className="border-b border-slate-800 px-6 py-2 flex items-center gap-4 text-xs text-slate-500">
        <span>Route strategies:</span>
        {[
          { icon: "🔵", label: "Vector Store", color: "text-blue-400" },
          { icon: "🌐", label: "Web Search", color: "text-emerald-400" },
          { icon: "🤖", label: "Direct LLM", color: "text-purple-400" },
          { icon: "🔀", label: "Hybrid", color: "text-amber-400" },
        ].map((r) => (
          <span key={r.label} className={`flex items-center gap-1 ${r.color}`}>
            {r.icon} {r.label}
          </span>
        ))}
      </div>

      {/* Main content */}
      <main className="flex-1 overflow-hidden">
        <div className={`h-full ${activeTab === "chat" ? "block" : "hidden"}`}>
          <ChatPanel />
        </div>
        <div className={`h-full ${activeTab === "documents" ? "block" : "hidden"}`}>
          <DocumentPanel />
        </div>
        <div className={`h-full ${activeTab === "analytics" ? "block" : "hidden"}`}>
          <RouteLogsPanel />
        </div>
      </main>
    </div>
  );
}
