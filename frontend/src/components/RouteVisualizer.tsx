import { type RouteLogEntry } from "../api/client";
import { RouteBadge } from "./RouteBadge";

interface RouteVisualizerProps {
  routeLog: RouteLogEntry[];
  route: string;
  confidence: number;
  retries: number;
}

const STEP_LABELS: Record<string, string> = {
  classify: "Query Classification",
  validate: "Answer Validation",
};

export function RouteVisualizer({ routeLog, route, confidence, retries }: RouteVisualizerProps) {
  return (
    <div className="bg-slate-900 border border-slate-700 rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-slate-300 uppercase tracking-wider">
          Routing Decision
        </h3>
        {retries > 0 && (
          <span className="text-xs text-amber-400 bg-amber-400/10 px-2 py-0.5 rounded-full">
            Self-corrected ({retries}x)
          </span>
        )}
      </div>

      {/* Flow diagram */}
      <div className="flex items-center gap-2 flex-wrap">
        <div className="bg-slate-800 rounded-lg px-3 py-2 text-xs text-slate-400">
          User Query
        </div>
        <Arrow />
        <div className="bg-slate-800 rounded-lg px-3 py-2 text-xs text-slate-400">
          Classifier
        </div>
        <Arrow />
        <RouteBadge route={route} confidence={confidence} />
        <Arrow />
        <div className="bg-slate-800 rounded-lg px-3 py-2 text-xs text-slate-400">
          Generate
        </div>
        <Arrow />
        <div className="bg-slate-800 rounded-lg px-3 py-2 text-xs text-slate-400">
          Validate
        </div>
        <Arrow />
        <div className="bg-green-500/20 text-green-300 border border-green-500/40 rounded-lg px-3 py-2 text-xs font-medium">
          Answer
        </div>
      </div>

      {/* Log entries */}
      <div className="space-y-2 mt-2">
        {routeLog.map((entry, i) => (
          <div key={i} className="bg-slate-800/50 rounded-lg p-3 text-xs space-y-1">
            <div className="flex items-center gap-2">
              <span className="text-slate-500 uppercase tracking-wide font-medium">
                {STEP_LABELS[entry.step] || entry.step}
              </span>
              {entry.route && <RouteBadge route={entry.route} size="sm" />}
              {entry.is_faithful !== undefined && (
                <span className={entry.is_faithful ? "text-green-400" : "text-red-400"}>
                  {entry.is_faithful ? "✓ Faithful" : "✗ Needs correction"}
                </span>
              )}
            </div>
            {entry.reasoning && (
              <p className="text-slate-400">{entry.reasoning}</p>
            )}
            {entry.reason && (
              <p className="text-slate-400">{entry.reason}</p>
            )}
            {entry.refined_query && (
              <p className="text-amber-400">Refined query: {entry.refined_query}</p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function Arrow() {
  return <span className="text-slate-600 text-sm">→</span>;
}
