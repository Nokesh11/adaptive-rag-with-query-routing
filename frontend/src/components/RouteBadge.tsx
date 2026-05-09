const ROUTE_CONFIG: Record<string, { label: string; icon: string; className: string }> = {
  vectorstore: { label: "Vector Store", icon: "🔵", className: "route-badge-vectorstore" },
  web_search:  { label: "Web Search",   icon: "🌐", className: "route-badge-web_search" },
  direct_llm:  { label: "Direct LLM",  icon: "🤖", className: "route-badge-direct_llm" },
  hybrid:      { label: "Hybrid",       icon: "🔀", className: "route-badge-hybrid" },
};

interface RouteBadgeProps {
  route: string;
  confidence?: number;
  size?: "sm" | "md";
}

export function RouteBadge({ route, confidence, size = "md" }: RouteBadgeProps) {
  const config = ROUTE_CONFIG[route] || { label: route, icon: "❓", className: "" };
  const sizeClass = size === "sm" ? "text-xs px-2 py-0.5" : "text-sm px-3 py-1";

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full font-medium ${sizeClass} ${config.className}`}>
      <span>{config.icon}</span>
      <span>{config.label}</span>
      {confidence !== undefined && (
        <span className="opacity-70">({Math.round(confidence * 100)}%)</span>
      )}
    </span>
  );
}
