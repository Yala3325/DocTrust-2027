import { useCallback, useEffect, useState } from "react";
import { getHealth } from "../services/api";

export function useHealth(pollIntervalMs = 30000) {
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [offline, setOffline] = useState(false);

  const refresh = useCallback(async () => {
    try {
      const data = await getHealth();
      setHealth(data);
      setOffline(false);
    } catch {
      setOffline(true);
      setHealth(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refresh();
    if (!pollIntervalMs) return undefined;
    const timer = setInterval(refresh, pollIntervalMs);
    return () => clearInterval(timer);
  }, [refresh, pollIntervalMs]);

  return { health, loading, offline, refresh };
}
