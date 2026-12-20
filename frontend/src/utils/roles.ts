import type { RoleCode, User } from "@/types/auth";

export const ROLE_LABELS: Record<RoleCode, string> = {
  super_admin: "Super Admin",
  operations_admin: "Operations Admin",
  warehouse_manager: "Warehouse Manager",
  logistics_manager: "Logistics Manager",
  procurement_manager: "Procurement Manager",
  employee: "Employee",
  customer: "Customer",
};

export const ROLE_BADGE_CLASSES: Record<RoleCode, string> = {
  super_admin: "bg-indigo-100 text-indigo-700 dark:bg-indigo-500/20 dark:text-indigo-300",
  operations_admin: "bg-violet-100 text-violet-700 dark:bg-violet-500/20 dark:text-violet-300",
  warehouse_manager: "bg-cyan-100 text-cyan-800 dark:bg-cyan-500/20 dark:text-cyan-300",
  logistics_manager: "bg-blue-100 text-blue-700 dark:bg-blue-500/20 dark:text-blue-300",
  procurement_manager: "bg-amber-100 text-amber-800 dark:bg-amber-500/20 dark:text-amber-300",
  employee: "bg-slate-100 text-slate-700 dark:bg-slate-700/70 dark:text-slate-200",
  customer: "bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300",
};

export function hasRole(user: User | null, ...roles: RoleCode[]): boolean {
  if (!user) return false;
  return roles.some((r) => user.roles.includes(r));
}

export function isAdmin(user: User | null): boolean {
  return hasRole(user, "super_admin", "operations_admin");
}

export function isStaff(user: User | null): boolean {
  return hasRole(
    user,
    "super_admin",
    "operations_admin",
    "warehouse_manager",
    "logistics_manager",
    "procurement_manager",
    "employee"
  );
}

export function getPrimaryRoleLabel(user: User | null): string {
  if (!user || user.roles.length === 0) return "Member";
  const priority: RoleCode[] = [
    "super_admin",
    "operations_admin",
    "warehouse_manager",
    "logistics_manager",
    "procurement_manager",
    "employee",
    "customer",
  ];
  const matched = priority.find((r) => user.roles.includes(r));
  return matched ? ROLE_LABELS[matched] : user.roles[0];
}

export function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return "NX";
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}
