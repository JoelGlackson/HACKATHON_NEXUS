import { motion } from "framer-motion";

const NODES = [
  { id: "supplier", x: 76, y: 74, label: "Suppliers", color: "#06B6D4" },
  { id: "warehouse", x: 212, y: 46, label: "Warehouses", color: "#8B5CF6" },
  { id: "core", x: 324, y: 112, label: "NEXUS AI Core", color: "#4F46E5", main: true },
  { id: "fleet", x: 204, y: 176, label: "Fleet & Routes", color: "#06B6D4" },
  { id: "customer", x: 548, y: 70, label: "Customers", color: "#10B981" },
  { id: "analytics", x: 526, y: 168, label: "Predictors", color: "#8B5CF6" },
  { id: "raw", x: 432, y: 46, label: "Raw Inputs", color: "#F59E0B" },
];

const EDGES: Array<[number, number]> = [
  [0, 1],
  [0, 2],
  [1, 2],
  [2, 3],
  [2, 6],
  [2, 4],
  [2, 5],
  [6, 4],
  [1, 6],
  [3, 5],
];

export function SupplyChainIllustration() {
  return (
    <div className="relative flex min-h-[150px] flex-1 items-center justify-center overflow-hidden rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-2 backdrop-blur-sm">
      <svg
        viewBox="0 0 624 224"
        className="h-full max-h-[260px] w-full"
        preserveAspectRatio="xMidYMid meet"
        role="img"
        aria-label="Connected NEXUS supply chain network"
      >
        <defs>
          <linearGradient id="edgeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#06B6D4" stopOpacity="0.72" />
            <stop offset="50%" stopColor="#4F46E5" stopOpacity="0.8" />
            <stop offset="100%" stopColor="#8B5CF6" stopOpacity="0.72" />
          </linearGradient>
          <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#4F46E5" stopOpacity="0.62" />
            <stop offset="100%" stopColor="#4F46E5" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* Subtle network grid */}
        {Array.from({ length: 10 }).map((_, i) => (
          <line
            key={`v-${i}`}
            x1={i * 70}
            y1={0}
            x2={i * 70}
            y2={224}
            stroke="rgba(255,255,255,0.04)"
            strokeWidth="1"
          />
        ))}
        {Array.from({ length: 5 }).map((_, i) => (
          <line
            key={`h-${i}`}
            x1={0}
            y1={i * 54 + 10}
            x2={624}
            y2={i * 54 + 10}
            stroke="rgba(255,255,255,0.04)"
            strokeWidth="1"
          />
        ))}

        {/* Core aura */}
        <circle cx={324} cy={112} r={66} fill="url(#coreGlow)" />

        {/* Connection lines + animated data pulses */}
        {EDGES.map(([a, b], idx) => {
          const from = NODES[a];
          const to = NODES[b];
          return (
            <g key={`${a}-${b}`}>
              <line
                x1={from.x}
                y1={from.y}
                x2={to.x}
                y2={to.y}
                stroke="url(#edgeGrad)"
                strokeWidth="1.9"
                strokeDasharray="5 5"
              />
              <motion.circle
                r="3.2"
                fill="#67E8F9"
                initial={{ cx: from.x, cy: from.y, opacity: 0 }}
                animate={{
                  cx: [from.x, to.x],
                  cy: [from.y, to.y],
                  opacity: [0, 1, 1, 0],
                }}
                transition={{
                  duration: 2.6 + (idx % 3) * 0.5,
                  repeat: Infinity,
                  delay: idx * 0.3,
                  ease: "easeInOut",
                }}
              />
            </g>
          );
        })}

        {/* Network nodes */}
        {NODES.map((node, idx) => (
          <g key={node.id}>
            <motion.circle
              cx={node.x}
              cy={node.y}
              r={node.main ? 28 : 18}
              fill={node.main ? "#4F46E5" : "#0F172A"}
              fillOpacity={node.main ? 0.94 : 0.9}
              stroke={node.color}
              strokeWidth={node.main ? 2.8 : 2}
              animate={{ scale: node.main ? [1, 1.07, 1] : [1, 1.03, 1] }}
              transition={{ duration: 3 + idx * 0.22, repeat: Infinity, ease: "easeInOut" }}
              style={{ transformOrigin: `${node.x}px ${node.y}px` }}
            />
            <circle cx={node.x} cy={node.y} r={node.main ? 7.5 : 5} fill={node.main ? "#FFFFFF" : node.color} />
            <text
              x={node.x}
              y={node.y + (node.main ? 45 : 34)}
              textAnchor="middle"
              fill="#F1F5F9"
              fontSize="12.5"
              fontWeight="600"
              letterSpacing="0.015em"
            >
              {node.label}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
