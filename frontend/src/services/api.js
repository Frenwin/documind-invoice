import axios from "axios";

// Di development, gunakan path relatif agar Vite proxy yang forward ke backend.
// Di production (Docker), gunakan VITE_API_URL dari environment.
const API_BASE = import.meta.env.VITE_API_URL ?? "";

const api = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  timeout: 60000,
});

// ── Invoice endpoints ─────────────────────────────────────────────────────────

export const invoiceService = {
  list:       (params = {}) => api.get("/invoices/",        { params }).then((r) => r.data),
  get:        (id)          => api.get(`/invoices/${id}`).then((r) => r.data),
  delete:     (id)          => api.delete(`/invoices/${id}`),
  updateTags: (id, tags)    => api.patch(`/invoices/${id}/tags`, tags),
};

// ── Upload endpoints ──────────────────────────────────────────────────────────

export const uploadService = {
  upload: (file, onProgress) => {
    const formData = new FormData();
    formData.append("file", file);
    return api
      .post("/upload/", formData, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (e) => {
          if (onProgress && e.total) {
            onProgress(Math.round((e.loaded * 100) / e.total));
          }
        },
      })
      .then((r) => r.data);
  },
};

// ── Analytics endpoints ───────────────────────────────────────────────────────

export const analyticsService = {
  summary:    () => api.get("/analytics/summary").then((r) => r.data),
  trends:     () => api.get("/analytics/trends").then((r) => r.data),
  vendors:    () => api.get("/analytics/vendors").then((r) => r.data),
  confidence: () => api.get("/analytics/confidence-distribution").then((r) => r.data),
};

// ── Export endpoints ──────────────────────────────────────────────────────────

export const exportService = {
  csv: async (status) => {
    const params = status ? { status } : {};
    const response = await api.get("/export/csv", {
      params,
      responseType: "blob",
    });
    // Trigger browser download
    const url    = URL.createObjectURL(new Blob([response.data]));
    const anchor = document.createElement("a");
    const cd     = response.headers["content-disposition"] || "";
    const match  = cd.match(/filename="?([^"]+)"?/);
    anchor.href     = url;
    anchor.download = match ? match[1] : "invoices.csv";
    anchor.click();
    URL.revokeObjectURL(url);
  },

  json: async (status) => {
    const params = status ? { status } : {};
    const response = await api.get("/export/json", {
      params,
      responseType: "blob",
    });
    const url    = URL.createObjectURL(new Blob([response.data], { type: "application/json" }));
    const anchor = document.createElement("a");
    const cd     = response.headers["content-disposition"] || "";
    const match  = cd.match(/filename="?([^"]+)"?/);
    anchor.href     = url;
    anchor.download = match ? match[1] : "invoices.json";
    anchor.click();
    URL.revokeObjectURL(url);
  },
};
