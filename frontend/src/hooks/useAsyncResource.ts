import { useCallback, useEffect, useState } from "react";
import type { AsyncStatus } from "../types/common";

export interface AsyncResource<T> {
  data: T | null;
  status: AsyncStatus;
  error: string | null;
  reload: () => void;
}

export function useAsyncResource<T>(
  loader: () => Promise<T>,
  deps: readonly unknown[],
): AsyncResource<T> {
  const [data, setData] = useState<T | null>(null);
  const [status, setStatus] = useState<AsyncStatus>("loading");
  const [error, setError] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  const reload = useCallback(() => setTick((t) => t + 1), []);

  useEffect(() => {
    let active = true;
    setStatus("loading");
    setError(null);
    loader()
      .then((res) => {
        if (!active) return;
        setData(res);
        setStatus("success");
      })
      .catch((err: unknown) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load data.");
        setStatus("error");
      });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  return { data, status, error, reload };
}
