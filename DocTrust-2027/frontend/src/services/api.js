import axios from "axios";

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ||
  import.meta.env.VITE_API_URL ||
  "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 65000,
});

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function isTransientWakeError(error) {
  if (!error) return false;
  const status = error?.response?.status;
  if ([502, 503, 504].includes(status)) return true;
  if (!error.response && (error.code === "ECONNABORTED" || error.message === "Network Error")) {
    return true;
  }
  return false;
}

// Automatically retry idempotent GET requests when Render is waking from cold start
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const config = error?.config;
    if (!config || config.skipRetry || (config.method || "get").toLowerCase() !== "get") {
      return Promise.reject(error);
    }

    config.__retryCount = config.__retryCount || 0;
    const maxRetries = 3;
    if (config.__retryCount >= maxRetries || !isTransientWakeError(error)) {
      return Promise.reject(error);
    }

    config.__retryCount += 1;
    const delayMs = config.__retryCount * 2500;
    await sleep(delayMs);
    return apiClient(config);
  }
);

export function extractApiError(error) {
  if (error?.response?.data?.detail) {
    return typeof error.response.data.detail === "string"
      ? error.response.data.detail
      : JSON.stringify(error.response.data.detail);
  }
  if (error?.message) {
    return error.message;
  }
  return "An unexpected network error occurred.";
}

export async function getHealth({ fastProbe = false } = {}) {
  const { data } = await apiClient.get("/api/health", {
    timeout: fastProbe ? 15000 : 45000,
    skipRetry: fastProbe,
  });
  return data;
}

export async function getDashboard() {
  const { data } = await apiClient.get("/api/dashboard");
  return data;
}

export async function getHistory(params = {}) {
  const { data } = await apiClient.get("/api/history", { params });
  return data;
}

export async function getVerification(fileId) {
  const { data } = await apiClient.get(`/api/verification/${fileId}`);
  return data;
}

export async function deleteVerification(fileId) {
  const { data } = await apiClient.delete(`/api/verification/${fileId}`);
  return data;
}

export async function getAnalytics() {
  const { data } = await apiClient.get("/api/analytics");
  return data;
}

export function getReportDownloadUrl(fileId) {
  return `${API_BASE_URL}/api/verification/${fileId}/report`;
}

async function fetchStreamWithWakeRetry(file) {
  const sendOnce = () => {
    const formData = new FormData();
    formData.append("file", file);
    return fetch(`${API_BASE_URL}/api/verify/stream`, {
      method: "POST",
      body: formData,
    });
  };

  let response = await sendOnce();
  if ([502, 503, 504].includes(response.status)) {
    // Give Render cold-start a brief wake ping and retry once
    try {
      await fetch(`${API_BASE_URL}/api/health`).catch(() => {});
    } catch {
      // ignore wake probe error
    }
    await sleep(3500);
    response = await sendOnce();
  }
  return response;
}

/**
 * Streams real-time NDJSON agent execution updates from POST /api/verify/stream.
 * Falls back cleanly with detailed HTTP errors if validation or Gemini config fails.
 */
export async function verifyDocumentStream(file, { onProgress, onEvent }) {
  if (onProgress) onProgress(15);

  const response = await fetchStreamWithWakeRetry(file);

  if (onProgress) onProgress(100);

  if (!response.ok) {
    let message = `Verification request failed (HTTP ${response.status})`;
    try {
      const errData = await response.json();
      if (errData?.detail) message = errData.detail;
    } catch {
      // ignore non-JSON error bodies
    }
    throw new Error(message);
  }

  if (!response.body) {
    throw new Error("Streaming response is not supported by this browser.");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalResult = null;

  while (true) {
    const { value, done } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const line of lines) {
      const trimmed = line.trim();
      if (!trimmed) continue;
      const evt = JSON.parse(trimmed);
      if (onEvent) onEvent(evt);
      if (evt.type === "completed") {
        finalResult = evt.result;
      } else if (evt.type === "error") {
        throw new Error(evt.message || "AI agent pipeline failed.");
      }
    }
  }

  if (buffer.trim()) {
    const evt = JSON.parse(buffer.trim());
    if (onEvent) onEvent(evt);
    if (evt.type === "completed") {
      finalResult = evt.result;
    } else if (evt.type === "error") {
      throw new Error(evt.message || "AI agent pipeline failed.");
    }
  }

  if (!finalResult) {
    throw new Error("Verification stream ended without returning a final result.");
  }

  return finalResult;
}

export default apiClient;
