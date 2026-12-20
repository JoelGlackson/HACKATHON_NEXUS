import {
  Activity,
  Bell,
  Boxes,
  ChevronLeft,
  ChevronRight,
  FileText,
  Handshake,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Route,
  Search,
  ShieldCheck,
  ShoppingCart,
  Sparkles,
  Sun,
  Truck,
  User as UserIcon,
  Users,
  Warehouse,
  X,
} from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import { NexusLogo } from "@/components/NexusLogo";
import { useAuth } from "@/context/AuthContext";
import { useTheme } from "@/context/ThemeContext";
import { nexusService } from "@/services/nexusService";
import type { RoleCode } from "@/types/auth";
import { getInitials, getPrimaryRoleLabel, hasRole } from "@/utils/roles";

interface NavItem {
  label: string;
  to: string;
  icon: React.ComponentType<{ className?: string }>;
  roles?: RoleCode[];
  phaseTag?: string;
}

const NAV_ITEMS: NavItem[] = [
  { label: "Dashboard", to: "/dashboard", icon: LayoutDashboard },
  { label: "AI Control Tower", to: "/control-tower", icon: Sparkles, roles: ["super_admin", "operations_admin", "warehouse_manager", "logistics_manager", "procurement_manager", "employee"] },
  { label: "Catalogue", to: "/catalog", icon: Boxes },
  { label: "Orders", to: "/orders", icon: ShoppingCart },
  { label: "Shipments & Map", to: "/shipments", icon: Truck },
  { label: "Raw Materials Inv.", to: "/inventory", icon: Boxes, roles: ["super_admin", "operations_admin", "warehouse_manager", "logistics_manager", "procurement_manager", "employee"] },
  { label: "Suppliers", to: "/suppliers", icon: Handshake, roles: ["super_admin", "operations_admin", "procurement_manager", "warehouse_manager"] },
  { label: "Warehouses", to: "/warehouses", icon: Warehouse, roles: ["super_admin", "operations_admin", "warehouse_manager", "logistics_manager", "procurement_manager", "employee"] },
  { label: "Route Optimizer", to: "/routes", icon: Route, roles: ["super_admin", "operations_admin", "logistics_manager", "employee"] },
  { label: "Analytics & Reports", to: "/analytics", icon: Activity, roles: ["super_admin", "operations_admin", "warehouse_manager", "logistics_manager", "procurement_manager", "employee"] },
  { label: "Users & Approvals", to: "/admin/users", icon: Users, roles: ["super_admin", "operations_admin"] },
  { label: "Roles & RBAC", to: "/admin/roles", icon: ShieldCheck, roles: ["super_admin", "operations_admin"] },
  { label: "Audit Logs", to: "/admin/audit-logs", icon: FileText, roles: ["super_admin", "operations_admin"] },
  { label: "Notifications", to: "/notifications", icon: Bell },
  { label: "API Docs", to: "/roadmap/api-docs", icon: FileText, roles: ["super_admin", "operations_admin"] },
  { label: "My Profile", to: "/profile", icon: UserIcon },
];

const BREADCRUMB_MAP: Record<string, string> = {
  dashboard: "Dashboard",
  "control-tower": "AI Control Tower",
  catalog: "INR Product Catalogue",
  orders: "Orders",
  support: "Support Tickets",
  shipments: "Shipment Tracker",
  inventory: "Inventory & AI Forecast",
  suppliers: "Suppliers & Scorecards",
  procurement: "Procurement (PO)",
  warehouses: "Smart Warehouses",
  routes: "Route Optimizer",
  analytics: "Analytics & Reports",
  notifications: "Notifications",
  admin: "Administration",
  users: "Users & Approvals",
  roles: "Roles & RBAC",
  "audit-logs": "Audit Logs",
  profile: "My Profile",
  "api-docs": "API Documentation",
};

export function AppShell() {
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [unreadCount, setUnreadCount] = useState(0);
  const { user, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    nexusService
      .getUnreadCount()
      .then((res) => setUnreadCount(res.unread))
      .catch(() => {});
  }, [location.pathname]);

  const visibleNav = useMemo(
    () => NAV_ITEMS.filter((item) => !item.roles || hasRole(user, ...item.roles)),
    [user]
  );

  const breadcrumbs = useMemo(() => {
    const parts = location.pathname.split("/").filter(Boolean);
    return parts.map((p) => BREADCRUMB_MAP[p] || p);
  }, [location.pathname]);

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const renderNavContent = (onNavigate?: () => void) => (
    <div className="flex h-full flex-col">
      <div className={`flex h-16 items-center border-b border-slate-200/80 px-4 dark:border-slate-800 ${collapsed ? "justify-center" : "justify-between"}`}>
        <Link to="/dashboard" onClick={onNavigate}>
          <NexusLogo compact={collapsed} />
        </Link>
        {!collapsed && (
          <button
            type="button"
            onClick={() => setCollapsed(true)}
            className="hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 lg:inline-flex"
            aria-label="Collapse sidebar"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
        )}
      </div>

      {collapsed && (
        <button
          type="button"
          onClick={() => setCollapsed(false)}
          className="mx-auto mt-3 hidden rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-600 dark:hover:bg-slate-800 lg:inline-flex"
          aria-label="Expand sidebar"
        >
          <ChevronRight className="h-4 w-4" />
        </button>
      )}

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {visibleNav.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={onNavigate}
              title={collapsed ? item.label : undefined}
              className={({ isActive }) =>
                `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] font-medium transition ${
                  isActive
                    ? "bg-nexus-indigo text-white shadow-sm shadow-indigo-500/20"
                    : "text-slate-600 hover:bg-slate-100 hover:text-nexus-navy dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-white"
                } ${collapsed ? "justify-center px-2" : ""}`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed && (
                <>
                  <span className="flex-1 truncate">{item.label}</span>
                  {item.phaseTag && (
                    <span className="rounded bg-slate-200/80 px-1.5 py-0.5 text-[10px] font-bold text-slate-600 group-[.active]:bg-white/20 group-[.active]:text-white dark:bg-slate-800 dark:text-slate-400">
                      {item.phaseTag}
                    </span>
                  )}
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      <div className="border-t border-slate-200/80 p-3 dark:border-slate-800">
        {!collapsed && user && (
          <div className="mb-2 rounded-xl bg-slate-50 px-3 py-2.5 dark:bg-slate-900">
            <p className="truncate text-xs font-semibold text-nexus-navy dark:text-white">{user.full_name}</p>
            <p className="truncate text-[11px] text-nexus-muted dark:text-slate-400">{getPrimaryRoleLabel(user)}</p>
          </div>
        )}
        <button
          type="button"
          onClick={handleLogout}
          className={`flex w-full items-center gap-2.5 rounded-xl px-3 py-2 text-[13px] font-medium text-red-600 transition hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-500/10 ${
            collapsed ? "justify-center" : ""
          }`}
        >
          <LogOut className="h-4 w-4 shrink-0" />
          {!collapsed && <span>Sign Out</span>}
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-nexus-bg dark:bg-[#070C1A]">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden shrink-0 border-r border-slate-200/80 bg-white transition-all duration-200 dark:border-slate-800 dark:bg-[#0B1120] lg:block ${
          collapsed ? "w-[76px]" : "w-[258px]"
        }`}
      >
        <div className="sticky top-0 h-screen">{renderNavContent()}</div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-950/50 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 w-64 bg-white dark:bg-[#0B1120]">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              <X className="h-5 w-5" />
            </button>
            {renderNavContent(() => setMobileOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200/80 bg-white/85 px-4 backdrop-blur-md dark:border-slate-800 dark:bg-[#0B1120]/85 sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden items-center gap-2 text-xs font-medium text-nexus-muted sm:flex">
              <span className="text-nexus-navy dark:text-slate-200">NEXUS</span>
              {breadcrumbs.map((crumb, idx) => (
                <span key={idx} className="flex items-center gap-2">
                  <span>/</span>
                  <span className={idx === breadcrumbs.length - 1 ? "font-semibold text-nexus-navy dark:text-white" : ""}>
                    {crumb}
                  </span>
                </span>
              ))}
            </div>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <div className="relative hidden md:block">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && searchQuery.trim() && hasRole(user, "super_admin", "operations_admin")) {
                    navigate(`/admin/users?search=${encodeURIComponent(searchQuery.trim())}`);
                  }
                }}
                placeholder="Search users, modules..."
                className="w-56 rounded-xl border border-slate-200 bg-slate-50 py-1.5 pl-9 pr-3 text-xs text-slate-800 placeholder:text-slate-400 focus:border-nexus-indigo focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              />
            </div>

            <button
              type="button"
              onClick={toggleTheme}
              className="rounded-xl border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              aria-label="Toggle color theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
            </button>

            <button
              type="button"
              onClick={() => navigate("/notifications")}
              className="relative rounded-xl border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-nexus-danger px-1 text-[9px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </button>

            {user && (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setMenuOpen((v) => !v)}
                  className="flex items-center gap-2 rounded-xl border border-slate-200 p-1 pr-2.5 transition hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
                >
                  <div
                    className="flex h-7 w-7 items-center justify-center rounded-lg text-[11px] font-bold text-white"
                    style={{ backgroundColor: user.avatar_color || "#4F46E5" }}
                  >
                    {getInitials(user.full_name)}
                  </div>
                  <span className="hidden max-w-[110px] truncate text-xs font-semibold text-nexus-navy dark:text-white sm:block">
                    {user.full_name.split(" ")[0]}
                  </span>
                </button>
                {menuOpen && (
                  <>
                    <div className="fixed inset-0 z-10" onClick={() => setMenuOpen(false)} />
                    <div className="absolute right-0 z-20 mt-2 w-56 rounded-xl border border-slate-200 bg-white p-1.5 shadow-elevated dark:border-slate-700 dark:bg-slate-900">
                      <div className="border-b border-slate-100 px-3 py-2 dark:border-slate-800">
                        <p className="truncate text-xs font-semibold text-nexus-navy dark:text-white">{user.full_name}</p>
                        <p className="truncate text-[11px] text-nexus-muted">{user.email}</p>
                      </div>
                      <Link
                        to="/profile"
                        onClick={() => setMenuOpen(false)}
                        className="mt-1 flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800"
                      >
                        <UserIcon className="h-3.5 w-3.5" />
                        Profile & Security
                      </Link>
                      <button
                        type="button"
                        onClick={handleLogout}
                        className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-red-600 hover:bg-red-50 dark:text-red-400 dark:hover:bg-red-500/10"
                      >
                        <LogOut className="h-3.5 w-3.5" />
                        Sign Out
                      </button>
                    </div>
                  </>
                )}
              </div>
            )}
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1400px] flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
