export type RoleCode =
  | "super_admin"
  | "operations_admin"
  | "warehouse_manager"
  | "logistics_manager"
  | "procurement_manager"
  | "employee"
  | "customer";

export interface RoleDetail {
  code: RoleCode;
  name: string;
}

export interface EmployeeProfile {
  employee_code: string | null;
  department: string;
  job_title: string;
  manager: string | null;
  hired_at: string | null;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  phone: string;
  company_name: string;
  avatar_color: string;
  is_active: boolean;
  is_email_verified: boolean;
  is_demo_account: boolean;
  employee_access_requested: boolean;
  employee_approval_status: "none" | "pending" | "approved" | "rejected";
  roles: RoleCode[];
  role_details: RoleDetail[];
  permissions: string[];
  employee_profile: EmployeeProfile | null;
  last_login: string | null;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: User;
  message?: string;
  dev_verification_token?: string;
}

export interface PermissionItem {
  id: string;
  codename: string;
  module: string;
  description: string;
}

export interface RoleItem {
  id: string;
  code: RoleCode;
  name: string;
  description: string;
  is_system_role: boolean;
  permissions: PermissionItem[];
  user_count: number;
}

export interface AuditLogItem {
  id: string;
  actor: string | null;
  actor_email: string;
  actor_name: string;
  action: string;
  category: string;
  resource_type: string;
  resource_id: string;
  summary: string;
  metadata: Record<string, unknown>;
  ip_address: string | null;
  user_agent: string;
  created_at: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface PlatformSummary {
  users: {
    total: number;
    active: number;
    verified: number;
    customers: number;
    staff_and_admins: number;
    pending_employee_approvals: number;
    demo_accounts: number;
  };
  roles: {
    total: number;
    permissions_total: number;
    breakdown: Array<{ code: RoleCode; name: string; user_count: number }>;
  };
  audit: {
    total_events: number;
    recent_events: Array<{
      id: string;
      action: string;
      category: string;
      actor_email: string;
      summary: string;
      created_at: string;
    }>;
  };
}

export interface HealthStatus {
  status: string;
  service: string;
  version: string;
  phase: string;
  database: { connected: boolean; engine: string };
  realtime: { channel_layer: string };
  email_mode: string;
}
