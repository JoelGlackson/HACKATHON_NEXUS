import { lazy, Suspense } from "react";
import { Loader2 } from "lucide-react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { ProtectedRoute } from "@/components/ProtectedRoute";
import { AuthProvider } from "@/context/AuthContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { AppShell } from "@/layouts/AppShell";
import { AuthPage } from "@/pages/AuthPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { RoadmapModulePage } from "@/pages/RoadmapModulePage";

// Route-level code splitting for heavy map/chart modules
const CatalogAndOrdersPage = lazy(() => import("@/pages/CatalogAndOrdersPage").then((m) => ({ default: m.CatalogAndOrdersPage })));
const ShipmentsPage = lazy(() => import("@/pages/ShipmentsPage").then((m) => ({ default: m.ShipmentsPage })));
const InventoryPage = lazy(() => import("@/pages/InventoryPage").then((m) => ({ default: m.InventoryPage })));
const SuppliersProcurementPage = lazy(() => import("@/pages/SuppliersProcurementPage").then((m) => ({ default: m.SuppliersProcurementPage })));
const ControlTowerPage = lazy(() => import("@/pages/ControlTowerPage").then((m) => ({ default: m.ControlTowerPage })));
const AnalyticsReportsPage = lazy(() => import("@/pages/AnalyticsReportsPage").then((m) => ({ default: m.AnalyticsReportsPage })));
const NotificationsPage = lazy(() => import("@/pages/NotificationsPage").then((m) => ({ default: m.NotificationsPage })));
const UsersPage = lazy(() => import("@/pages/admin/UsersPage").then((m) => ({ default: m.UsersPage })));
const RolesPage = lazy(() => import("@/pages/admin/RolesPage").then((m) => ({ default: m.RolesPage })));
const AuditLogsPage = lazy(() => import("@/pages/admin/AuditLogsPage").then((m) => ({ default: m.AuditLogsPage })));

const PageLoader = () => (
  <div className="flex items-center justify-center py-20 text-xs text-nexus-muted">
    <Loader2 className="mr-2 h-5 w-5 animate-spin text-nexus-indigo" />
    Loading module...
  </div>
);

const STAFF_ROLES = [
  "super_admin",
  "operations_admin",
  "warehouse_manager",
  "logistics_manager",
  "procurement_manager",
  "employee",
] as const;

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<PageLoader />}>
            <Routes>
              {/* Public Authentication Routes */}
              <Route path="/login" element={<AuthPage initialMode="login" />} />
              <Route path="/register" element={<AuthPage initialMode="register" />} />
              <Route path="/forgot-password" element={<AuthPage initialMode="forgot" />} />
              <Route path="/reset-password" element={<AuthPage initialMode="reset" />} />
              <Route path="/verify-email" element={<AuthPage initialMode="verify" />} />

              {/* Authenticated Workspace Routes */}
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <AppShell />
                  </ProtectedRoute>
                }
              >
                <Route index element={<Navigate to="/dashboard" replace />} />
                <Route path="dashboard" element={<DashboardPage />} />
                <Route path="profile" element={<ProfilePage />} />
                <Route path="notifications" element={<NotificationsPage />} />

                {/* Customer + Staff Shared Modules */}
                <Route path="catalog" element={<CatalogAndOrdersPage defaultTab="catalog" />} />
                <Route path="orders" element={<CatalogAndOrdersPage defaultTab="orders" />} />
                <Route path="support" element={<CatalogAndOrdersPage defaultTab="tickets" />} />
                <Route path="shipments" element={<ShipmentsPage />} />

                {/* Staff / Management Operational Modules */}
                <Route
                  path="inventory"
                  element={
                    <ProtectedRoute allowedRoles={[...STAFF_ROLES]}>
                      <InventoryPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="suppliers"
                  element={
                    <ProtectedRoute allowedRoles={["super_admin", "operations_admin", "procurement_manager", "warehouse_manager"]}>
                      <SuppliersProcurementPage defaultTab="scorecards" />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="procurement"
                  element={
                    <ProtectedRoute allowedRoles={["super_admin", "operations_admin", "procurement_manager", "warehouse_manager"]}>
                      <SuppliersProcurementPage defaultTab="pos" />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="warehouses"
                  element={
                    <ProtectedRoute allowedRoles={[...STAFF_ROLES]}>
                      <ControlTowerPage defaultTab="warehouses" />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="routes"
                  element={
                    <ProtectedRoute allowedRoles={["super_admin", "operations_admin", "logistics_manager", "employee"]}>
                      <ControlTowerPage defaultTab="routes" />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="control-tower"
                  element={
                    <ProtectedRoute allowedRoles={[...STAFF_ROLES]}>
                      <ControlTowerPage defaultTab="tower" />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="analytics"
                  element={
                    <ProtectedRoute allowedRoles={[...STAFF_ROLES]}>
                      <AnalyticsReportsPage />
                    </ProtectedRoute>
                  }
                />

                {/* Admin / RBAC Routes */}
                <Route
                  path="admin/users"
                  element={
                    <ProtectedRoute allowedRoles={["super_admin", "operations_admin"]}>
                      <UsersPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="admin/roles"
                  element={
                    <ProtectedRoute allowedRoles={["super_admin", "operations_admin"]}>
                      <RolesPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="admin/audit-logs"
                  element={
                    <ProtectedRoute allowedRoles={["super_admin", "operations_admin"]}>
                      <AuditLogsPage />
                    </ProtectedRoute>
                  }
                />
                <Route path="roadmap/:module" element={<RoadmapModulePage />} />
              </Route>

              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
