import { Loader2, Search } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { StatusPill } from "@/components/StatusBadge";
import { adminService } from "@/services/adminService";
import type { AuditLogItem } from "@/types/auth";

export function AuditLogsPage() {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [count, setCount] = useState(0);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);

  const loadLogs = useCallback(async () => {
    setLoading(true);
    try {
      const res = await adminService.listAuditLogs({
        search: search || undefined,
        category: category || undefined,
      });
      setLogs(res.results);
      setCount(res.count);
    } finally {
      setLoading(false);
    }
  }, [search, category]);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">Immutable Audit Logs</h1>
        <p className="mt-1 text-xs text-nexus-muted">
          {count} recorded events · Append-only security trail for authentication, role changes, and administrative actions.
        </p>
      </div>

      <div className="nexus-card flex flex-col gap-3 p-4 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            placeholder="Search action, actor email, summary..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="nexus-input pl-9"
          />
        </div>
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="nexus-input sm:w-48">
          <option value="">All Categories</option>
          <option value="auth">Authentication</option>
          <option value="user">User Management</option>
          <option value="rbac">Roles & Permissions</option>
          <option value="system">System</option>
        </select>
      </div>

      <div className="nexus-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50/80 text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-900/60">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Actor</th>
                <th className="px-4 py-3">Summary</th>
                <th className="px-4 py-3">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading ? (
                <tr>
                  <td colSpan={6} className="py-12 text-center text-nexus-muted">
                    <Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />
                    Loading audit logs...
                  </td>
                </tr>
              ) : logs.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-10 text-center text-nexus-muted">No matching audit events found.</td>
                </tr>
              ) : (
                logs.map((log) => (
                  <tr key={log.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="whitespace-nowrap px-4 py-3 font-mono text-[11px] text-nexus-muted">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 font-mono text-[11px] font-semibold text-nexus-navy dark:text-indigo-300">
                      {log.action}
                    </td>
                    <td className="px-4 py-3">
                      <StatusPill
                        label={log.category}
                        tone={log.category === "rbac" ? "warning" : log.category === "auth" ? "info" : "neutral"}
                      />
                    </td>
                    <td className="px-4 py-3 text-slate-700 dark:text-slate-300">{log.actor_email || "anonymous"}</td>
                    <td className="max-w-xs truncate px-4 py-3 text-nexus-muted">{log.summary}</td>
                    <td className="whitespace-nowrap px-4 py-3 font-mono text-[11px] text-slate-400">
                      {log.ip_address || "—"}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
