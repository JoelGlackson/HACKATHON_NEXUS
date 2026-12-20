import { ExternalLink, Layers } from "lucide-react";
import { useParams } from "react-router-dom";

import { StatusPill } from "@/components/StatusBadge";

const MODULE_INFO: Record<string, { title: string; phase: string; summary: string }> = {
  orders: {
    title: "Order Management",
    phase: "Phase 2",
    summary: "Customer ordering, product catalog, transactional stock reservation, status lifecycle, and order history.",
  },
  shipments: {
    title: "Shipment Tracker & Live Map",
    phase: "Checkpoint 1 · Phase 3",
    summary: "Unique tracking IDs, delivery assignments, interactive React Leaflet map, WebSocket status updates, and exception handling.",
  },
  inventory: {
    title: "Inventory Management & AI Predictor",
    phase: "Checkpoint 2 · Phase 4",
    summary: "Immutable stock-in/out/transfer ledger, low-stock alerts, and Scikit-learn demand forecasting & reorder recommendations.",
  },
  suppliers: {
    title: "Supplier Management & Scorecard",
    phase: "Checkpoint 3 · Phase 5",
    summary: "Supplier profiles, purchase orders, receiving workflows, and historical reliability scorecards.",
  },
  warehouses: {
    title: "Smart Warehouse Management",
    phase: "Checkpoint 4 · Phase 6",
    summary: "Multi-warehouse capacity monitoring, interactive location overview map, and automated stock health tracking.",
  },
  routes: {
    title: "Delivery Route Optimization",
    phase: "Checkpoint 4 · Phase 6",
    summary: "Multi-stop delivery sequence recommendations using OpenStreetMap & OSRM with transparent fallback labeling.",
  },
  ai: {
    title: "AI Control Tower & Delay Predictor",
    phase: "Checkpoint 4 · Phase 6",
    summary: "Integrated shipment delay risk predictions, supplier insights, and operational optimization recommendations.",
  },
  notifications: {
    title: "Notification Centre",
    phase: "Phase 7",
    summary: "Real-time in-app notifications, read/unread filters, WebSocket delivery, and optional SMTP alerts.",
  },
  "api-docs": {
    title: "OpenAPI / Swagger Documentation",
    phase: "Live Now (Phase 1)",
    summary: "Interactive OpenAPI 3 documentation generated live from Django REST Framework via drf-spectacular.",
  },
};

export function RoadmapModulePage() {
  const { module } = useParams<{ module: string }>();
  const info = (module && MODULE_INFO[module]) || {
    title: "Module Coming Soon",
    phase: "Roadmap",
    summary: "This module is scheduled for an upcoming development phase.",
  };

  const isApiDocs = module === "api-docs";
  const apiOrigin = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1").replace(/\/api\/v1\/?$/, "");

  return (
    <div className="mx-auto max-w-2xl py-10">
      <div className="nexus-card p-8 text-center">
        <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-nexus-indigo dark:bg-indigo-500/15">
          <Layers className="h-6 w-6" />
        </div>
        <StatusPill label={info.phase} tone={isApiDocs ? "success" : "info"} />
        <h1 className="mt-3 text-xl font-extrabold text-nexus-navy dark:text-white">{info.title}</h1>
        <p className="mt-2 text-sm text-nexus-muted dark:text-slate-400">{info.summary}</p>
        {isApiDocs ? (
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <a
              href={`${apiOrigin}/api/docs/`}
              target="_blank"
              rel="noreferrer"
              className="nexus-btn-primary text-xs"
            >
              Open Swagger UI <ExternalLink className="h-3.5 w-3.5" />
            </a>
            <a
              href={`${apiOrigin}/api/redoc/`}
              target="_blank"
              rel="noreferrer"
              className="nexus-btn-secondary text-xs"
            >
              Open ReDoc <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        ) : (
          <p className="mt-5 rounded-xl bg-slate-50 px-4 py-3 text-xs text-nexus-muted dark:bg-slate-900">
            NEXUS builds modules incrementally on a shared relational database. No placeholder or mock data is shown here.
          </p>
        )}
      </div>
    </div>
  );
}
