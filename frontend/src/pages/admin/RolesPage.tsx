import { Loader2, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";

import { RoleBadge } from "@/components/StatusBadge";
import { adminService } from "@/services/adminService";
import type { RoleItem } from "@/types/auth";

export function RolesPage() {
  const [roles, setRoles] = useState<RoleItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminService
      .listRoles()
      .then(setRoles)
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="flex items-center justify-center py-16 text-xs text-nexus-muted">
        <Loader2 className="mr-2 h-5 w-5 animate-spin text-nexus-indigo" />
        Loading RBAC matrix...
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">Roles & RBAC Matrix</h1>
        <p className="mt-1 text-xs text-nexus-muted">
          7 core system roles with server-side enforced granular permissions across every API endpoint.
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        {roles.map((role) => (
          <div key={role.id} className="nexus-card flex flex-col p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-nexus-indigo" />
                  <h2 className="text-sm font-bold text-nexus-navy dark:text-white">{role.name}</h2>
                </div>
                <p className="mt-1 text-xs text-nexus-muted">{role.description}</p>
              </div>
              <div className="flex flex-col items-end gap-1.5">
                <RoleBadge code={role.code} />
                <span className="text-[11px] font-semibold text-nexus-muted">{role.user_count} user(s)</span>
              </div>
            </div>
            <div className="mt-4 flex flex-wrap gap-1 border-t border-slate-100 pt-3 dark:border-slate-800">
              {role.permissions.map((perm) => (
                <span
                  key={perm.codename}
                  title={perm.description}
                  className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[10px] text-slate-600 dark:bg-slate-800 dark:text-slate-300"
                >
                  {perm.codename}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
