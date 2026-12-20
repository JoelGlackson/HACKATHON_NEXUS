import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

const ACCESS_KEY = "nexus_access_token";
const REFRESH_KEY = "nexus_refresh_token";

export const tokenStorage = {
  getAccess: () => sessionStorage.getItem(ACCESS_KEY),
  getRefresh: () => sessionStorage.getItem(REFRESH_KEY),
  setTokens: (access: string, refresh?: string) => {
    sessionStorage.setItem(ACCESS_KEY, access);
    if (refresh) sessionStorage.setItem(REFRESH_KEY, refresh);
  },
  clear: () => {
    sessionStorage.removeItem(ACCESS_KEY);
    sessionStorage.removeItem(REFRESH_KEY);
  },
};

export const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
  headers: {
    "Content-Type": "application/json",
  },
});

let isRefreshing = false;
let pendingQueue: Array<{
  resolve: (token: string) => void;
  reject: (err: unknown) => void;
}> = [];

function flushQueue(error: unknown, token: string | null) {
  pendingQueue.forEach((p) => {
    if (error || !token) p.reject(error);
    else p.resolve(token);
  });
  pendingQueue = [];
}

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = tokenStorage.getAccess();
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    const isAuthRoute =
      original?.url?.includes("/auth/login/") ||
      original?.url?.includes("/auth/register/") ||
      original?.url?.includes("/auth/token/refresh/");

    if (error.response?.status === 401 && !original?._retry && !isAuthRoute) {
      const refresh = tokenStorage.getRefresh();
      if (!refresh) {
        tokenStorage.clear();
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          pendingQueue.push({
            resolve: (newToken: string) => {
              original.headers.Authorization = `Bearer ${newToken}`;
              resolve(api(original));
            },
            reject,
          });
        });
      }

      original._retry = true;
      isRefreshing = true;
      try {
        const res = await axios.post(`${API_BASE_URL}/auth/token/refresh/`, { refresh });
        const { access, refresh: newRefresh } = res.data;
        tokenStorage.setTokens(access, newRefresh);
        flushQueue(null, access);
        original.headers.Authorization = `Bearer ${access}`;
        return api(original);
      } catch (refreshError) {
        flushQueue(refreshError, null);
        tokenStorage.clear();
        window.dispatchEvent(new Event("nexus:session-expired"));
        return Promise.reject(refreshError);
      } finally {
        isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }
);

export function extractApiError(error: unknown, fallback = "Something went wrong. Please try again."): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as
      | { error?: { message?: string }; detail?: string; message?: string }
      | undefined;
    if (data?.error?.message) return data.error.message;
    if (data?.detail) return data.detail;
    if (data?.message) return data.message;
    if (error.code === "ERR_NETWORK") {
      return "Unable to reach the NEXUS API server. Make sure the backend is running on port 8000.";
    }
  }
  return fallback;
}
