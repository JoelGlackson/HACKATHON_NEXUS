import { Download, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { nexusService } from "@/services/nexusService";
import { formatINR } from "@/utils/india";

const PIE_COLORS = ["#4F46E5", "#06B6D4", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6"];
const REPORT_TYPES = [
  { key: "orders", label: "Orders (INR)" },
  { key: "shipments", label: "Shipments" },
  { key: "inventory", label: "Inventory" },
  { key: "suppliers", label: "Suppliers" },
  { key: "purchase-orders", label: "Procurement (PO)" },
];

export function AnalyticsReportsPage() {
  const [overview, setOverview] = useState<any>(null);
  const [orders, setOrders] = useState<any>(null);
  const [shipments, setShipments] = useState<any>(null);
  const [inventory, setInventory] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      nexusService.getAnalyticsOverview(),
      nexusService.getOrderAnalytics(),
      nexusService.getShipmentAnalytics(),
      nexusService.getInventoryAnalytics(),
    ])
      .then(([ov, ord, sh, inv]) => {
        setOverview(ov);
        setOrders(ord);
        setShipments(sh);
        setInventory(inv);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleExport = async (key: string, fmt: "csv" | "pdf") => {
    setDownloading(`${key}-${fmt}`);
    try {
      await nexusService.downloadReport(key, fmt);
    } finally {
      setDownloading(null);
    }
  };

  if (loading) {
    return (
      <div className="py-16 text-center text-xs text-nexus-muted">
        <Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />
        Computing live analytics from database...
      </div>
    );
  }

  const invPie = Object.entries(inventory?.status_breakdown || {}).map(([name, value]) => ({
    name: name.replace("_", " "),
    value,
  }));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">
          Analytics & Indian Reports (INR / IST)
        </h1>
        <p className="mt-0.5 text-xs text-nexus-muted">
          100% live database aggregations · Export authenticated CSV and ReportLab PDF reports.
        </p>
      </div>

      {overview && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="nexus-card p-4"><div className="text-xs text-nexus-muted">Order Revenue (INR)</div><div className="mt-1 text-xl font-extrabold text-nexus-navy dark:text-white">{overview.orders.revenue_display}</div><div className="text-[11px] text-nexus-muted">Avg {overview.orders.avg_order_value_display}</div></div>
          <div className="nexus-card p-4"><div className="text-xs text-nexus-muted">Inventory Valuation</div><div className="mt-1 text-xl font-extrabold text-nexus-navy dark:text-white">{overview.inventory.valuation_display}</div><div className="text-[11px] text-nexus-muted">{overview.inventory.total_units} total units</div></div>
          <div className="nexus-card p-4"><div className="text-xs text-nexus-muted">Procurement Spend</div><div className="mt-1 text-xl font-extrabold text-nexus-navy dark:text-white">{overview.suppliers.procurement_spend_display}</div><div className="text-[11px] text-nexus-muted">Avg Supplier Score: {overview.suppliers.avg_reliability_score ?? "—"}</div></div>
          <div className="nexus-card p-4"><div className="text-xs text-nexus-muted">Shipment Delivery Rate</div><div className="mt-1 text-xl font-extrabold text-nexus-navy dark:text-white">{overview.shipments.success_rate_pct !== null ? `${overview.shipments.success_rate_pct}%` : "—"}</div><div className="text-[11px] text-nexus-muted">{overview.shipments.delayed} delayed · {overview.shipments.active} active</div></div>
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        <div className="nexus-card p-5 lg:col-span-7">
          <h2 className="mb-3 text-sm font-bold text-nexus-navy dark:text-white">Daily Order Revenue Trend (INR)</h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={orders?.daily_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis tick={{ fontSize: 10 }} />
                <Tooltip formatter={(val: any) => formatINR(val)} />
                <Area type="monotone" dataKey="revenue_inr" stroke="#4F46E5" fill="#4F46E5" fillOpacity={0.18} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="nexus-card p-5 lg:col-span-5">
          <h2 className="mb-3 text-sm font-bold text-nexus-navy dark:text-white">Inventory Health Distribution</h2>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={invPie} dataKey="value" nameKey="name" innerRadius={50} outerRadius={85} label>
                  {invPie.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="nexus-card p-5 lg:col-span-12">
          <h2 className="mb-3 text-sm font-bold text-nexus-navy dark:text-white">Shipments by Status</h2>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={shipments?.by_status || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#06B6D4" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="nexus-card p-5">
        <h2 className="mb-3 text-sm font-bold text-nexus-navy dark:text-white">Downloadable Reports (CSV & PDF)</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {REPORT_TYPES.map((rep) => (
            <div key={rep.key} className="flex items-center justify-between rounded-xl border border-slate-200 p-3 dark:border-slate-800">
              <span className="text-xs font-semibold text-nexus-navy dark:text-white">{rep.label}</span>
              <div className="flex gap-1.5">
                <button
                  type="button"
                  disabled={downloading === `${rep.key}-csv`}
                  onClick={() => handleExport(rep.key, "csv")}
                  className="nexus-btn-secondary px-2.5 py-1 text-[11px]"
                >
                  <Download className="h-3 w-3" /> CSV
                </button>
                <button
                  type="button"
                  disabled={downloading === `${rep.key}-pdf`}
                  onClick={() => handleExport(rep.key, "pdf")}
                  className="nexus-btn-primary px-2.5 py-1 text-[11px]"
                >
                  <Download className="h-3 w-3" /> PDF
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
