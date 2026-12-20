import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import { ProtectedRoute } from "@/components/ProtectedRoute";
import { AuthProvider } from "@/context/AuthContext";
import { ThemeProvider } from "@/context/ThemeContext";
import { AppShell } from "@/layouts/AppShell";
import { AuthPage } from "@/pages/AuthPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ProfilePage } from "@/pages/ProfilePage";
import { RoadmapModulePage } from "@/pages/RoadmapModulePage";
import { AuditLogsPage } from "@/pages/admin/AuditLogsPage";
import { RolesPage } from "@/pages/admin/RolesPage";
import { UsersPage } from "@/pages/admin/UsersPage";

export function App() {
  return (
    <ThemeProvider>
      <AuthProvider>
        <BrowserRouter>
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

              {/* Upcoming Checkpoint Modules */}
              <Route path="roadmap/:module" element={<RoadmapModulePage />} />
            </Route>

            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ThemeProvider>
  );
}

export default App;
