import axios from "axios";
import { API_BASE_URL } from "./constants";

function readCookie(name) {
  const match = document.cookie
    .split("; ")
    .find((row) => row.startsWith(`${name}=`));
  return match ? decodeURIComponent(match.split("=")[1]) : null;
}

const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

let memoryAccessToken = null;

export function setMemoryAccessToken(token) {
  memoryAccessToken = token || null;
}

api.interceptors.request.use((config) => {
  if (memoryAccessToken && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${memoryAccessToken}`;
  }
  const method = (config.method || "get").toLowerCase();
  if (["post", "put", "patch", "delete"].includes(method)) {
    const csrf = readCookie("cl_csrf");
    if (csrf) {
      config.headers["X-CSRF-Token"] = csrf;
    }
  }
  return config;
});

let refreshPromise = null;

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (
      error.response?.status === 401 &&
      original &&
      !original._retry &&
      !original.url?.includes("/auth/login") &&
      !original.url?.includes("/auth/refresh")
    ) {
      original._retry = true;
      try {
        if (!refreshPromise) {
          refreshPromise = api.post("/auth/refresh").finally(() => {
            refreshPromise = null;
          });
        }
        const res = await refreshPromise;
        if (res.data?.access_token) {
          setMemoryAccessToken(res.data.access_token);
          original.headers.Authorization = `Bearer ${res.data.access_token}`;
        }
        return api(original);
      } catch {
        setMemoryAccessToken(null);
      }
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(err, fallback = "Something went wrong. Please try again.") {
  return err?.response?.data?.detail || err?.message || fallback;
}

export default api;
