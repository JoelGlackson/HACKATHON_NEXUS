import { CheckCircle2, Loader2, Plus, ShoppingBag, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { IndianPhoneInput } from "@/components/IndianPhoneInput";
import { StatusPill } from "@/components/StatusBadge";
import { extractApiError } from "@/services/api";
import {
  nexusService,
  type Product,
  type PurchaseOrder,
  type Supplier,
  type SupplierScorecard,
  type Warehouse,
} from "@/services/nexusService";
import { INDIAN_CITY_LIST, INDIAN_STATES } from "@/utils/india";

export function SuppliersProcurementPage({ defaultTab = "scorecards" }: { defaultTab?: "scorecards" | "suppliers" | "pos" }) {
  const [tab, setTab] = useState<"scorecards" | "suppliers" | "pos">(defaultTab);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [scorecards, setScorecards] = useState<SupplierScorecard[]>([]);
  const [pos, setPos] = useState<PurchaseOrder[]>([]);
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  const [showNewSup, setShowNewSup] = useState(false);
  const [supForm, setSupForm] = useState({
    supplier_code: "",
    name: "",
    contact_person: "",
    phone: "",
    email: "",
    city: "Bengaluru",
    state: "Karnataka",
    pin_code: "560058",
    category: "Paper Mill",
  });

  const [showNewPO, setShowNewPO] = useState(false);
  const [poForm, setPoForm] = useState({
    supplier: "",
    destination_warehouse: "",
    product: "",
    ordered_quantity: 100,
    expected_delivery_date: new Date(Date.now() + 4 * 86400000).toISOString().slice(0, 10),
  });

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [sRes, scRes, poRes, whRes, prRes] = await Promise.all([
        nexusService.listSuppliers(),
        nexusService.compareSuppliers(),
        nexusService.listPOs(),
        nexusService.listWarehouses(),
        nexusService.listProducts({ product_type: "raw_material" }),
      ]);
      setSuppliers(sRes.results);
      setScorecards(scRes);
      setPos(poRes.results);
      setWarehouses(whRes.results);
      setProducts(prRes.results);
      setPoForm((prev) => ({
        ...prev,
        supplier: prev.supplier || sRes.results[0]?.id || "",
        destination_warehouse: prev.destination_warehouse || whRes.results[0]?.id || "",
        product: prev.product || prRes.results[0]?.id || "",
      }));
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleCreateSupplier = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await nexusService.createSupplier(supForm);
      setShowNewSup(false);
      setNotice({ tone: "success", text: `Supplier ${supForm.name} registered.` });
      loadAll();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const handleCreatePO = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await nexusService.createPO({
        supplier: poForm.supplier,
        destination_warehouse: poForm.destination_warehouse,
        expected_delivery_date: poForm.expected_delivery_date,
        items: [{ product: poForm.product, ordered_quantity: Number(poForm.ordered_quantity) }],
      });
      setShowNewPO(false);
      setNotice({ tone: "success", text: "Purchase order created." });
      setTab("pos");
      loadAll();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const handleApprovePO = async (id: string) => {
    try {
      await nexusService.approvePO(id);
      setNotice({ tone: "success", text: "Purchase order approved." });
      loadAll();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const handleReceiveFullPO = async (po: PurchaseOrder) => {
    try {
      const items = po.items
        .filter((i) => i.outstanding_quantity > 0)
        .map((i) => ({ item_id: i.id, received_quantity: i.outstanding_quantity, rejected_quantity: 0 }));
      await nexusService.receivePO(po.id, items);
      setNotice({ tone: "success", text: `${po.po_number} received into warehouse inventory & scorecard updated.` });
      loadAll();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const bandTone = (band: string) => {
    if (band === "Excellent") return "success";
    if (band === "Reliable") return "info";
    if (band === "Watchlist") return "warning";
    if (band === "At Risk") return "danger";
    return "neutral";
  };

  const chartData = scorecards
    .filter((sc) => sc.overall_reliability_score !== null)
    .map((sc) => ({
      name: sc.supplier_code,
      Score: sc.overall_reliability_score,
      OnTime: sc.on_time_delivery_pct,
      Quality: sc.quality_acceptance_pct,
    }));

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">
            Suppliers, Scorecards & Procurement
          </h1>
          <p className="mt-0.5 text-xs text-nexus-muted">
            Checkpoint 3 · Weighted historical reliability: 35% On-Time · 30% Quality · 25% Completion · 10% Delay.
          </p>
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={() => setShowNewSup(true)} className="nexus-btn-secondary py-2 text-xs">
            <Plus className="h-3.5 w-3.5" /> Add Supplier
          </button>
          <button type="button" onClick={() => setShowNewPO(true)} className="nexus-btn-primary py-2 text-xs">
            <ShoppingBag className="h-3.5 w-3.5" /> Create PO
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

      <div className="flex gap-1 rounded-xl border border-slate-200 bg-slate-100/80 p-1 text-xs font-semibold w-fit dark:border-slate-700 dark:bg-slate-900">
        {([
          ["scorecards", "Scorecard Comparison"],
          ["suppliers", `Directory (${suppliers.length})`],
          ["pos", `Purchase Orders (${pos.length})`],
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
        <div className="py-12 text-center text-xs text-nexus-muted"><Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />Loading supplier data...</div>
      ) : tab === "scorecards" ? (
        <div className="space-y-5">
          {chartData.length > 0 && (
            <div className="nexus-card p-5">
              <h2 className="mb-3 text-sm font-bold text-nexus-navy dark:text-white">Supplier Reliability Comparison (0–100)</h2>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={chartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Bar dataKey="Score" fill="#4F46E5" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="OnTime" fill="#06B6D4" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="Quality" fill="#10B981" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          <div className="grid gap-4 md:grid-cols-2">
            {scorecards.map((sc) => (
              <div key={sc.supplier_id} className="nexus-card space-y-3 p-5">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="font-mono text-[11px] font-bold text-nexus-indigo">{sc.supplier_code}</div>
                    <h3 className="text-sm font-bold text-nexus-navy dark:text-white">{sc.supplier_name}</h3>
                    <p className="text-[11px] text-nexus-muted">{sc.city}, {sc.state} · {sc.total_deliveries_recorded} deliveries</p>
                  </div>
                  <div className="text-right">
                    <div className="text-2xl font-extrabold text-nexus-navy dark:text-white">
                      {sc.overall_reliability_score !== null ? sc.overall_reliability_score : "—"}
                    </div>
                    <StatusPill label={sc.rating_band} tone={bandTone(sc.rating_band)} />
                  </div>
                </div>
                <div className="grid grid-cols-4 gap-2 rounded-xl bg-slate-50 p-2.5 text-center text-[11px] dark:bg-slate-900">
                  <div><div className="text-[10px] text-nexus-muted">On-Time</div><div className="font-bold">{sc.on_time_delivery_pct !== null ? `${sc.on_time_delivery_pct}%` : "N/A"}</div></div>
                  <div><div className="text-[10px] text-nexus-muted">Quality</div><div className="font-bold">{sc.quality_acceptance_pct !== null ? `${sc.quality_acceptance_pct}%` : "N/A"}</div></div>
                  <div><div className="text-[10px] text-nexus-muted">Complete</div><div className="font-bold">{sc.order_completion_pct !== null ? `${sc.order_completion_pct}%` : "N/A"}</div></div>
                  <div><div className="text-[10px] text-nexus-muted">Avg Delay</div><div className="font-bold">{sc.average_delay_days !== null ? `${sc.average_delay_days}d` : "N/A"}</div></div>
                </div>
                <p className="text-[11px] text-nexus-muted">{sc.status_note}</p>
              </div>
            ))}
          </div>
        </div>
      ) : tab === "suppliers" ? (
        <div className="nexus-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50/80 text-[11px] font-semibold uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-900/60">
                <tr>
                  <th className="px-4 py-3">Code / Name</th>
                  <th className="px-4 py-3">Contact (+91)</th>
                  <th className="px-4 py-3">Location (India)</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {suppliers.map((s) => (
                  <tr key={s.id}>
                    <td className="px-4 py-3">
                      <div className="font-mono text-[10px] font-bold text-nexus-indigo">{s.supplier_code}</div>
                      <div className="font-semibold text-nexus-navy dark:text-white">{s.name}</div>
                    </td>
                    <td className="px-4 py-3"><div>{s.contact_person || "—"}</div><div className="text-[11px] text-nexus-muted">{s.phone_display}</div></td>
                    <td className="px-4 py-3">{s.city}, {s.state} {s.pin_code ? `- ${s.pin_code}` : ""}</td>
                    <td className="px-4 py-3">{s.category}</td>
                    <td className="px-4 py-3"><StatusPill label={s.reliability_score !== null ? `${s.reliability_score} · ${s.rating_band}` : "Unrated"} tone={bandTone(s.rating_band)} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="nexus-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50/80 text-[11px] font-semibold uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-900/60">
                <tr>
                  <th className="px-4 py-3">PO #</th>
                  <th className="px-4 py-3">Supplier</th>
                  <th className="px-4 py-3">Warehouse</th>
                  <th className="px-4 py-3">Expected (IST)</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Total (INR)</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {pos.map((po) => (
                  <tr key={po.id}>
                    <td className="px-4 py-3 font-mono font-bold text-nexus-indigo">{po.po_number}</td>
                    <td className="px-4 py-3">{po.supplier_name}</td>
                    <td className="px-4 py-3">{po.warehouse_code}</td>
                    <td className="px-4 py-3 text-nexus-muted">{po.expected_delivery_display}</td>
                    <td className="px-4 py-3"><StatusPill label={po.status.replace("_", " ")} tone={po.status === "received" ? "success" : po.status === "draft" ? "warning" : "info"} /></td>
                    <td className="px-4 py-3 text-right font-bold">{po.total_display}</td>
                    <td className="px-4 py-3 text-right">
                      {po.status === "draft" && (
                        <button type="button" onClick={() => handleApprovePO(po.id)} className="nexus-btn-primary py-1 text-[11px]">Approve</button>
                      )}
                      {["approved", "ordered", "partially_received"].includes(po.status) && (
                        <button type="button" onClick={() => handleReceiveFullPO(po)} className="nexus-btn-secondary py-1 text-[11px]">Receive Goods</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* NEW SUPPLIER MODAL */}
      {showNewSup && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
          <form onSubmit={handleCreateSupplier} className="nexus-card w-full max-w-md space-y-3 p-6">
            <h3 className="text-base font-bold text-nexus-navy dark:text-white">Register Indian Supplier</h3>
            <div className="grid grid-cols-2 gap-2">
              <input required placeholder="Code (SUP-KA-05)" className="nexus-input" value={supForm.supplier_code} onChange={(e) => setSupForm({ ...supForm, supplier_code: e.target.value })} />
              <input required placeholder="Category" className="nexus-input" value={supForm.category} onChange={(e) => setSupForm({ ...supForm, category: e.target.value })} />
            </div>
            <input required placeholder="Company Name" className="nexus-input" value={supForm.name} onChange={(e) => setSupForm({ ...supForm, name: e.target.value })} />
            <input placeholder="Contact Person" className="nexus-input" value={supForm.contact_person} onChange={(e) => setSupForm({ ...supForm, contact_person: e.target.value })} />
            <IndianPhoneInput value={supForm.phone} onChange={(val) => setSupForm({ ...supForm, phone: val })} />
            <div className="grid grid-cols-3 gap-2">
              <select className="nexus-input" value={supForm.city} onChange={(e) => setSupForm({ ...supForm, city: e.target.value })}>
                {INDIAN_CITY_LIST.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
              <select className="nexus-input" value={supForm.state} onChange={(e) => setSupForm({ ...supForm, state: e.target.value })}>
                {INDIAN_STATES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
              <input maxLength={6} placeholder="PIN" className="nexus-input" value={supForm.pin_code} onChange={(e) => setSupForm({ ...supForm, pin_code: e.target.value.replace(/\D/g, "").slice(0, 6) })} />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowNewSup(false)} className="nexus-btn-secondary text-xs">Cancel</button>
              <button type="submit" className="nexus-btn-primary text-xs">Register</button>
            </div>
          </form>
        </div>
      )}

      {/* NEW PO MODAL */}
      {showNewPO && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
          <form onSubmit={handleCreatePO} className="nexus-card w-full max-w-md space-y-3 p-6">
            <h3 className="text-base font-bold text-nexus-navy dark:text-white">Create Purchase Order (INR)</h3>
            <select required className="nexus-input" value={poForm.supplier} onChange={(e) => setPoForm({ ...poForm, supplier: e.target.value })}>
              {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
            <select required className="nexus-input" value={poForm.destination_warehouse} onChange={(e) => setPoForm({ ...poForm, destination_warehouse: e.target.value })}>
              {warehouses.map((w) => <option key={w.id} value={w.id}>{w.code} — {w.city}</option>)}
            </select>
            <select required className="nexus-input" value={poForm.product} onChange={(e) => setPoForm({ ...poForm, product: e.target.value })}>
              {products.map((p) => <option key={p.id} value={p.id}>{p.sku} — {p.name}</option>)}
            </select>
            <div className="grid grid-cols-2 gap-2">
              <input required type="number" min={1} className="nexus-input" value={poForm.ordered_quantity} onChange={(e) => setPoForm({ ...poForm, ordered_quantity: Number(e.target.value) })} />
              <input required type="date" className="nexus-input" value={poForm.expected_delivery_date} onChange={(e) => setPoForm({ ...poForm, expected_delivery_date: e.target.value })} />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowNewPO(false)} className="nexus-btn-secondary text-xs">Cancel</button>
              <button type="submit" className="nexus-btn-primary text-xs">Create PO</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
