import {
  Activity,
  CheckCircle2,
  Clock,
  Database,
  MailWarning,
  ShieldCheck,
  UserCheck,
  Users,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { RoleBadge, StatusPill } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { adminService } from "@/services/adminService";
import type { HealthStatus, PlatformSummary } from "@/types/auth";
import { getPrimaryRoleLabel, isAdmin } from "@/utils/roles";

export function DashboardPage() {
  const { user } = useAuth();
  const userIsAdmin = isAdmin(user);

  const [summary, setSummary] = useState<PlatformSummary | null>(null);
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
        if (userIsAdmin) {
          const sumData = await adminService.getPlatformSummary();
          if (active) setSummary(sumData);
        }
      } catch {
        if (active) setError("Could not load live system telemetry from the backend API.");
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [userIsAdmin]);

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="nexus-card flex flex-col justify-between gap-4 p-6 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white sm:text-2xl">
              Welcome back, {user?.full_name}
            </h1>
            {user?.is_demo_account && <StatusPill label="Demo Account" tone="info" />}
          </div>
          <p className="mt-1 text-sm text-nexus-muted dark:text-slate-400">
            {getPrimaryRoleLabel(user)} workspace · Phase 1 Identity, RBAC & Audit Foundation is live.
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
          <Link to="/profile" className="nexus-btn-secondary text-xs">
            Manage Profile
          </Link>
        </div>
      </div>

      {/* Email Verification / Pending Approval Alerts */}
      {user && !user.is_email_verified && (
        <div className="flex flex-col justify-between gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200 sm:flex-row sm:items-center">
          <div className="flex items-center gap-2.5">
            <MailWarning className="h-4 w-4 shrink-0" />
            <span>Your email address has not been verified yet. Verify it in your profile to secure your account.</span>
          </div>
          <Link to="/profile" className="font-semibold underline">
            Verify now →
          </Link>
        </div>
      )}

      {user?.employee_approval_status === "pending" && (
        <div className="flex items-center gap-2.5 rounded-2xl border border-indigo-200 bg-indigo-50 p-4 text-xs text-indigo-800 dark:border-indigo-500/30 dark:bg-indigo-500/10 dark:text-indigo-200">
          <Clock className="h-4 w-4 shrink-0" />
          <span>
            Your request for <strong>Employee access</strong> is pending administrator review. You currently have full
            Customer access.
          </span>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-xs text-red-700 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-300">
          {error}
        </div>
      )}

      {/* Admin Live Database Metrics */}
      {userIsAdmin && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              title="Total Registered Users"
              value={loading ? "—" : summary?.users.total ?? 0}
              subtitle={`${summary?.users.active ?? 0} active · ${summary?.users.demo_accounts ?? 0} demo`}
              icon={Users}
              accent="text-nexus-indigo bg-indigo-50 dark:bg-indigo-500/15"
            />
            <StatCard
              title="Customers & Staff"
              value={loading ? "—" : `${summary?.users.customers ?? 0} / ${summary?.users.staff_and_admins ?? 0}`}
              subtitle="Customers / Staff & Admins"
              icon={UserCheck}
              accent="text-nexus-cyan bg-cyan-50 dark:bg-cyan-500/15"
            />
            <StatCard
              title="Pending Approvals"
              value={loading ? "—" : summary?.users.pending_employee_approvals ?? 0}
              subtitle="Employee access requests"
              icon={Clock}
              accent="text-nexus-warning bg-amber-50 dark:bg-amber-500/15"
            />
            <StatCard
              title="Audit Log Events"
              value={loading ? "—" : summary?.audit.total_events ?? 0}
              subtitle={`${summary?.roles.total ?? 0} roles · ${summary?.roles.permissions_total ?? 0} permissions`}
              icon={Activity}
              accent="text-nexus-success bg-emerald-50 dark:bg-emerald-500/15"
            />
          </div>

          <div className="grid gap-5 lg:grid-cols-12">
            {/* Role Distribution */}
            <div className="nexus-card p-5 lg:col-span-5">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Role Distribution (Live DB)</h2>
                <Link to="/admin/roles" className="text-xs font-semibold text-nexus-indigo hover:underline">
                  View RBAC →
                </Link>
              </div>
              <div className="space-y-3">
                {(summary?.roles.breakdown || []).map((item) => {
                  const pct = summary?.users.total
                    ? Math.round((item.user_count / Math.max(summary.users.total, 1)) * 100)
                    : 0;
                  return (
                    <div key={item.code}>
                      <div className="mb-1 flex items-center justify-between text-xs">
                        <span className="font-medium text-slate-700 dark:text-slate-300">{item.name}</span>
                        <span className="font-semibold text-nexus-navy dark:text-white">{item.user_count}</span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100 dark:bg-slate-800">
                        <div
                          className="h-full rounded-full bg-gradient-to-r from-nexus-indigo to-nexus-cyan transition-all"
                          style={{ width: `${Math.max(pct, item.user_count > 0 ? 6 : 0)}%` }}
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Recent Audit Activity */}
            <div className="nexus-card p-5 lg:col-span-7">
              <div className="mb-4 flex items-center justify-between">
                <h2 className="text-sm font-bold text-nexus-navy dark:text-white">Recent Immutable Audit Activity</h2>
                <Link to="/admin/audit-logs" className="text-xs font-semibold text-nexus-indigo hover:underline">
                  Full Log →
                </Link>
              </div>
              {summary?.audit.recent_events.length ? (
                <div className="divide-y divide-slate-100 dark:divide-slate-800">
                  {summary.audit.recent_events.map((ev) => (
                    <div key={ev.id} className="flex items-start justify-between gap-3 py-2.5 text-xs">
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                            {ev.action}
                          </span>
                          <span className="truncate font-medium text-slate-700 dark:text-slate-200">
                            {ev.actor_email || "anonymous"}
                          </span>
                        </div>
                        <p className="mt-0.5 truncate text-[11px] text-nexus-muted">{ev.summary}</p>
                      </div>
                      <span className="shrink-0 text-[10px] text-slate-400">
                        {new Date(ev.created_at).toLocaleString()}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="py-6 text-center text-xs text-nexus-muted">No audit activity recorded yet.</p>
              )}
            </div>
          </div>
        </>
      )}

      {/* Non-admin Account Summary */}
      {!userIsAdmin && (
        <div className="grid gap-4 sm:grid-cols-3">
          <StatCard
            title="Account Status"
            value={user?.is_active ? "Active" : "Inactive"}
            subtitle={user?.is_email_verified ? "Email verified" : "Email pending verification"}
            icon={CheckCircle2}
            accent="text-nexus-success bg-emerald-50 dark:bg-emerald-500/15"
          />
          <StatCard
            title="Granted Permissions"
            value={user?.permissions.length ?? 0}
            subtitle={`Across ${user?.roles.length ?? 0} assigned role(s)`}
            icon={ShieldCheck}
            accent="text-nexus-indigo bg-indigo-50 dark:bg-indigo-500/15"
          />
          <StatCard
            title="Database Engine"
            value={health?.database.connected ? "Online" : "Checking"}
            subtitle={health?.database.engine || "Connecting..."}
            icon={Database}
            accent="text-nexus-cyan bg-cyan-50 dark:bg-cyan-500/15"
          />
        </div>
      )}

      {/* Honest Delivery Roadmap Card */}
      <div className="nexus-card p-5">
        <h2 className="text-sm font-bold text-nexus-navy dark:text-white">NEXUS Checkpoint Delivery Status</h2>
        <p className="mt-1 text-xs text-nexus-muted dark:text-slate-400">
          Operational KPIs (orders, shipments, inventory, supplier scorecards) will appear here as soon as their
          backing modules and database tables are implemented — zero hardcoded statistics.
        </p>
        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            { phase: "Phase 1", title: "Auth, RBAC & Audit", status: "Completed", tone: "success" as const },
            { phase: "Phase 2–3", title: "Orders & Shipment Tracker (C1)", status: "Next Up", tone: "info" as const },
            { phase: "Phase 4", title: "Inventory Predictor (C2)", status: "Planned", tone: "neutral" as const },
            { phase: "Phase 5–6", title: "Suppliers (C3) & Optimizer (C4)", status: "Planned", tone: "neutral" as const },
          ].map((item) => (
            <div key={item.phase} className="rounded-xl border border-slate-200 p-3.5 dark:border-slate-800">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-bold uppercase tracking-wider text-nexus-muted">{item.phase}</span>
                <StatusPill label={item.status} tone={item.tone} />
              </div>
              <p className="mt-2 text-xs font-semibold text-nexus-navy dark:text-white">{item.title}</p>
            </div>
          ))}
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
