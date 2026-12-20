import L from "leaflet";
import { Loader2, Route as RouteIcon, Sparkles, Warehouse as WhIcon } from "lucide-react";
import { useEffect, useState } from "react";
import { MapContainer, Marker, Polyline, Popup, TileLayer } from "react-leaflet";
import { Link } from "react-router-dom";

import { StatusPill } from "@/components/StatusBadge";
import { nexusService, type Warehouse } from "@/services/nexusService";
import { INDIAN_CITY_COORDS, INDIAN_CITY_LIST } from "@/utils/india";

const WH_PIN = L.divIcon({
  className: "",
  html: `<div style="width:16px;height:16px;background:#4F46E5;border:2.5px solid #fff;border-radius:9999px;box-shadow:0 2px 8px rgba(15,23,42,.35)"></div>`,
  iconSize: [16, 16],
  iconAnchor: [8, 8],
});

const STOP_PIN = L.divIcon({
  className: "",
  html: `<div style="width:14px;height:14px;background:#06B6D4;border:2.5px solid #fff;border-radius:9999px;box-shadow:0 2px 8px rgba(15,23,42,.35)"></div>`,
  iconSize: [14, 14],
  iconAnchor: [7, 7],
});

export function ControlTowerPage({ defaultTab = "tower" }: { defaultTab?: "tower" | "warehouses" | "routes" }) {
  const [tab, setTab] = useState<"tower" | "warehouses" | "routes">(defaultTab);
  const [tower, setTower] = useState<any>(null);
  const [warehouses, setWarehouses] = useState<Warehouse[]>([]);
  const [delays, setDelays] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const [originCity, setOriginCity] = useState("Bengaluru");
  const [selectedStops, setSelectedStops] = useState<string[]>(["Mysuru", "Chennai", "Coimbatore"]);
  const [routeResult, setRouteResult] = useState<any>(null);
  const [optimizing, setOptimizing] = useState(false);

  useEffect(() => {
    Promise.all([
      nexusService.getControlTower(),
      nexusService.listWarehouses(),
      nexusService.getDelayPredictions(),
    ])
      .then(([ct, wh, dl]) => {
        setTower(ct);
        setWarehouses(wh.results);
        setDelays(dl);
      })
      .finally(() => setLoading(false));
  }, []);

  const handleOptimize = async () => {
    setOptimizing(true);
    try {
      const originMeta = INDIAN_CITY_COORDS[originCity];
      const payload = {
        origin: { label: originCity, lat: originMeta.lat, lng: originMeta.lng },
        stops: selectedStops.map((c) => ({
          label: c,
          lat: INDIAN_CITY_COORDS[c].lat,
          lng: INDIAN_CITY_COORDS[c].lng,
          priority: c === "Chennai" ? "high" : "standard",
        })),
      };
      const res = await nexusService.optimizeRoute(payload);
      setRouteResult(res);
    } finally {
      setOptimizing(false);
    }
  };

  if (loading) {
    return (
      <div className="py-16 text-center text-xs text-nexus-muted">
        <Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />
        Initializing NEXUS AI Control Tower...
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">
              NEXUS AI Control Tower
            </h1>
            {tower && (
              <StatusPill
                label={`Status: ${tower.overall_status.toUpperCase()}`}
                tone={tower.overall_status === "critical" ? "danger" : tower.overall_status === "watch" ? "warning" : "success"}
              />
            )}
          </div>
          <p className="mt-0.5 text-xs text-nexus-muted">
            Checkpoint 4 · Unified alerts, smart warehouses, route optimization (km), and ML delay risks.
          </p>
        </div>
        <div className="flex gap-1 rounded-xl border border-slate-200 bg-slate-100/80 p-1 text-xs font-semibold dark:border-slate-700 dark:bg-slate-900">
          {([
            ["tower", "AI Control Tower"],
            ["warehouses", "Smart Warehouses"],
            ["routes", "Route Optimizer"],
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
      </div>

      {tab === "tower" && tower && (
        <div className="space-y-5">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="nexus-card p-4"><div className="text-xs text-nexus-muted">Active Shipments</div><div className="mt-1 text-2xl font-extrabold text-nexus-navy dark:text-white">{tower.summary.active_shipments}</div></div>
            <div className="nexus-card p-4"><div className="text-xs text-nexus-muted">Delayed / Failed</div><div className="mt-1 text-2xl font-extrabold text-red-600">{tower.summary.delayed_or_failed_shipments}</div></div>
            <div className="nexus-card p-4"><div className="text-xs text-nexus-muted">Low Stock SKUs</div><div className="mt-1 text-2xl font-extrabold text-amber-600">{tower.summary.low_stock_skus}</div></div>
            <div className="nexus-card p-4"><div className="text-xs text-nexus-muted">Supplier Warnings</div><div className="mt-1 text-2xl font-extrabold text-nexus-indigo">{tower.summary.supplier_warnings}</div></div>
          </div>

          <div className="grid gap-5 lg:grid-cols-12">
            <div className="nexus-card space-y-3 p-5 lg:col-span-7">
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-nexus-indigo" />
                <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Explainable Recommendations</h2>
              </div>
              {tower.recommendations.length === 0 ? (
                <p className="py-6 text-center text-xs text-nexus-muted">All supply chain signals look healthy right now.</p>
              ) : (
                tower.recommendations.map((rec: any) => (
                  <div key={rec.id} className="rounded-xl border border-slate-200 p-3.5 text-xs dark:border-slate-800">
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-bold text-nexus-navy dark:text-white">{rec.title}</span>
                      <StatusPill label={rec.severity} tone={rec.severity === "high" ? "danger" : rec.severity === "medium" ? "warning" : "info"} />
                    </div>
                    <p className="mt-1 text-[11px] text-nexus-muted">{rec.explanation}</p>
                    <div className="mt-2 flex items-center justify-between gap-2 border-t border-slate-100 pt-2 dark:border-slate-800">
                      <span className="text-[11px] font-medium text-nexus-indigo">Suggested: {rec.suggested_action}</span>
                      <Link to={rec.link} className="shrink-0 font-semibold text-nexus-navy hover:underline dark:text-cyan-300">Open →</Link>
                    </div>
                  </div>
                ))
              )}
            </div>

            <div className="nexus-card space-y-3 p-5 lg:col-span-5">
              <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Shipment Delay Risk Predictions</h2>
              {delays.map((d) => (
                <div key={d.shipment_id} className="rounded-xl border border-slate-200 p-3 text-xs dark:border-slate-800">
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-bold text-nexus-indigo">{d.tracking_id}</span>
                    <StatusPill label={`${d.delay_risk_pct}% risk`} tone={d.risk_band === "high" ? "danger" : d.risk_band === "medium" ? "warning" : "success"} />
                  </div>
                  <p className="mt-1 text-[11px] font-medium">{d.origin_city} → {d.destination_city}</p>
                  <p className="mt-0.5 text-[10px] text-nexus-muted">Model: {d.model_version} ({d.data_sufficiency.replace("_", " ")})</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === "warehouses" && (
        <div className="space-y-5">
          <div className="nexus-card overflow-hidden">
            <div className="h-72 w-full">
              <MapContainer center={[14.8, 77.2]} zoom={5} className="h-full w-full" scrollWheelZoom={false}>
                <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                {warehouses.filter((w) => w.latitude && w.longitude).map((wh) => (
                  <Marker key={wh.id} position={[Number(wh.latitude), Number(wh.longitude)]} icon={WH_PIN}>
                    <Popup><strong>{wh.name}</strong><br />{wh.city}, {wh.state}<br />Used: {wh.used_capacity_units} / {wh.total_capacity_units}</Popup>
                  </Marker>
                ))}
              </MapContainer>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {warehouses.map((wh) => (
              <div key={wh.id} className="nexus-card space-y-2.5 p-5">
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-bold text-nexus-indigo">
                    <WhIcon className="h-3.5 w-3.5" /> {wh.code}
                  </span>
                  <StatusPill label={wh.is_active ? "Active" : "Inactive"} tone={wh.is_active ? "success" : "danger"} />
                </div>
                <h3 className="text-sm font-bold text-nexus-navy dark:text-white">{wh.name}</h3>
                <p className="text-[11px] text-nexus-muted">{wh.city}, {wh.state} - {wh.pin_code} · {wh.contact_phone_display}</p>
                <div className="pt-1">
                  <div className="mb-1 flex justify-between text-[11px]">
                    <span>Capacity ({wh.used_capacity_units} / {wh.total_capacity_units})</span>
                    <span className="font-bold">{wh.capacity_utilization_pct ?? 0}%</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                    <div className="h-full rounded-full bg-gradient-to-r from-nexus-indigo to-nexus-cyan" style={{ width: `${Math.min(wh.capacity_utilization_pct ?? 0, 100)}%` }} />
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "routes" && (
        <div className="grid gap-5 lg:grid-cols-12">
          <div className="nexus-card space-y-4 p-5 lg:col-span-4">
            <div className="flex items-center gap-2">
              <RouteIcon className="h-4 w-4 text-nexus-indigo" />
              <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Multi-Stop India Optimizer</h2>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Origin Hub</label>
              <select className="nexus-input" value={originCity} onChange={(e) => setOriginCity(e.target.value)}>
                {INDIAN_CITY_LIST.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-semibold">Delivery Stops</label>
              <div className="max-h-48 space-y-1 overflow-y-auto rounded-xl border border-slate-200 p-2 dark:border-slate-700">
                {INDIAN_CITY_LIST.filter((c) => c !== originCity).map((c) => {
                  const checked = selectedStops.includes(c);
                  return (
                    <label key={c} className="flex cursor-pointer items-center gap-2 rounded px-2 py-1 text-xs hover:bg-slate-50 dark:hover:bg-slate-800">
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() =>
                          setSelectedStops((prev) => (checked ? prev.filter((x) => x !== c) : [...prev, c]))
                        }
                      />
                      {c}
                    </label>
                  );
                })}
              </div>
            </div>
            <button type="button" disabled={optimizing || selectedStops.length === 0} onClick={handleOptimize} className="nexus-btn-primary w-full text-xs">
              {optimizing && <Loader2 className="h-4 w-4 animate-spin" />}
              Optimize Sequence (km)
            </button>
          </div>

          <div className="space-y-4 lg:col-span-8">
            <div className="nexus-card overflow-hidden">
              <div className="h-[340px] w-full">
                <MapContainer center={[13.5, 77.6]} zoom={5} className="h-full w-full" scrollWheelZoom={false}>
                  <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                  <Marker position={[INDIAN_CITY_COORDS[originCity].lat, INDIAN_CITY_COORDS[originCity].lng]} icon={WH_PIN}>
                    <Popup>Origin: {originCity}</Popup>
                  </Marker>
                  {selectedStops.map((c) => (
                    <Marker key={c} position={[INDIAN_CITY_COORDS[c].lat, INDIAN_CITY_COORDS[c].lng]} icon={STOP_PIN}>
                      <Popup>Stop: {c}</Popup>
                    </Marker>
                  ))}
                  {routeResult?.geometry?.length >= 2 && (
                    <Polyline positions={routeResult.geometry} pathOptions={{ color: "#4F46E5", weight: 4 }} />
                  )}
                </MapContainer>
              </div>
            </div>

            {routeResult && (
              <div className="nexus-card space-y-2 p-5 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <StatusPill
                    label={
                      routeResult.route_mode === "live_traffic"
                        ? "Live Traffic Route"
                        : routeResult.route_mode === "road_no_traffic"
                        ? "Road Route (No Live Traffic)"
                        : "Offline Estimated Route"
                    }
                    tone={
                      routeResult.route_mode === "live_traffic"
                        ? "success"
                        : routeResult.route_mode === "road_no_traffic"
                        ? "info"
                        : "warning"
                    }
                  />
                  <span className="font-bold text-nexus-navy dark:text-white">
                    {routeResult.total_distance_km} km · ~{routeResult.estimated_duration_minutes} mins (saved {routeResult.distance_saved_km} km)
                  </span>
                </div>
                <p className="text-[11px] text-nexus-muted">
                  Recommended sequence: <strong>{originCity} → {routeResult.ordered_stops.map((s: any) => s.label).join(" → ")}</strong>
                </p>
                <p className="text-[11px] text-nexus-muted">{routeResult.note}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
