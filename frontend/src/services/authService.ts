import { api, tokenStorage } from "./api";
import type { AuthResponse, User } from "@/types/auth";

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  email: string;
  full_name: string;
  phone?: string;
  company_name?: string;
  password: string;
  confirm_password: string;
  request_employee_access?: boolean;
}

export const authService = {
  async login(payload: LoginPayload): Promise<AuthResponse> {
    const { data } = await api.post<AuthResponse>("/auth/login/", payload);
    tokenStorage.setTokens(data.access, data.refresh);
    return data;
  },

  async register(payload: RegisterPayload): Promise<AuthResponse> {
    const { data } = await api.post<AuthResponse>("/auth/register/", payload);
    tokenStorage.setTokens(data.access, data.refresh);
    return data;
  },

  async logout(): Promise<void> {
    const refresh = tokenStorage.getRefresh();
    if (refresh) {
      try {
        await api.post("/auth/logout/", { refresh });
      } catch {
        // Ignore network/revocation errors during client sign-out
      }
    }
    tokenStorage.clear();
  },

  async getProfile(): Promise<User> {
    const { data } = await api.get<User>("/auth/profile/");
    return data;
  },

  async updateProfile(payload: Partial<Pick<User, "full_name" | "phone" | "company_name">>): Promise<User> {
    const { data } = await api.patch<User>("/auth/profile/", payload);
    return data;
  },

  async changePassword(payload: {
    current_password: string;
    new_password: string;
    confirm_password: string;
  }): Promise<{ message: string }> {
    const { data } = await api.post("/auth/change-password/", payload);
    return data;
  },

  async forgotPassword(email: string): Promise<{ message: string; dev_reset_token?: string }> {
    const { data } = await api.post("/auth/forgot-password/", { email });
    return data;
  },

  async resetPassword(payload: {
    token: string;
    new_password: string;
    confirm_password: string;
  }): Promise<{ message: string }> {
    const { data } = await api.post("/auth/reset-password/", payload);
    return data;
  },

  async verifyEmail(token: string): Promise<{ message: string }> {
    const { data } = await api.post("/auth/verify-email/", { token });
    return data;
  },

  async resendVerification(): Promise<{ message: string; dev_verification_token?: string }> {
    const { data } = await api.post("/auth/resend-verification/");
    return data;
  },
};
