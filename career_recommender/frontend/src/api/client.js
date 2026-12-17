import axios from "axios";

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
});

client.interceptors.request.use((config) => {
  const token = localStorage.getItem("career_token");
  config._hadAuthToken = Boolean(token);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401 && error.config?._hadAuthToken) {
      const isLoginRequest = error.config && error.config.url === "/auth/login";
      if (!isLoginRequest) {
        localStorage.removeItem("career_token");
        if (typeof window !== "undefined" && window.location.pathname !== "/login") {
          window.location.href = "/login";
        }
      }
    }
    return Promise.reject(error);
  }
);

export default client;

export function getApiErrorMessage(error, fallback = "Something went wrong.") {
  const detail = error.response?.data?.detail;
  if (detail) {
    if (Array.isArray(detail)) {
      return detail.map((item) => item.msg || String(item)).join(" ");
    }
    if (typeof detail === "object") {
      return detail.msg || fallback;
    }
    return detail;
  }

  if (error.request && !error.response) {
    return "Cannot reach the backend server. Start FastAPI on http://127.0.0.1:8000 and try again.";
  }

  return error.message || fallback;
}

export async function getRecommendations({ mode = "internship", query = "", location = "" } = {}, options = {}) {
  const endpoint = mode === "job" ? "/recommend/jobs" : "/recommend/internships";
  const params = {};

  if (query.trim()) {
    params.query = query.trim();
  }
  if (location.trim()) {
    params.location = location.trim();
  }

  const { data } = await client.get(endpoint, {
    params,
    signal: options.signal,
  });
  return data;
}

export async function getSemanticRecommendations(params = {}) {
  const { data } = await client.get("/recommend/semantic-jobs", { params });
  return data;
}

export async function postFeedback(payload) {
  const { data } = await client.post("/feedback", payload);
  return data;
}

export async function getJob(jobId, options = {}) {
  const { data } = await client.get(`/jobs/${jobId}`, { signal: options.signal });
  return data;
}

export async function applyForInternalJob(payload) {
  const { data } = await client.post("/apply", payload);
  return data;
}
