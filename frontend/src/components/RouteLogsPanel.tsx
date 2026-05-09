import { useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { getRouteLogs } from "../api/client";
import { RouteBadge } from "./RouteBadge";

interface RouteLog {
  query: string;
  route: string;
  confidence: number;
  retries: number;
  conversation_id: string;
}

export function RouteLogsPanel() {
  const [logs, setLogs] = useState<RouteLog[]>([]);
  const [loading, setLoading] = useState(false);

  const refresh = async () => {
    setLoading(true);
    try {
      const data = await getRouteLogs();
      setLogs(data.reverse());
    } catch {
      // backend offline
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { refresh(); }, []);

  // Route distribution for stats
  const routeCounts = logs.reduce<Record<string, number>>((acc, log) => {
    acc[log.route] = (acc[log.route] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="p-4 space-y-4 h-full overflow-y-auto scrollbar-thin">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-slate-400 uppercase tracking-wider">Route Analytics</h2>
        <button onClick={refresh} className="text-slate-500 hover:text-slate-300 transition-colors p-1">
          <RefreshCw className={`w-4 h-4 ${loading ? "animate-spin" : ""}`} />
        </button>
      </div>

      {/* Stats */}
      {logs.length > 0 && (
        <div className="grid grid-cols-2 gap-2">
          {Object.entries(routeCounts).map(([route, count]) => (
            <div key={route} className="bg-slate-800 rounded-xl p-3 space-y-1">
              <RouteBadge route={route} size="sm" />
              <p className="text-2xl font-bold text-slate-200">{count}</p>
              <p className="text-xs text-slate-500">{Math.round((count / logs.length) * 100)}% of queries</p>
            </div>
          ))}
        </div>
      )}

      {/* Log list */}
      <div className="space-y-2">
        <h3 className="text-xs font-medium text-slate-500 uppercase tracking-wider">Recent Queries</h3>
        {logs.length === 0 ? (
          <p className="text-sm text-slate-600 py-4 text-center">No queries yet. Ask something in the chat!</p>
        ) : (
          logs.map((log, i) => (
            <div key={i} className="bg-slate-800 rounded-xl px-4 py-3 space-y-2">
              <p className="text-sm text-slate-300 truncate">{log.query}</p>
              <div className="flex items-center gap-2">
                <RouteBadge route={log.route} confidence={log.confidence} size="sm" />
                {log.retries > 0 && (
                  <span className="text-xs text-amber-400">↺ {log.retries} retry</span>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
