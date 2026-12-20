import { CheckCircle2, Loader2, Plus, Search, Shield, UserCheck, UserX, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { RoleBadge, StatusPill } from "@/components/StatusBadge";
import { useAuth } from "@/context/AuthContext";
import { adminService } from "@/services/adminService";
import { extractApiError } from "@/services/api";
import type { RoleCode, RoleItem, User } from "@/types/auth";
import { hasRole } from "@/utils/roles";

export function UsersPage() {
  const { user: currentUser } = useAuth();
  const isSuper = hasRole(currentUser, "super_admin");
  const [searchParams] = useSearchParams();

  const [users, setUsers] = useState<User[]>([]);
  const [roles, setRoles] = useState<RoleItem[]>([]);
  const [count, setCount] = useState(0);
  const [search, setSearch] = useState(searchParams.get("search") || "");
  const [roleFilter, setRoleFilter] = useState("");
  const [approvalFilter, setApprovalFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<{ tone: "success" | "error"; text: string } | null>(null);

  const [editingRolesUser, setEditingRolesUser] = useState<User | null>(null);
  const [selectedRoles, setSelectedRoles] = useState<RoleCode[]>([]);
  const [savingRoles, setSavingRoles] = useState(false);

  const [showCreate, setShowCreate] = useState(false);
  const [newUser, setNewUser] = useState({
    full_name: "",
    email: "",
    company_name: "NEXUS Paper Distribution",
    password: "",
    department: "",
    job_title: "",
    roles: ["employee"] as RoleCode[],
  });

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [uRes, rRes] = await Promise.all([
        adminService.listUsers({
          search: search || undefined,
          role: roleFilter || undefined,
          employee_approval_status: approvalFilter || undefined,
        }),
        adminService.listRoles(),
      ]);
      setUsers(uRes.results);
      setCount(uRes.count);
      setRoles(rRes);
    } catch (err) {
      setFeedback({ tone: "error", text: extractApiError(err) });
    } finally {
      setLoading(false);
    }
  }, [search, roleFilter, approvalFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleToggleActive = async (target: User) => {
    try {
      await adminService.updateUser(target.id, { is_active: !target.is_active });
      setFeedback({
        tone: "success",
        text: `${target.email} is now ${!target.is_active ? "active" : "deactivated"}.`,
      });
      loadData();
    } catch (err) {
      setFeedback({ tone: "error", text: extractApiError(err) });
    }
  };

  const handleApproval = async (target: User, status: "approved" | "rejected") => {
    try {
      await adminService.updateUser(target.id, { employee_approval_status: status });
      setFeedback({
        tone: "success",
        text: `Employee access request for ${target.email} ${status}.`,
      });
      loadData();
    } catch (err) {
      setFeedback({ tone: "error", text: extractApiError(err) });
    }
  };

  const handleSaveRoles = async () => {
    if (!editingRolesUser || selectedRoles.length === 0) return;
    setSavingRoles(true);
    try {
      await adminService.assignRoles(editingRolesUser.id, selectedRoles);
      setFeedback({ tone: "success", text: `Updated roles for ${editingRolesUser.email}.` });
      setEditingRolesUser(null);
      loadData();
    } catch (err) {
      setFeedback({ tone: "error", text: extractApiError(err) });
    } finally {
      setSavingRoles(false);
    }
  };

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await adminService.createUser(newUser);
      setFeedback({ tone: "success", text: `Created user ${newUser.email}.` });
      setShowCreate(false);
      setNewUser({
        full_name: "",
        email: "",
        company_name: "NEXUS Paper Distribution",
        password: "",
        department: "",
        job_title: "",
        roles: ["employee"],
      });
      loadData();
    } catch (err) {
      setFeedback({ tone: "error", text: extractApiError(err) });
    }
  };

  const assignableRoles = roles.filter(
    (r) => isSuper || (r.code !== "super_admin" && r.code !== "operations_admin")
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-xl font-extrabold tracking-tight text-nexus-navy dark:text-white">
            Users & Employee Approvals
          </h1>
          <p className="mt-0.5 text-xs text-nexus-muted">
            {count} total accounts · Manage role assignments, account status, and pending staff requests.
          </p>
        </div>
        <button type="button" onClick={() => setShowCreate(true)} className="nexus-btn-primary text-xs">
          <Plus className="h-4 w-4" />
          Add User
        </button>
      </div>

      {feedback && (
        <div
          className={`flex items-center justify-between rounded-xl border px-4 py-2.5 text-xs font-medium ${
            feedback.tone === "success"
              ? "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300"
              : "border-red-200 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-300"
          }`}
        >
          <span className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4" />
            {feedback.text}
          </span>
          <button type="button" onClick={() => setFeedback(null)}>
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Filters */}
      <div className="nexus-card flex flex-col gap-3 p-4 sm:flex-row">
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            placeholder="Search name, email, or company..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="nexus-input pl-9"
          />
        </div>
        <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)} className="nexus-input sm:w-48">
          <option value="">All Roles</option>
          {roles.map((r) => (
            <option key={r.code} value={r.code}>{r.name}</option>
          ))}
        </select>
        <select value={approvalFilter} onChange={(e) => setApprovalFilter(e.target.value)} className="nexus-input sm:w-48">
          <option value="">All Approval States</option>
          <option value="pending">Pending Approval</option>
          <option value="approved">Approved</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>

      {/* Table */}
      <div className="nexus-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50/80 text-[11px] font-semibold uppercase tracking-wider text-slate-500 dark:border-slate-800 dark:bg-slate-900/60">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Roles</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Employee Request</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading ? (
                <tr>
                  <td colSpan={5} className="py-12 text-center text-nexus-muted">
                    <Loader2 className="mx-auto mb-2 h-5 w-5 animate-spin text-nexus-indigo" />
                    Loading users...
                  </td>
                </tr>
              ) : users.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-10 text-center text-nexus-muted">No users match your filters.</td>
                </tr>
              ) : (
                users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                    <td className="px-4 py-3">
                      <div className="font-semibold text-nexus-navy dark:text-white">
                        {u.full_name}
                        {u.is_demo_account && (
                          <span className="ml-2 rounded bg-indigo-50 px-1.5 py-0.5 text-[10px] font-semibold text-nexus-indigo dark:bg-indigo-500/20">
                            DEMO
                          </span>
                        )}
                      </div>
                      <div className="text-[11px] text-nexus-muted">{u.email}</div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {u.roles.map((r) => (
                          <RoleBadge key={r} code={r} />
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <StatusPill label={u.is_active ? "Active" : "Disabled"} tone={u.is_active ? "success" : "danger"} />
                    </td>
                    <td className="px-4 py-3">
                      {u.employee_approval_status === "pending" ? (
                        <div className="flex items-center gap-1.5">
                          <StatusPill label="Pending" tone="warning" />
                          <button
                            type="button"
                            onClick={() => handleApproval(u, "approved")}
                            className="rounded-lg bg-emerald-600 px-2 py-1 text-[10px] font-semibold text-white hover:bg-emerald-700"
                          >
                            Approve
                          </button>
                          <button
                            type="button"
                            onClick={() => handleApproval(u, "rejected")}
                            className="rounded-lg bg-slate-200 px-2 py-1 text-[10px] font-semibold text-slate-700 hover:bg-slate-300 dark:bg-slate-700 dark:text-slate-200"
                          >
                            Reject
                          </button>
                        </div>
                      ) : (
                        <span className="text-[11px] capitalize text-nexus-muted">{u.employee_approval_status}</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => {
                            setEditingRolesUser(u);
                            setSelectedRoles(u.roles);
                          }}
                          className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1.5 text-[11px] font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                        >
                          <Shield className="h-3.5 w-3.5" />
                          Roles
                        </button>
                        {u.id !== currentUser?.id && (
                          <button
                            type="button"
                            onClick={() => handleToggleActive(u)}
                            title={u.is_active ? "Disable user" : "Activate user"}
                            className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
                          >
                            {u.is_active ? <UserX className="h-3.5 w-3.5" /> : <UserCheck className="h-3.5 w-3.5" />}
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Role Assignment Modal */}
      {editingRolesUser && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
          <div className="nexus-card w-full max-w-md p-6">
            <h3 className="text-base font-bold text-nexus-navy dark:text-white">Assign Roles</h3>
            <p className="mt-1 text-xs text-nexus-muted">{editingRolesUser.email} — users may hold multiple roles (e.g. Customer + Employee).</p>
            <div className="mt-4 space-y-2">
              {assignableRoles.map((role) => {
                const checked = selectedRoles.includes(role.code);
                return (
                  <label
                    key={role.code}
                    className="flex cursor-pointer items-start gap-2.5 rounded-xl border border-slate-200 p-3 hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800/60"
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() =>
                        setSelectedRoles((prev) =>
                          checked ? prev.filter((r) => r !== role.code) : [...prev, role.code]
                        )
                      }
                      className="mt-0.5 h-4 w-4 rounded border-slate-300 text-nexus-indigo"
                    />
                    <div>
                      <div className="text-xs font-semibold text-nexus-navy dark:text-white">{role.name}</div>
                      <div className="text-[11px] text-nexus-muted">{role.description}</div>
                    </div>
                  </label>
                );
              })}
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setEditingRolesUser(null)} className="nexus-btn-secondary text-xs">
                Cancel
              </button>
              <button
                type="button"
                disabled={savingRoles || selectedRoles.length === 0}
                onClick={handleSaveRoles}
                className="nexus-btn-primary text-xs"
              >
                {savingRoles && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                Save Roles
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create User Modal */}
      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm">
          <form onSubmit={handleCreateUser} className="nexus-card w-full max-w-md space-y-3 p-6">
            <h3 className="text-base font-bold text-nexus-navy dark:text-white">Create User Account</h3>
            <input
              required
              placeholder="Full Name"
              className="nexus-input"
              value={newUser.full_name}
              onChange={(e) => setNewUser({ ...newUser, full_name: e.target.value })}
            />
            <input
              required
              type="email"
              placeholder="Email Address"
              className="nexus-input"
              value={newUser.email}
              onChange={(e) => setNewUser({ ...newUser, email: e.target.value })}
            />
            <input
              required
              type="password"
              placeholder="Temporary Password (min 8 chars)"
              className="nexus-input"
              value={newUser.password}
              onChange={(e) => setNewUser({ ...newUser, password: e.target.value })}
            />
            <div className="grid grid-cols-2 gap-2">
              <input
                placeholder="Department"
                className="nexus-input"
                value={newUser.department}
                onChange={(e) => setNewUser({ ...newUser, department: e.target.value })}
              />
              <input
                placeholder="Job Title"
                className="nexus-input"
                value={newUser.job_title}
                onChange={(e) => setNewUser({ ...newUser, job_title: e.target.value })}
              />
            </div>
            <select
              className="nexus-input"
              value={newUser.roles[0]}
              onChange={(e) => setNewUser({ ...newUser, roles: [e.target.value as RoleCode] })}
            >
              {assignableRoles.map((r) => (
                <option key={r.code} value={r.code}>{r.name}</option>
              ))}
            </select>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowCreate(false)} className="nexus-btn-secondary text-xs">
                Cancel
              </button>
              <button type="submit" className="nexus-btn-primary text-xs">Create Account</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
