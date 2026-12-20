import {
  Activity,
  Boxes,
  CheckCircle2,
  Clock,
  Handshake,
  IndianRupee,
  MailWarning,
  ShieldCheck,
  Sparkles,
  Truck,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { RoleBadge, StatusPill } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { adminService } from "@/services/adminService";
import { nexusService } from "@/services/nexusService";
import type { HealthStatus, PlatformSummary } from "@/types/auth";
import { getPrimaryRoleLabel, isAdmin, isStaff } from "@/utils/roles";

export function DashboardPage() {
  const { user } = useAuth();
  const userIsAdmin = isAdmin(user);
  const userIsStaff = isStaff(user);

  const [summary, setSummary] = useState<PlatformSummary | null>(null);
  const [ops, setOps] = useState<any>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      setLoading(true);
      setError(null);
      try {
        const healthData = await adminService.getHealth();
        if (active) setHealth(healthData);
        if (userIsStaff) {
          const opsData = await nexusService.getAnalyticsOverview();
          if (active) setOps(opsData);
        }
        if (userIsAdmin) {
          const sumData = await adminService.getPlatformSummary();
          if (active) setSummary(sumData);
        }
      } catch {
        if (active) setError("Could not load live operational telemetry from the backend API.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [userIsAdmin, userIsStaff]);

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="nexus-card flex flex-col justify-between gap-4 p-6 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white sm:text-2xl">
              Welcome back, {user?.full_name}
            </h1>
            {user?.is_demo_account && <StatusPill label="Demo Account (India)" tone="info" />}
          </div>
          <p className="mt-1 text-sm text-nexus-muted dark:text-slate-400">
            {getPrimaryRoleLabel(user)} workspace · India (INR · +91 · Asia/Kolkata IST) · All metrics live from database.
          </p>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {user?.roles.map((r) => (
              <RoleBadge key={r} code={r} />
            ))}
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {health && (
            <StatusPill
              label={`API ${health.status === "ok" ? "Healthy" : "Degraded"} · ${health.database.engine}`}
              tone={health.status === "ok" ? "success" : "danger"}
            />
          )}
          {userIsStaff ? (
            <Link to="/control-tower" className="nexus-btn-primary text-xs">
              <Sparkles className="h-3.5 w-3.5" /> AI Control Tower
            </Link>
          ) : (
            <Link to="/catalog" className="nexus-btn-primary text-xs">
              Browse INR Catalogue
            </Link>
          )}
        </div>
      </div>

      {user && !user.is_email_verified && (
        <div className="flex flex-col justify-between gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2.5">
            <MailWarning className="h-4 w-4 shrink-0" />
            <span>Your email address has not been verified yet.</span>
          </div>
          <Link to="/profile" className="font-semibold underline">Verify now →</Link>
        </div>
      )}

      {user?.employee_approval_status === "pending" && (
        <div className="flex items-center gap-2.5 rounded-2xl border border-indigo-200 bg-indigo-50 p-4 text-xs text-indigo-800 dark:border-indigo-500/30 dark:bg-indigo-500/10 dark:text-indigo-200">
          <Clock className="h-4 w-4 shrink-0" />
          <span>Your request for <strong>Employee access</strong> is pending administrator review.</span>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700">{error}</div>
      )}

      {/* LIVE OPERATIONAL KPIS (Staff & Admin) */}
      {userIsStaff && ops && (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="Total Order Revenue"
            value={loading ? "—" : ops.orders.revenue_display}
            subtitle={`${ops.orders.total} orders · Avg ${ops.orders.avg_order_value_display}`}
            icon={IndianRupee}
            accent="text-nexus-indigo bg-indigo-50 dark:bg-indigo-500/15"
          />
          <StatCard
            title="Active / Delayed Shipments"
            value={loading ? "—" : `${ops.shipments.active} / ${ops.shipments.delayed}`}
            subtitle={`${ops.shipments.delivered} delivered · ${ops.shipments.total} total`}
            icon={Truck}
            accent="text-nexus-cyan bg-cyan-50 dark:bg-cyan-500/15"
          />
          <StatCard
            title="Inventory Health"
            value={loading ? "—" : ops.inventory.valuation_display}
            subtitle={`${ops.inventory.total_units} units · ${ops.inventory.low_stock_count} low-stock alerts`}
            icon={Boxes}
            accent="text-nexus-warning bg-amber-50 dark:bg-amber-500/15"
          />
          <StatCard
            title="Avg Supplier Reliability"
            value={loading ? "—" : ops.suppliers.avg_reliability_score !== null ? `${ops.suppliers.avg_reliability_score} / 100` : "Unrated"}
            subtitle={`${ops.suppliers.active_count} active suppliers · POs ${ops.suppliers.procurement_spend_display}`}
            icon={Handshake}
            accent="text-nexus-success bg-emerald-50 dark:bg-emerald-500/15"
          />
        </div>
      )}

      {/* ADMIN RBAC + AUDIT ROW */}
      {userIsAdmin && summary && (
        <div className="grid gap-5 lg:grid-cols-12">
          <div className="nexus-card p-5 lg:col-span-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Platform Accounts ({summary.users.total})</h2>
              <Link to="/admin/users" className="text-xs font-semibold text-nexus-indigo hover:underline">Manage →</Link>
            </div>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900">
                <div className="text-nexus-muted">Customers</div>
                <div className="mt-1 text-lg font-extrabold">{summary.users.customers}</div>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900">
                <div className="text-nexus-muted">Staff & Admins</div>
                <div className="mt-1 text-lg font-extrabold">{summary.users.staff_and_admins}</div>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900">
                <div className="text-nexus-muted">Pending Approvals</div>
                <div className="mt-1 text-lg font-extrabold text-amber-600">{summary.users.pending_employee_approvals}</div>
              </div>
              <div className="rounded-xl bg-slate-50 p-3 dark:bg-slate-900">
                <div className="text-nexus-muted">Audit Events</div>
                <div className="mt-1 text-lg font-extrabold text-nexus-indigo">{summary.audit.total_events}</div>
              </div>
            </div>
          </div>

          <div className="nexus-card p-5 lg:col-span-7">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Recent Immutable Audit Activity</h2>
              <Link to="/admin/audit-logs" className="text-xs font-semibold text-nexus-indigo hover:underline">Full Log →</Link>
            </div>
            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {summary.audit.recent_events.slice(0, 6).map((ev) => (
                <div key={ev.id} className="flex items-start justify-between gap-3 py-2 text-xs">
                  <div className="min-w-0">
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-semibold dark:bg-slate-800">
                      {ev.action}
                    </span>
                    <span className="ml-2 text-nexus-muted">{ev.summary}</span>
                  </div>
                  <span className="shrink-0 text-[10px] text-slate-400">{ev.actor_email || "anon"}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* CUSTOMER SIMPLE VIEW */}
      {!userIsStaff && (
        <div className="grid gap-4 sm:grid-cols-3">
          <StatCard title="Account Status" value={user?.is_active ? "Active" : "Inactive"} subtitle={user?.is_email_verified ? "Verified" : "Unverified"} icon={CheckCircle2} accent="text-nexus-success bg-emerald-50" />
          <StatCard title="Quick Action" value="My Orders" subtitle="View timeline & GST totals in INR" icon={Activity} accent="text-nexus-indigo bg-indigo-50" />
          <StatCard title="Role Access" value={user?.roles.length || 1} subtitle="Isolated customer workspace" icon={ShieldCheck} accent="text-nexus-cyan bg-cyan-50" />
        </div>
      )}

      {/* CHECKPOINT MODULE SHORTCUTS */}
      <div className="nexus-card p-5">
        <h2 className="text-sm font-bold text-nexus-navy dark:text-white">All Integrated NEXUS Modules (Live)</h2>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { title: "Checkpoint 1 · Shipment Tracker", desc: "India corridors, map & tracking IDs", to: "/shipments", icon: Truck },
            { title: "Checkpoint 2 · Inventory Predictor", desc: "Immutable ledger & Scikit-learn forecasts", to: userIsStaff ? "/inventory" : "/catalog", icon: Boxes },
            { title: "Checkpoint 3 · Supplier Scorecard", desc: "Weighted ratings & PO receiving", to: userIsStaff ? "/suppliers" : "/orders", icon: Handshake },
            { title: "Checkpoint 4 · AI Control Tower", desc: "OSRM routes, delay ML & insights", to: userIsStaff ? "/control-tower" : "/support", icon: Users },
          ].map((c) => {
            const Icon = c.icon;
            return (
              <Link
                key={c.title}
                to={c.to}
                className="group rounded-xl border border-slate-200 p-4 transition hover:border-nexus-indigo hover:bg-indigo-50/30 dark:border-slate-800 dark:hover:bg-indigo-500/10"
              >
                <div className="flex items-center justify-between">
                  <Icon className="h-4 w-4 text-nexus-indigo" />
                  <StatusPill label="Live" tone="success" />
                </div>
                <p className="mt-2.5 text-xs font-bold text-nexus-navy dark:text-white">{c.title}</p>
                <p className="mt-0.5 text-[11px] text-nexus-muted">{c.desc}</p>
              </Link>
            );
          })}
        </div>
      </div>
    </div>
  );
}

function StatCard({
  title,
  value,
  subtitle,
  icon: Icon,
  accent,
}: {
  title: string;
  value: string | number;
  subtitle: string;
  icon: React.ComponentType<{ className?: string }>;
  accent: string;
}) {
  return (
    <div className="nexus-card p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium text-nexus-muted dark:text-slate-400">{title}</p>
          <p className="mt-1.5 text-2xl font-extrabold tracking-tight text-nexus-navy dark:text-white">{value}</p>
          <p className="mt-1 text-[11px] text-nexus-muted dark:text-slate-400">{subtitle}</p>
        </div>
        <div className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${accent}`}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
    </div>
  );
}
