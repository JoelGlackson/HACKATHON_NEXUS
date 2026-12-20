import { Loader2, ShieldAlert } from "lucide-react";
import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "@/context/AuthContext";
import type { RoleCode } from "@/types/auth";
import { hasRole } from "@/utils/roles";

interface ProtectedRouteProps {
  children: React.ReactNode;
  allowedRoles?: RoleCode[];
}

export function ProtectedRoute({ children, allowedRoles }: ProtectedRouteProps) {
  const { user, isLoading, isAuthenticated } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-nexus-bg dark:bg-[#070C1A]">
        <div className="flex items-center gap-3 text-sm font-medium text-nexus-muted">
          <Loader2 className="h-5 w-5 animate-spin text-nexus-indigo" />
          Loading NEXUS workspace...
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (allowedRoles && allowedRoles.length > 0 && !hasRole(user, ...allowedRoles)) {
    return (
      <div className="mx-auto max-w-lg py-16 text-center">
        <div className="nexus-card p-8">
          <div className="mx-auto mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-red-50 text-nexus-danger dark:bg-red-500/15">
            <ShieldAlert className="h-6 w-6" />
          </div>
          <h2 className="text-lg font-bold text-nexus-text dark:text-white">Access Restricted</h2>
          <p className="mt-2 text-sm text-nexus-muted dark:text-slate-400">
            Your current role permissions do not authorize access to this workspace. Contact an administrator if you need additional access.
          </p>
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
