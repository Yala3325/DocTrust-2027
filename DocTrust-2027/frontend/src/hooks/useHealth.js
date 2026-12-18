import { useCallback, useEffect, useRef, useState } from "react";
import { getHealth } from "../services/api";

const MAX_WAKE_ATTEMPTS = 12; // ~48s at 4s retry interval for Render cold starts

export function useHealth(pollIntervalMs = 30000) {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [waking, setWaking] = useState(false);
  const [offline, setOffline] = useState(false);

  const wakeAttemptsRef = useRef(0);
  const retryTimeoutRef = useRef(null);
  const mountedRef = useRef(true);

  const clearRetryTimer = () => {
    if (retryTimeoutRef.current) {
      clearTimeout(retryTimeoutRef.current);
      retryTimeoutRef.current = null;
    }
  };

  const probe = useCallback(async () => {
    clearRetryTimer();
    try {
      const data = await getHealth({ fastProbe: true });
      if (!mountedRef.current) return;
      wakeAttemptsRef.current = 0;
      setHealth(data);
      setWaking(false);
      setOffline(false);
      setLoading(false);
    } catch {
      if (!mountedRef.current) return;
      wakeAttemptsRef.current += 1;
      setHealth(null);
      setLoading(false);

      if (wakeAttemptsRef.current <= MAX_WAKE_ATTEMPTS) {
        setWaking(true);
        setOffline(false);
        retryTimeoutRef.current = setTimeout(() => {
          if (mountedRef.current) probe();
        }, 4000);
      } else {
        setWaking(false);
        setOffline(true);
        retryTimeoutRef.current = setTimeout(() => {
          if (mountedRef.current) probe();
        }, 8000);
      }
    }
  }, []);

  const refresh = useCallback(async () => {
    wakeAttemptsRef.current = 0;
    setLoading(true);
    setOffline(false);
    await probe();
  }, [probe]);

  useEffect(() => {
    mountedRef.current = true;
    probe();

    const heartbeat = pollIntervalMs
      ? setInterval(() => {
          if (!retryTimeoutRef.current) probe();
        }, pollIntervalMs)
      : null;

    const handleResume = () => {
      if (document.visibilityState === "visible") {
        probe();
      }
    };
    const handleOnline = () => probe();

    window.addEventListener("focus", handleResume);
    document.addEventListener("visibilitychange", handleResume);
    window.addEventListener("online", handleOnline);

    return () => {
      mountedRef.current = false;
      clearRetryTimer();
      if (heartbeat) clearInterval(heartbeat);
      window.removeEventListener("focus", handleResume);
      document.removeEventListener("visibilitychange", handleResume);
      window.removeEventListener("online", handleOnline);
    };
  }, [probe, pollIntervalMs]);

  return { health, loading, waking, offline, refresh };
}
