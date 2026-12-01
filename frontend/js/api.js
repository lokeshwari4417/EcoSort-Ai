/**
 * EcoSort AI — Backend API Client
 */

const API_BASE = String(
  (window.ECOSORT_CONFIG && window.ECOSORT_CONFIG.API_BASE_URL) || ""
).replace(/\/+$/, "");

async function requestJson(url, options = {}) {
  const response = await fetch(`${API_BASE}${url}`, options);
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const message = (data && data.error) || `Request failed (${response.status})`;
    const err = new Error(message);
    err.status = response.status;
    err.data = data;
    throw err;
  }
  return data;
}

export const api = {
  assetUrl: (path) => `${API_BASE}${path}`,
  getHealth: () => requestJson("/api/health"),
  getModelStatus: () => requestJson("/api/model/status"),
  getModelClasses: () => requestJson("/api/model/classes"),
  getModelMetrics: () => requestJson("/api/model/metrics"),
  getDisposalGuide: (category = "") =>
    requestJson(
      category
        ? `/api/disposal-guide?category=${encodeURIComponent(category)}`
        : "/api/disposal-guide"
    ),
  getCategoryAnalytics: () => requestJson("/api/analytics/categories"),
  predictImage: (file) => {
    const formData = new FormData();
    formData.append("image", file);
    return requestJson("/api/predict", {
      method: "POST",
      body: formData,
    });
  },
};
