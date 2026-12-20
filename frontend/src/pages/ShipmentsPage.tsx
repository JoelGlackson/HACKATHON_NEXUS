import L from "leaflet";
import { AlertTriangle, CheckCircle2, Loader2, MapPin, Search, Truck, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { MapContainer, Marker, Polyline, Popup, TileLayer } from "react-leaflet";

import { StatusPill } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { extractApiError } from "@/services/api";
import { nexusService, type Shipment } from "@/services/nexusService";
import { isStaff } from "@/utils/roles";

// Vite-safe custom circle pin icons (no broken image URLs in bundled assets)
const makePin = (color: string, size = 14) =>
  L.divIcon({
    className: "",
    html: `<div style="width:${size}px;height:${size}px;background:${color};border:2.5px solid #fff;border-radius:9999px;box-shadow:0 2px 8px rgba(15,23,42,.35)"></div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });

const PIN_ORIGIN = makePin("#172554", 14);
const PIN_CURRENT = makePin("#06B6D4", 18);
const PIN_DEST = makePin("#10B981", 14);

export function ShipmentsPage() {
  const { user } = useAuth();
  const staff = isStaff(user);

  const [shipments, setShipments] = useState<Shipment[]>([]);
  const [selected, setSelected] = useState<Shipment | null>(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [trackInput, setTrackInput] = useState("");
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<{ tone: "success" | "error"; text: string } | null>(null);
  const [delayReason, setDelayReason] = useState("");
  const [showDelayForm, setShowDelayForm] = useState(false);

  const loadShipments = useCallback(async () => {
    setLoading(true);
    try {
      const res = await nexusService.listShipments({ status: statusFilter || undefined });
      setShipments(res.results);
      if (res.results.length > 0 && !selected) {
        setSelected(res.results[0]);
      } else if (selected) {
        const refreshed = res.results.find((s) => s.id === selected.id);
        if (refreshed) setSelected(refreshed);
      }
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    loadShipments();
  }, [loadShipments]);

  const handlePublicLookup = async () => {
    if (!trackInput.trim()) return;
    try {
      const pub = await nexusService.trackPublic(trackInput.trim());
      setNotice({
        tone: "success",
        text: `${pub.tracking_id}: ${pub.status.toUpperCase()} (${pub.origin_city} → ${pub.city}) · ${pub.is_simulated_tracking ? "Simulated" : "Live GPS"}`,
      });
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err, "Tracking ID not found.") });
    }
  };

  const handleReportDelay = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !delayReason.trim()) return;
    try {
      const updated = await nexusService.reportDelay(selected.id, { delay_reason: delayReason });
      setSelected(updated);
      setDelayReason("");
      setShowDelayForm(false);
      setNotice({ tone: "success", text: `Delay recorded for ${updated.tracking_id}.` });
      loadShipments();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const handleConfirmDelivery = async () => {
    if (!selected) return;
    try {
      const updated = await nexusService.confirmDelivery(selected.id, {
        delivery_notes: "Delivery confirmed from NEXUS Tracker.",
      });
      setSelected(updated);
      setNotice({ tone: "success", text: `Delivery confirmed for ${updated.tracking_id}.` });
      loadShipments();
    } catch (err) {
      setNotice({ tone: "error", text: extractApiError(err) });
    }
  };

  const toneFor = (st: string) => {
    if (st === "delivered") return "success";
    if (st === "delayed" || st === "failed" || st === "cancelled") return "danger";
    if (st === "out_for_delivery" || st === "in_transit") return "info";
    return "neutral";
  };

  const routePositions: [number, number][] =
    selected?.origin_lat && selected?.origin_lng && selected?.dest_lat && selected?.dest_lng
      ? [
          [Number(selected.origin_lat), Number(selected.origin_lng)],
          ...(selected.current_lat && selected.current_lng
            ? [[Number(selected.current_lat), Number(selected.current_lng)] as [number, number]]
            : []),
          [Number(selected.dest_lat), Number(selected.dest_lng)],
        ]
      : [];

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">
              Shipment Tracker & India Corridor Map
            </h1>
            <StatusPill label="Simulated Demo Tracking" tone="warning" />
          </div>
          <p className="mt-0.5 text-xs text-nexus-muted">
            Interactive OpenStreetMap tracking across Indian routes. Live GPS hardware is not attached in demo mode.
          </p>
        </div>

        <div className="flex gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              placeholder="Track ID (NXS-...)"
              value={trackInput}
              onChange={(e) => setTrackInput(e.target.value)}
              className="nexus-input w-52 py-2 pl-9 text-xs font-mono"
            />
          </div>
          <button type="button" onClick={handlePublicLookup} className="nexus-btn-secondary py-2 text-xs">
            Lookup
          </button>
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
          <span>{notice.text}</span>
          <button type="button" onClick={() => setNotice(null)}><X className="h-3.5 w-3.5" /></button>
        </div>
      )}

      <div className="grid gap-5 lg:grid-cols-12">
        {/* Shipment List */}
        <div className="nexus-card flex flex-col p-4 lg:col-span-4">
          <div className="mb-3 flex items-center justify-between gap-2">
            <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Active Shipments</h2>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-[11px] dark:border-slate-700 dark:bg-slate-900"
            >
              <option value="">All Statuses</option>
              <option value="in_transit">In Transit</option>
              <option value="delayed">Delayed</option>
              <option value="out_for_delivery">Out for Delivery</option>
              <option value="dispatched">Dispatched</option>
              <option value="delivered">Delivered</option>
            </select>
          </div>
          {loading ? (
            <div className="py-12 text-center text-xs text-nexus-muted">
              <Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />
              Loading shipments...
            </div>
          ) : shipments.length === 0 ? (
            <p className="py-10 text-center text-xs text-nexus-muted">No shipments found.</p>
          ) : (
            <div className="max-h-[520px] space-y-2 overflow-y-auto pr-1">
              {shipments.map((sh) => {
                const active = selected?.id === sh.id;
                return (
                  <button
                    key={sh.id}
                    type="button"
                    onClick={() => setSelected(sh)}
                    className={`w-full rounded-xl border p-3 text-left transition ${
                      active
                        ? "border-nexus-indigo bg-indigo-50/70 dark:bg-indigo-500/15"
                        : "border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-[11px] font-bold text-nexus-indigo">{sh.tracking_id}</span>
                      <StatusPill label={sh.status.replace(/_/g, " ")} tone={toneFor(sh.status)} />
                    </div>
                    <div className="mt-1.5 flex items-center gap-1.5 text-xs font-semibold text-nexus-navy dark:text-white">
                      <Truck className="h-3.5 w-3.5 text-nexus-cyan" />
                      {sh.origin_city} → {sh.city}
                    </div>
                    <div className="mt-1 flex items-center justify-between text-[10px] text-nexus-muted">
                      <span>{sh.estimated_distance_km ? `${sh.estimated_distance_km} km est.` : sh.state}</span>
                      <span>ETA: {sh.expected_delivery_display}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Interactive India Map + Detail Timeline */}
        <div className="space-y-5 lg:col-span-8">
          <div className="nexus-card overflow-hidden">
            <div className="h-[340px] w-full">
              <MapContainer center={[14.5, 77.6]} zoom={5} className="h-full w-full" scrollWheelZoom={false}>
                <TileLayer
                  attribution="&copy; OpenStreetMap contributors"
                  url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                />
                {selected?.origin_lat && selected?.origin_lng && (
                  <Marker position={[Number(selected.origin_lat), Number(selected.origin_lng)]} icon={PIN_ORIGIN}>
                    <Popup>Origin: {selected.origin_warehouse_name} ({selected.origin_city})</Popup>
                  </Marker>
                )}
                {selected?.current_lat && selected?.current_lng && (
                  <Marker position={[Number(selected.current_lat), Number(selected.current_lng)]} icon={PIN_CURRENT}>
                    <Popup>
                      <strong>{selected.tracking_id}</strong><br />
                      {selected.current_location_name}<br />
                      <em>{selected.is_simulated_tracking ? "Simulated location" : "Live GPS"}</em>
                    </Popup>
                  </Marker>
                )}
                {selected?.dest_lat && selected?.dest_lng && (
                  <Marker position={[Number(selected.dest_lat), Number(selected.dest_lng)]} icon={PIN_DEST}>
                    <Popup>Destination: {selected.city}, {selected.state}</Popup>
                  </Marker>
                )}
                {routePositions.length >= 2 && (
                  <Polyline positions={routePositions} pathOptions={{ color: "#4F46E5", weight: 3.5, dashArray: "6 6" }} />
                )}
              </MapContainer>
            </div>
          </div>

          {selected && (
            <div className="nexus-card space-y-4 p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-bold text-nexus-indigo">{selected.tracking_id}</span>
                    <StatusPill label={selected.status.replace(/_/g, " ")} tone={toneFor(selected.status)} />
                    <StatusPill
                      label={selected.is_simulated_tracking ? "DEMO DATA (Simulated)" : "LIVE GPS"}
                      tone={selected.is_simulated_tracking ? "warning" : "success"}
                    />
                    {selected.is_location_stale && selected.status !== "delivered" && (
                      <StatusPill label="GPS Stale / Awaiting Ping" tone="danger" />
                    )}
                  </div>
                  <p className="mt-1 flex items-center gap-1.5 text-xs text-nexus-muted">
                    <MapPin className="h-3.5 w-3.5" />
                    Current: <strong className="text-nexus-navy dark:text-white">{selected.current_location_name}</strong> ·
                    Last GPS: {selected.last_location_display || "No ping yet"} ·
                    Vehicle: {selected.vehicle_number || "Unassigned"} · Driver: {selected.assigned_to_name || "Unassigned"}
                  </p>
                </div>
                {staff && selected.status !== "delivered" && selected.status !== "cancelled" && (
                  <div className="flex gap-2">
                    <button type="button" onClick={() => setShowDelayForm((v) => !v)} className="nexus-btn-secondary py-1.5 text-xs text-amber-600">
                      <AlertTriangle className="h-3.5 w-3.5" />
                      Report Delay
                    </button>
                    <button type="button" onClick={handleConfirmDelivery} className="nexus-btn-primary py-1.5 text-xs">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      Confirm Delivery
                    </button>
                  </div>
                )}
              </div>

              {showDelayForm && (
                <form onSubmit={handleReportDelay} className="flex gap-2">
                  <input
                    required
                    placeholder="Reason for delay (e.g., NH-48 congestion near Hosur)..."
                    value={delayReason}
                    onChange={(e) => setDelayReason(e.target.value)}
                    className="nexus-input text-xs"
                  />
                  <button type="submit" className="nexus-btn-primary shrink-0 text-xs">Save</button>
                </form>
              )}

              <div className="space-y-2 border-t border-slate-100 pt-3 dark:border-slate-800">
                <h3 className="text-xs font-bold uppercase tracking-wider text-nexus-muted">Shipment Timeline (IST)</h3>
                {selected.events.map((ev) => (
                  <div key={ev.id} className="flex justify-between gap-3 border-l-2 border-nexus-cyan pl-3 text-xs">
                    <div>
                      <span className="font-semibold capitalize">{ev.new_status.replace(/_/g, " ")}</span>
                      {ev.location ? ` · ${ev.location}` : ""} — <span className="text-nexus-muted">{ev.description}</span>
                    </div>
                    <span className="shrink-0 text-[10px] text-slate-400">{ev.timestamp_display}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
