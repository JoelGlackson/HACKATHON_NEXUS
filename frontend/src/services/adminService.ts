import { api } from "./api";
import type {
  AuditLogItem,
  HealthStatus,
  PaginatedResponse,
  PlatformSummary,
  RoleCode,
  RoleItem,
  User,
} from "@/types/auth";

export const adminService = {
  async getHealth(): Promise<HealthStatus> {
    const { data } = await api.get<HealthStatus>("/health/");
    return data;
  },

  async getPlatformSummary(): Promise<PlatformSummary> {
    const { data } = await api.get<PlatformSummary>("/platform/summary/");
    return data;
  },

  async listUsers(params?: {
    search?: string;
    role?: string;
    is_active?: string;
    employee_approval_status?: string;
    page?: number;
  }): Promise<PaginatedResponse<User>> {
    const { data } = await api.get<PaginatedResponse<User>>("/users/", { params });
    return data;
  },

  async createUser(payload: {
    email: string;
    full_name: string;
    phone?: string;
    company_name?: string;
    password: string;
    roles: RoleCode[];
    department?: string;
    job_title?: string;
    employee_code?: string;
  }): Promise<User> {
    const { data } = await api.post<User>("/users/", payload);
    return data;
  },

  async updateUser(
    id: string,
    payload: Partial<{
      full_name: string;
      phone: string;
      company_name: string;
      is_active: boolean;
      is_email_verified: boolean;
      employee_approval_status: "none" | "pending" | "approved" | "rejected";
    }>
  ): Promise<User> {
    const { data } = await api.patch<User>(`/users/${id}/`, payload);
    return data;
  },

  async assignRoles(id: string, roles: RoleCode[]): Promise<User> {
    const { data } = await api.patch<User>(`/users/${id}/roles/`, { roles });
    return data;
  },

  async listRoles(): Promise<RoleItem[]> {
    const { data } = await api.get<RoleItem[]>("/roles/");
    return data;
  },

  async listAuditLogs(params?: {
    search?: string;
    category?: string;
    action?: string;
    page?: number;
  }): Promise<PaginatedResponse<AuditLogItem>> {
    const { data } = await api.get<PaginatedResponse<AuditLogItem>>("/audit-logs/", { params });
    return data;
  },
};
