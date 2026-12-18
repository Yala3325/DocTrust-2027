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

function emitAgentCompletionsFromResult(result, onEvent) {
  if (!onEvent || !result?.agent_results) return;
  const order = [
    "document_acquisition",
    "ocr_extraction",
    "information_extraction",
    "rule_validation",
    "consistency_fraud",
    "explainable_decision",
  ];
  for (const agentKey of order) {
    if (result.agent_results[agentKey]) {
      onEvent({
        type: "agent_status",
        agent: agentKey,
        status: "completed",
        payload: result.agent_results[agentKey],
      });
    }
  }
}

async function verifyDocumentStandardFallback(file, onEvent) {
  const formData = new FormData();
  formData.append("file", file);
  const { data } = await apiClient.post("/api/verify", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 180000,
  });
  emitAgentCompletionsFromResult(data, onEvent);
  return data;
}

/**
 * Streams real-time NDJSON agent execution updates from POST /api/verify/stream.
 * Falls back cleanly to saved result lookup or POST /api/verify if an HTTP stream drops mid-flight.
 */
export async function verifyDocumentStream(file, { onProgress, onEvent }) {
  if (onProgress) onProgress(15);

  let response;
  try {
    response = await fetchStreamWithWakeRetry(file);
  } catch {
    return verifyDocumentStandardFallback(file, onEvent);
  }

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
    return verifyDocumentStandardFallback(file, onEvent);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let finalResult = null;
  let acquiredFileId = null;
  let receivedBackendError = false;
  let streamError = null;

  const processLine = (rawLine) => {
    const trimmed = rawLine.trim();
    if (!trimmed) return;
    let evt;
    try {
      evt = JSON.parse(trimmed);
    } catch {
      return;
    }
    if (evt.type === "heartbeat" || evt.type === "stream_ready") {
      return;
    }
    if (
      evt.type === "agent_status" &&
      evt.agent === "document_acquisition" &&
      evt.status === "completed" &&
      evt.payload?.file_id
    ) {
      acquiredFileId = evt.payload.file_id;
    }
    if (onEvent) onEvent(evt);
    if (evt.type === "completed") {
      finalResult = evt.result;
    } else if (evt.type === "error") {
      receivedBackendError = true;
      throw new Error(evt.message || "AI agent pipeline failed.");
    }
  };

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() || "";

      for (const line of lines) {
        processLine(line);
      }
    }

    if (buffer.trim()) {
      processLine(buffer);
    }
  } catch (err) {
    if (receivedBackendError) {
      throw err;
    }
    streamError = err;
  }

  if (finalResult) {
    return finalResult;
  }

  // If stream dropped right after completion, check if backend persisted the verification record
  if (acquiredFileId) {
    try {
      const existing = await getVerification(acquiredFileId);
      if (existing?.file_id) {
        emitAgentCompletionsFromResult(existing, onEvent);
        return existing;
      }
    } catch {
      // Not persisted yet; proceed to standard fallback
    }
  }

  // Fallback once to standard non-streaming verification endpoint
  try {
    return await verifyDocumentStandardFallback(file, onEvent);
  } catch (fallbackErr) {
    const fallbackMsg = extractApiError(fallbackErr);
    throw new Error(
      fallbackMsg ||
        streamError?.message ||
        "Verification could not be completed because the server stream closed prematurely."
    );
  }
}

export default apiClient;
