import axios from "axios";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: { "Content-Type": "application/json" },
  timeout: 120000,
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("trms_token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("trms_token");
      localStorage.removeItem("trms_user");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export default api;

export const authApi = {
  login: (email: string, password: string) =>
    api.post("/auth/login/json", { email, password }),
  me: () => api.get("/auth/me"),
};

export const candidatesApi = {
  list: (params?: Record<string, unknown>) => api.get("/candidates", { params }),
  get: (id: number) => api.get(`/candidates/${id}`),
  create: (data: Record<string, unknown>) => api.post("/candidates", data),
  createManual: (data: Record<string, unknown>) => api.post("/candidates/manual", data),
  update: (id: number, data: Record<string, unknown>) =>
    api.put(`/candidates/${id}`, data),
  updateStatus: (id: number, status: string, reason?: string) =>
    api.patch(`/candidates/${id}/status`, { status, reason }),
  reparse: (id: number) => api.post(`/candidates/${id}/reparse`),
  delete: (id: number) => api.delete(`/candidates/${id}`),
  getResumeStatus: (resumeId: number) => api.get(`/candidates/by-resume/${resumeId}`),
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return api.post("/candidates/upload", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
  uploadBulk: (files: File[]) => {
    const form = new FormData();
    files.forEach((f) => form.append("files", f));
    return api.post("/candidates/upload/bulk", form, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },
};

export const dashboardApi = {
  get: () => api.get("/dashboard"),
};

export const searchApi = {
  search: (q: string, params?: Record<string, unknown>) =>
    api.get("/search", { params: { q, ...params } }),
};

export const operationsApi = {
  addInteraction: (candidateId: number, data: Record<string, unknown>) =>
    api.post(`/candidates/${candidateId}/interactions`, data),
  getInteractions: (candidateId: number) =>
    api.get(`/candidates/${candidateId}/interactions`),
  createFollowup: (candidateId: number, data: Record<string, unknown>) =>
    api.post(`/candidates/${candidateId}/followups`, data),
  listFollowups: (pendingOnly = false) =>
    api.get("/followups", { params: { pending_only: pendingOnly } }),
  completeFollowup: (id: number) => api.patch(`/followups/${id}/complete`),
  deleteFollowup: (id: number) => api.delete(`/followups/${id}`),
  export: (data: Record<string, unknown>) =>
    api.post("/export", data, { responseType: "blob" }),
  sendEmail: (data: Record<string, unknown>) => api.post("/email/send", data),
  getNotifications: () => api.get("/notifications"),
  getEmailTemplates: () => api.get("/email/templates"),
};
