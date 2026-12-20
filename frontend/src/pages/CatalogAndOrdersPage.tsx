import {
  CheckCircle2,
  Loader2,
  Minus,
  Package,
  Plus,
  Search,
  ShoppingCart,
  Ticket,
  Trash2,
  X,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";

import { IndianPhoneInput } from "@/components/IndianPhoneInput";
import { StatusPill } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { extractApiError } from "@/services/api";
import {
  nexusService,
  type Order,
  type Product,
  type ProductCategory,
  type SupportTicket,
} from "@/services/nexusService";
import {
  formatINR,
  INDIAN_CITY_LIST,
  INDIAN_STATES,
  isValidIndianMobile,
  isValidIndianPin,
} from "@/utils/india";
import { isStaff } from "@/utils/roles";

export function CatalogAndOrdersPage({ defaultTab = "orders" }: { defaultTab?: "catalog" | "orders" | "tickets" }) {
  const { user } = useAuth();
  const staff = isStaff(user);

  const [tab, setTab] = useState<"catalog" | "orders" | "tickets">(defaultTab);
  const [categories, setCategories] = useState<ProductCategory[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [orders, setOrders] = useState<Order[]>([]);
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [search, setSearch] = useState("");
  const [catFilter, setCatFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  // Cart & Indian Checkout State
  const [cart, setCart] = useState<Record<string, { product: Product; qty: number }>>({});
  const [showCheckout, setShowCheckout] = useState(false);
  const [checkoutPhone, setCheckoutPhone] = useState(user?.phone || "");
  const [address1, setAddress1] = useState("");
  const [locality, setLocality] = useState("");
  const [city, setCity] = useState("Bengaluru");
  const [stateName, setStateName] = useState("Karnataka");
  const [pinCode, setPinCode] = useState("560001");
  const [placingOrder, setPlacingOrder] = useState(false);

  // Order detail modal
  const [activeOrder, setActiveOrder] = useState<Order | null>(null);

  // Support ticket form
  const [ticketSubject, setTicketSubject] = useState("");
  const [ticketDesc, setTicketDesc] = useState("");
  const [ticketPriority, setTicketPriority] = useState("medium");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [cRes, pRes, oRes, tRes] = await Promise.all([
        nexusService.listCategories(),
        nexusService.listProducts({
          search: search || undefined,
          category: catFilter || undefined,
          product_type: "finished_good",
        }),
        nexusService.listOrders(),
        nexusService.listSupportTickets(),
      ]);
      setCategories(cRes);
      setProducts(pRes.results);
      setOrders(oRes.results);
      setTickets(tRes.results);
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    } finally {
      setLoading(false);
    }
  }, [search, catFilter]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const cartItems = useMemo(() => Object.values(cart), [cart]);
  const cartSubtotal = useMemo(
    () => cartItems.reduce((sum, it) => sum + Number(it.product.selling_price_inr) * it.qty, 0),
    [cartItems]
  );
  const cartTax = useMemo(
    () => cartItems.reduce((sum, it) => sum + (Number(it.product.selling_price_inr) * it.qty * Number(it.product.gst_rate)) / 100, 0),
    [cartItems]
  );

  const addToCart = (p: Product) => {
    setCart((prev) => ({
      ...prev,
      [p.id]: { product: p, qty: (prev[p.id]?.qty || 0) + 1 },
    }));
  };

  const adjustQty = (pid: string, delta: number) => {
    setCart((prev) => {
      const existing = prev[pid];
      if (!existing) return prev;
      const next = existing.qty + delta;
      if (next <= 0) {
        const copy = { ...prev };
        delete copy[pid];
        return copy;
      }
      return { ...prev, [pid]: { ...existing, qty: next } };
    });
  };

  const handlePlaceOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (cartItems.length === 0) return;
    if (checkoutPhone && !isValidIndianMobile(checkoutPhone)) {
      setNotice({ tone: "error", text: "Enter a valid 10-digit Indian mobile number (+91)." });
      return;
    }
    if (!isValidIndianPin(pinCode)) {
      setNotice({ tone: "error", text: "Enter a valid 6-digit Indian PIN code." });
      return;
    }
    setPlacingOrder(true);
    try {
      const created = await nexusService.createOrder({
        items: cartItems.map((i) => ({ product: i.product.id, quantity: i.qty })),
        contact_phone: checkoutPhone,
        address_line1: address1 || `${city} Delivery Address`,
        locality,
        city,
        state: stateName,
        pin_code: pinCode,
      });
      setCart({});
      setShowCheckout(false);
      setNotice({ tone: "success", text: `Order ${created.order_number} placed (${created.total_display}).` });
      setTab("orders");
      loadAll();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    } finally {
      setPlacingOrder(false);
    }
  };

  const handleOrderTransition = async (orderId: string, nextStatus: string) => {
    try {
      const updated = await nexusService.updateOrderStatus(orderId, nextStatus);
      setActiveOrder(updated);
      setNotice({ tone: "success", text: `Order ${updated.order_number} moved to ${nextStatus}.` });
      loadAll();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const handleCancelOrder = async (orderId: string) => {
    try {
      const updated = await nexusService.cancelOrder(orderId, "Cancelled from dashboard.");
      setActiveOrder(updated);
      setNotice({ tone: "success", text: `Order ${updated.order_number} cancelled.` });
      loadAll();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const handleCreateTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ticketSubject.trim() || !ticketDesc.trim()) return;
    try {
      await nexusService.createSupportTicket({
        subject: ticketSubject,
        description: ticketDesc,
        priority: ticketPriority,
      });
      setTicketSubject("");
      setTicketDesc("");
      setNotice({ tone: "success", text: "Support ticket submitted." });
      loadAll();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const statusTone = (st: string) => {
    if (st === "delivered") return "success";
    if (st === "cancelled") return "danger";
    if (st === "pending") return "warning";
    return "info";
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">
            Catalogue, Orders & Support
          </h1>
          <p className="mt-0.5 text-xs text-nexus-muted">
            All pricing in INR (₹) with Indian GST calculated strictly on the Django backend.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex rounded-xl border border-slate-200 bg-slate-100/80 p-1 text-xs font-semibold dark:border-slate-700 dark:bg-slate-900">
            {(["catalog", "orders", "tickets"] as const).map((t) => (
              <button
                key={t}
                type="button"
                onClick={() => setTab(t)}
                className={`rounded-lg px-3 py-1.5 capitalize transition ${
                  tab === t ? "bg-white text-nexus-navy shadow-sm dark:bg-slate-800 dark:text-white" : "text-nexus-muted"
                }`}
              >
                {t}
              </button>
            ))}
          </div>
          {cartItems.length > 0 && (
            <button type="button" onClick={() => setShowCheckout(true)} className="nexus-btn-primary text-xs">
              <ShoppingCart className="h-4 w-4" />
              Cart ({cartItems.reduce((s, i) => s + i.qty, 0)}) · {formatINR(cartSubtotal + cartTax)}
            </button>
          )}
        </div>
      </div>

      {notice && (
        <div
          className={`flex items-center justify-between rounded-xl border px-4 py-2.5 text-xs font-medium ${
            notice.tone === "success"
              ? "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300"
              : "border-red-200 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-300"
          }`}
        >
          <span className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4" />
            {notice.text}
          </span>
          <button type="button" onClick={() => setNotice(null)}>
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* CATALOG TAB */}
      {tab === "catalog" && (
        <div className="space-y-4">
          <div className="nexus-card flex flex-col gap-3 p-4 sm:flex-row">
            <div className="relative flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                placeholder="Search SKU or paper product..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="nexus-input pl-9"
              />
            </div>
            <select value={catFilter} onChange={(e) => setCatFilter(e.target.value)} className="nexus-input sm:w-56">
              <option value="">All Categories</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>

          {loading ? (
            <div className="py-12 text-center text-xs text-nexus-muted">
              <Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />
              Loading INR product catalogue...
            </div>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {products.map((p) => {
                const inCart = cart[p.id]?.qty || 0;
                return (
                  <div key={p.id} className="nexus-card flex flex-col justify-between p-4">
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <span className="rounded bg-indigo-50 px-2 py-0.5 font-mono text-[10px] font-bold text-nexus-indigo dark:bg-indigo-500/20">
                          {p.sku}
                        </span>
                        <span className="text-[10px] font-semibold text-nexus-muted">{p.category_name}</span>
                      </div>
                      <h3 className="mt-2.5 text-sm font-bold text-nexus-navy dark:text-white">{p.name}</h3>
                      <p className="mt-1 text-[11px] text-nexus-muted">
                        Unit: {p.unit_of_measurement} · GST: {p.gst_rate}%
                        {p.gsm_weight ? ` · ${p.gsm_weight} GSM` : ""}
                      </p>
                      <div className="mt-3 flex items-baseline justify-between">
                        <span className="text-lg font-extrabold text-nexus-navy dark:text-white">{p.price_display}</span>
                        {p.available_stock !== null && (
                          <StatusPill
                            label={`${p.available_stock} avail`}
                            tone={p.available_stock > 50 ? "success" : p.available_stock > 0 ? "warning" : "danger"}
                          />
                        )}
                      </div>
                    </div>
                    <div className="mt-4">
                      {inCart > 0 ? (
                        <div className="flex items-center justify-between rounded-xl border border-indigo-200 bg-indigo-50/70 px-2 py-1 dark:border-indigo-500/30 dark:bg-indigo-500/10">
                          <button type="button" onClick={() => adjustQty(p.id, -1)} className="rounded-lg p-1 hover:bg-white dark:hover:bg-slate-800">
                            <Minus className="h-3.5 w-3.5" />
                          </button>
                          <span className="text-xs font-bold">{inCart}</span>
                          <button type="button" onClick={() => adjustQty(p.id, 1)} className="rounded-lg p-1 hover:bg-white dark:hover:bg-slate-800">
                            <Plus className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      ) : (
                        <button type="button" onClick={() => addToCart(p)} className="nexus-btn-primary w-full text-xs">
                          <Plus className="h-3.5 w-3.5" />
                          Add to Order
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ORDERS TAB */}
      {tab === "orders" && (
        <div className="nexus-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50/80 text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-900/60">
                <tr>
                  <th className="px-4 py-3">Order #</th>
                  <th className="px-4 py-3">Customer</th>
                  <th className="px-4 py-3">Destination (India)</th>
                  <th className="px-4 py-3">Date (IST)</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Total (INR)</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {orders.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="py-10 text-center text-nexus-muted">
                      <Package className="mx-auto mb-2 h-6 w-6 opacity-40" />
                      No orders found. Browse the Catalogue to place an order.
                    </td>
                  </tr>
                ) : (
                  orders.map((ord) => (
                    <tr key={ord.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                      <td className="px-4 py-3 font-mono font-semibold text-nexus-indigo">{ord.order_number}</td>
                      <td className="px-4 py-3">
                        <div className="font-semibold text-nexus-navy dark:text-white">{ord.customer_name}</div>
                        <div className="text-[10px] text-nexus-muted">{ord.customer_company}</div>
                      </td>
                      <td className="px-4 py-3 text-slate-600 dark:text-slate-300">
                        {ord.city}, {ord.state} {ord.pin_code ? `- ${ord.pin_code}` : ""}
                      </td>
                      <td className="whitespace-nowrap px-4 py-3 text-[11px] text-nexus-muted">{ord.order_date_display}</td>
                      <td className="px-4 py-3"><StatusPill label={ord.status} tone={statusTone(ord.status)} /></td>
                      <td className="px-4 py-3 text-right font-bold text-nexus-navy dark:text-white">{ord.total_display}</td>
                      <td className="px-4 py-3 text-right">
                        <button type="button" onClick={() => setActiveOrder(ord)} className="nexus-btn-secondary py-1.5 text-[11px]">
                          View & Timeline
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* SUPPORT TICKETS TAB */}
      {tab === "tickets" && (
        <div className="grid gap-5 lg:grid-cols-12">
          <form onSubmit={handleCreateTicket} className="nexus-card space-y-3 p-5 lg:col-span-5">
            <div className="flex items-center gap-2">
              <Ticket className="h-4 w-4 text-nexus-indigo" />
              <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Raise Support Ticket</h2>
            </div>
            <input
              required
              placeholder="Subject"
              className="nexus-input"
              value={ticketSubject}
              onChange={(e) => setTicketSubject(e.target.value)}
            />
            <textarea
              required
              rows={4}
              placeholder="Describe the shipment delay, order issue, or quality concern..."
              className="nexus-input"
              value={ticketDesc}
              onChange={(e) => setTicketDesc(e.target.value)}
            />
            <select value={ticketPriority} onChange={(e) => setTicketPriority(e.target.value)} className="nexus-input">
              <option value="low">Low Priority</option>
              <option value="medium">Medium Priority</option>
              <option value="high">High Priority</option>
              <option value="urgent">Urgent</option>
            </select>
            <button type="submit" className="nexus-btn-primary w-full text-xs">Submit Ticket</button>
          </form>

          <div className="nexus-card divide-y divide-slate-100 p-5 dark:divide-slate-800 lg:col-span-7">
            <h2 className="mb-3 text-sm font-bold text-nexus-navy dark:text-white">Support Ticket Queue</h2>
            {tickets.length === 0 ? (
              <p className="py-8 text-center text-xs text-nexus-muted">No support tickets yet.</p>
            ) : (
              tickets.map((tk) => (
                <div key={tk.id} className="py-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[11px] font-bold text-nexus-indigo">{tk.ticket_number}</span>
                    <div className="flex gap-1.5">
                      <StatusPill label={tk.priority} tone={tk.priority === "urgent" || tk.priority === "high" ? "danger" : "neutral"} />
                      <StatusPill label={tk.status.replace("_", " ")} tone={tk.status === "resolved" ? "success" : "info"} />
                    </div>
                  </div>
                  <p className="mt-1 text-xs font-semibold text-nexus-navy dark:text-white">{tk.subject}</p>
                  <p className="mt-0.5 text-[11px] text-nexus-muted">{tk.description}</p>
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* CHECKOUT MODAL */}
      {showCheckout && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
          <form onSubmit={handlePlaceOrder} className="nexus-card max-h-[90vh] w-full max-w-lg space-y-4 overflow-y-auto p-6">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-nexus-navy dark:text-white">Indian Delivery Checkout</h3>
              <button type="button" onClick={() => setShowCheckout(false)}><X className="h-4 w-4" /></button>
            </div>
            <div className="divide-y divide-slate-100 rounded-xl border border-slate-200 p-3 text-xs dark:divide-slate-800 dark:border-slate-700">
              {cartItems.map(({ product, qty }) => (
                <div key={product.id} className="flex items-center justify-between py-2">
                  <div>
                    <div className="font-semibold">{product.name}</div>
                    <div className="text-[11px] text-nexus-muted">{qty} × {product.price_display} (+{product.gst_rate}% GST)</div>
                  </div>
                  <button type="button" onClick={() => adjustQty(product.id, -qty)} className="text-red-500">
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
              <div className="flex justify-between pt-2 font-bold text-nexus-navy dark:text-white">
                <span>Estimated Total (incl. GST)</span>
                <span>{formatINR(cartSubtotal + cartTax)}</span>
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Contact Mobile (+91)</label>
              <IndianPhoneInput value={checkoutPhone} onChange={setCheckoutPhone} />
            </div>
            <div className="grid gap-3 sm:grid-cols-2">
              <input required placeholder="Address Line 1" className="nexus-input sm:col-span-2" value={address1} onChange={(e) => setAddress1(e.target.value)} />
              <input placeholder="Locality / Area" className="nexus-input" value={locality} onChange={(e) => setLocality(e.target.value)} />
              <select className="nexus-input" value={city} onChange={(e) => setCity(e.target.value)}>
                {INDIAN_CITY_LIST.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
              <select className="nexus-input" value={stateName} onChange={(e) => setStateName(e.target.value)}>
                {INDIAN_STATES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
              <input
                required
                maxLength={6}
                placeholder="6-digit PIN Code"
                className="nexus-input"
                value={pinCode}
                onChange={(e) => setPinCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
              />
            </div>
            <button type="submit" disabled={placingOrder} className="nexus-btn-primary w-full">
              {placingOrder && <Loader2 className="h-4 w-4 animate-spin" />}
              Place Order (INR)
            </button>
          </form>
        </div>
      )}

      {/* ORDER DETAIL / TIMELINE MODAL */}
      {activeOrder && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
          <div className="nexus-card max-h-[90vh] w-full max-w-xl space-y-4 overflow-y-auto p-6">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="font-mono text-base font-bold text-nexus-indigo">{activeOrder.order_number}</h3>
                <p className="text-xs text-nexus-muted">{activeOrder.formatted_address} · {activeOrder.contact_phone_display}</p>
              </div>
              <button type="button" onClick={() => setActiveOrder(null)}><X className="h-4 w-4" /></button>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 p-3 text-xs dark:bg-slate-900">
              <StatusPill label={activeOrder.status} tone={statusTone(activeOrder.status)} />
              <div className="font-bold text-nexus-navy dark:text-white">
                Subtotal {activeOrder.subtotal_display} + GST {activeOrder.tax_display} = {activeOrder.total_display}
              </div>
            </div>
            <div className="space-y-1.5 text-xs">
              <h4 className="font-bold">Items</h4>
              {activeOrder.items.map((it) => (
                <div key={it.id} className="flex justify-between rounded-lg border border-slate-100 px-3 py-2 dark:border-slate-800">
                  <span>{it.product_name} × {it.quantity}</span>
                  <span className="font-semibold">{it.line_total_display}</span>
                </div>
              ))}
            </div>
            <div className="space-y-2 text-xs">
              <h4 className="font-bold">Order Timeline (IST)</h4>
              {activeOrder.timeline.map((ev) => (
                <div key={ev.id} className="flex justify-between border-l-2 border-nexus-indigo pl-3">
                  <div>
                    <span className="font-semibold capitalize">{ev.new_status}</span> — {ev.note}
                  </div>
                  <span className="shrink-0 text-[10px] text-nexus-muted">{ev.timestamp_display}</span>
                </div>
              ))}
            </div>
            <div className="flex flex-wrap justify-end gap-2 pt-2">
              {staff && activeOrder.allowed_next_statuses.filter((s) => s !== "cancelled").map((next) => (
                <button key={next} type="button" onClick={() => handleOrderTransition(activeOrder.id, next)} className="nexus-btn-primary py-1.5 text-xs capitalize">
                  Mark {next}
                </button>
              ))}
              {["pending", "confirmed", "processing"].includes(activeOrder.status) && (
                <button type="button" onClick={() => handleCancelOrder(activeOrder.id)} className="nexus-btn-secondary py-1.5 text-xs text-red-600">
                  Cancel Order
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
