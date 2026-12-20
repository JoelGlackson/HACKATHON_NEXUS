import { ArrowLeftRight, AlertTriangle, CheckCircle2, Loader2, Sparkles, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { StatusPill } from "@/components/StatusBadge";
import { extractApiError } from "@/services/api";
import {
  nexusService,
  type ForecastItem,
  type InventoryRecord,
  type InventoryTx,
  type Warehouse,
} from "@/services/nexusService";

export function InventoryPage() {
  const [tab, setTab] = useState<"stock" | "alerts" | "ledger" | "forecast">("stock");
  const [inventory, setInventory] = useState<InventoryRecord[]>([]);
  const [alerts, setAlerts] = useState<InventoryRecord[]>([]);
  const [ledger, setLedger] = useState<InventoryTx[]>([]);
  const [forecast, setForecast] = useState<ForecastItem[]>([]);
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  const [actionModal, setActionModal] = useState<"in" | "out" | "transfer" | null>(null);
  const [formProduct, setFormProduct] = useState("");
  const [formWarehouse, setFormWarehouse] = useState("");
  const [formToWarehouse, setFormToWarehouse] = useState("");
  const [formQty, setFormQty] = useState(50);
  const [formReason, setFormReason] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [inv, al, tx, fc, wh] = await Promise.all([
        nexusService.listInventory(),
        nexusService.listInventoryAlerts(),
        nexusService.listInventoryTransactions(),
        nexusService.getInventoryForecast(14),
        nexusService.listWarehouses(),
      ]);
      setInventory(inv.results);
      setAlerts(al);
      setLedger(tx.results);
      setForecast(fc);
      setWarehouses(wh.results);
      if (!formProduct && inv.results[0]) setFormProduct(inv.results[0].product);
      if (!formWarehouse && wh.results[0]) setFormWarehouse(wh.results[0].id);
      if (!formToWarehouse && wh.results[1]) setFormToWarehouse(wh.results[1].id);
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSubmitMovement = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (actionModal === "in") {
        await nexusService.stockIn({ product: formProduct, warehouse: formWarehouse, quantity: Number(formQty), reason: formReason });
      } else if (actionModal === "out") {
        await nexusService.stockOut({ product: formProduct, warehouse: formWarehouse, quantity: Number(formQty), reason: formReason });
      } else if (actionModal === "transfer") {
        await nexusService.transferStock({
          product: formProduct,
          from_warehouse: formWarehouse,
          to_warehouse: formToWarehouse,
          quantity: Number(formQty),
          reason: formReason,
        });
      }
      setActionModal(null);
      setFormReason("");
      setNotice({ tone: "success", text: "Inventory ledger updated atomically." });
      loadData();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const stockTone = (st: string) => {
    if (st === "healthy") return "success";
    if (st === "low_stock") return "warning";
    if (st === "critical" || st === "out_of_stock") return "danger";
    return "info";
  };

  const uniqueProducts = Array.from(new Map(inventory.map((i) => [i.product, { id: i.product, label: `${i.product_sku} — ${i.product_name}` }])).values());

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">
            Raw Materials & Manufacturing Inputs
          </h1>
          <p className="mt-0.5 text-xs text-nexus-muted">
            Checkpoint 2 · Pulp, fibers, chemicals, mineral fillers, packaging inputs, immutable ledger & Scikit-learn forecasts.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button type="button" onClick={() => setActionModal("in")} className="nexus-btn-primary py-2 text-xs">Stock In</button>
          <button type="button" onClick={() => setActionModal("out")} className="nexus-btn-secondary py-2 text-xs">Stock Out</button>
          <button type="button" onClick={() => setActionModal("transfer")} className="nexus-btn-secondary py-2 text-xs">
            <ArrowLeftRight className="h-3.5 w-3.5" />
            Transfer
          </button>
        </div>
      </div>

      {notice && (
        <div className={`flex items-center justify-between rounded-xl border px-4 py-2.5 text-xs font-medium ${
          notice.tone === "success" ? "border-emerald-200 bg-emerald-50 text-emerald-700" : "border-red-200 bg-red-50 text-red-700"
        }`}>
          <span className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4" />{notice.text}</span>
          <button type="button" onClick={() => setNotice(null)}><X className="h-3.5 w-3.5" /></button>
        </div>
      )}

      <div className="flex flex-wrap gap-1 rounded-xl border border-slate-200 bg-slate-100/80 p-1 text-xs font-semibold w-fit dark:border-slate-700 dark:bg-slate-900">
        {([
          ["stock", `Multi-Warehouse (${inventory.length})`],
          ["alerts", `Alerts (${alerts.length})`],
          ["ledger", "Immutable Ledger"],
          ["forecast", "AI Demand Forecast"],
        ] as const).map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            className={`rounded-lg px-3 py-1.5 transition ${tab === key ? "bg-white text-nexus-navy shadow-sm dark:bg-slate-800 dark:text-white" : "text-nexus-muted"}`}
          >
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="py-12 text-center text-xs text-nexus-muted"><Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />Loading inventory...</div>
      ) : tab === "stock" || tab === "alerts" ? (
        <div className="nexus-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50/80 text-[11px] font-semibold uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-900/60">
                <tr>
                  <th className="px-4 py-3">SKU / Product</th>
                  <th className="px-4 py-3">Warehouse</th>
                  <th className="px-4 py-3 text-right">Current</th>
                  <th className="px-4 py-3 text-right">Reserved</th>
                  <th className="px-4 py-3 text-right">Available</th>
                  <th className="px-4 py-3 text-right">Value (INR)</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {(tab === "alerts" ? alerts : inventory).map((row) => (
                  <tr key={row.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3">
                      <div className="font-mono text-[11px] font-bold text-nexus-indigo">{row.product_sku}</div>
                      <div className="text-[11px] text-nexus-muted">{row.product_name}</div>
                    </td>
                    <td className="px-4 py-3">{row.warehouse_code} · {row.warehouse_city}</td>
                    <td className="px-4 py-3 text-right font-semibold">{row.current_stock}</td>
                    <td className="px-4 py-3 text-right text-nexus-muted">{row.reserved_stock}</td>
                    <td className="px-4 py-3 text-right font-bold text-nexus-navy dark:text-white">{row.available_stock}</td>
                    <td className="px-4 py-3 text-right font-medium">{row.stock_value_display}</td>
                    <td className="px-4 py-3"><StatusPill label={row.stock_status.replace("_", " ")} tone={stockTone(row.stock_status)} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : tab === "ledger" ? (
        <div className="nexus-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50/80 text-[11px] font-semibold uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-900/60">
                <tr>
                  <th className="px-4 py-3">Timestamp (IST)</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">SKU @ Warehouse</th>
                  <th className="px-4 py-3 text-right">Qty</th>
                  <th className="px-4 py-3 text-right">Prev → New</th>
                  <th className="px-4 py-3">Ref</th>
                  <th className="px-4 py-3">Actor</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {ledger.map((tx) => (
                  <tr key={tx.id}>
                    <td className="whitespace-nowrap px-4 py-2.5 font-mono text-[10px] text-nexus-muted">{tx.timestamp_display}</td>
                    <td className="px-4 py-2.5"><StatusPill label={tx.transaction_type.replace("_", " ")} tone={tx.quantity >= 0 ? "success" : "warning"} /></td>
                    <td className="px-4 py-2.5 font-medium">{tx.product_sku} @ {tx.warehouse_code}</td>
                    <td className="px-4 py-2.5 text-right font-bold">{tx.quantity > 0 ? `+${tx.quantity}` : tx.quantity}</td>
                    <td className="px-4 py-2.5 text-right text-nexus-muted">{tx.previous_stock} → {tx.updated_stock}</td>
                    <td className="px-4 py-2.5 font-mono text-[10px]">{tx.reference_number}</td>
                    <td className="px-4 py-2.5 text-nexus-muted">{tx.performed_by_name}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {forecast.map((item) => (
            <div key={item.product_id} className="nexus-card space-y-2.5 p-5">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="inline-flex items-center gap-1 font-mono text-[11px] font-bold text-nexus-indigo">
                    <Sparkles className="h-3.5 w-3.5" />
                    {item.product_sku}
                  </span>
                  <h3 className="text-sm font-bold text-nexus-navy dark:text-white">{item.product_name}</h3>
                </div>
                <StatusPill
                  label={`${item.shortage_risk} risk`}
                  tone={item.shortage_risk === "critical" || item.shortage_risk === "high" ? "danger" : item.shortage_risk === "medium" ? "warning" : "success"}
                />
              </div>
              <div className="grid grid-cols-3 gap-2 rounded-xl bg-slate-50 p-3 text-center text-xs dark:bg-slate-900">
                <div><div className="text-[10px] text-nexus-muted">Available</div><div className="font-bold">{item.available_stock}</div></div>
                <div><div className="text-[10px] text-nexus-muted">{item.horizon_days}d Demand</div><div className="font-bold">{item.expected_demand ?? "—"}</div></div>
                <div><div className="text-[10px] text-nexus-muted">Reorder Qty</div><div className="font-bold text-nexus-indigo">{item.suggested_reorder_qty}</div></div>
              </div>
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
                <span className="font-mono text-[10px] text-nexus-muted">Model: {item.model_version} · {item.data_points} day(s)</span>
                <StatusPill label={item.data_sufficiency.replace("_", " ")} tone={item.data_sufficiency === "sufficient" ? "success" : "warning"} />
              </div>
              <p className="flex items-start gap-1.5 text-[11px] text-nexus-muted">
                <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />
                {item.explanation}
              </p>
            </div>
          ))}
        </div>
      )}

      {/* STOCK MOVEMENT MODAL */}
      {actionModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
          <form onSubmit={handleSubmitMovement} className="nexus-card w-full max-w-md space-y-3 p-6">
            <h3 className="text-base font-bold capitalize text-nexus-navy dark:text-white">
              {actionModal === "in" ? "Record Stock In" : actionModal === "out" ? "Record Stock Out" : "Transfer Stock"}
            </h3>
            <select required className="nexus-input" value={formProduct} onChange={(e) => setFormProduct(e.target.value)}>
              {uniqueProducts.map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
            </select>
            <select required className="nexus-input" value={formWarehouse} onChange={(e) => setFormWarehouse(e.target.value)}>
              {warehouses.map((w) => <option key={w.id} value={w.id}>{actionModal === "transfer" ? "From: " : ""}{w.code} — {w.city}</option>)}
            </select>
            {actionModal === "transfer" && (
              <select required className="nexus-input" value={formToWarehouse} onChange={(e) => setFormToWarehouse(e.target.value)}>
                {warehouses.map((w) => <option key={w.id} value={w.id}>To: {w.code} — {w.city}</option>)}
              </select>
            )}
            <input required type="number" min={1} className="nexus-input" value={formQty} onChange={(e) => setFormQty(Number(e.target.value))} />
            <input placeholder="Reason / note" className="nexus-input" value={formReason} onChange={(e) => setFormReason(e.target.value)} />
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setActionModal(null)} className="nexus-btn-secondary text-xs">Cancel</button>
              <button type="submit" className="nexus-btn-primary text-xs">Confirm</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
