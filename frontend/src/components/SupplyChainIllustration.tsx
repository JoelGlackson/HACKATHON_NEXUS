import { motion } from "framer-motion";

const NODES = [
  { id: "supplier", x: 56, y: 66, label: "Suppliers", color: "#06B6D4" },
  { id: "warehouse", x: 164, y: 42, label: "Warehouses", color: "#8B5CF6" },
  { id: "core", x: 224, y: 112, label: "NEXUS AI", color: "#4F46E5", main: true },
  { id: "fleet", x: 148, y: 174, label: "Fleet & Routes", color: "#06B6D4" },
  { id: "customer", x: 358, y: 74, label: "Customers", color: "#10B981" },
  { id: "analytics", x: 348, y: 164, label: "Predictors", color: "#8B5CF6" },
];

const EDGES: Array<[number, number]> = [
  [0, 1],
  [0, 2],
  [1, 2],
  [2, 3],
  [2, 4],
  [2, 5],
  [1, 4],
  [3, 5],
];

export function SupplyChainIllustration() {
  return (
    <div className="relative overflow-hidden rounded-2xl border border-white/10 bg-white/[0.04] px-3 py-1.5 backdrop-blur-sm">
      <svg viewBox="0 0 420 218" className="h-28 w-full xl:h-36" role="img" aria-label="Connected NEXUS supply chain network">
        <defs>
          <linearGradient id="edgeGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#06B6D4" stopOpacity="0.65" />
            <stop offset="50%" stopColor="#4F46E5" stopOpacity="0.7" />
            <stop offset="100%" stopColor="#8B5CF6" stopOpacity="0.65" />
          </linearGradient>
          <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#4F46E5" stopOpacity="0.55" />
            <stop offset="100%" stopColor="#4F46E5" stopOpacity="0" />
          </radialGradient>
        </defs>

        {/* Subtle grid */}
        {Array.from({ length: 7 }).map((_, i) => (
          <line
            key={`v-${i}`}
            x1={i * 70}
            y1={0}
            x2={i * 70}
            y2={218}
            stroke="rgba(255,255,255,0.04)"
            strokeWidth="1"
          />
        ))}
        {Array.from({ length: 4 }).map((_, i) => (
          <line
            key={`h-${i}`}
            x1={0}
            y1={i * 68 + 14}
            x2={420}
            y2={i * 68 + 14}
            stroke="rgba(255,255,255,0.04)"
            strokeWidth="1"
          />
        ))}

        {/* Core aura */}
        <circle cx={224} cy={112} r={52} fill="url(#coreGlow)" />

        {/* Connection lines + animated pulses */}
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
                strokeWidth="1.6"
                strokeDasharray="4 4"
              />
              <motion.circle
                r="2.6"
                fill="#67E8F9"
                initial={{ cx: from.x, cy: from.y, opacity: 0 }}
                animate={{
                  cx: [from.x, to.x],
                  cy: [from.y, to.y],
                  opacity: [0, 1, 1, 0],
                }}
                transition={{
                  duration: 2.6 + (idx % 3) * 0.55,
                  repeat: Infinity,
                  delay: idx * 0.35,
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
              r={node.main ? 24 : 15}
              fill={node.main ? "#4F46E5" : "#0F172A"}
              fillOpacity={node.main ? 0.92 : 0.88}
              stroke={node.color}
              strokeWidth={node.main ? 2.4 : 1.7}
              animate={{ scale: node.main ? [1, 1.06, 1] : [1, 1.03, 1] }}
              transition={{ duration: 3 + idx * 0.25, repeat: Infinity, ease: "easeInOut" }}
              style={{ transformOrigin: `${node.x}px ${node.y}px` }}
            />
            <circle cx={node.x} cy={node.y} r={node.main ? 6 : 4} fill={node.main ? "#FFFFFF" : node.color} />
            <text
              x={node.x}
              y={node.y + (node.main ? 39 : 29)}
              textAnchor="middle"
              fill="#E2E8F0"
              fontSize="10"
              fontWeight="600"
              letterSpacing="0.02em"
            >
              {node.label}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}
