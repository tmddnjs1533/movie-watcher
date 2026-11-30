import { useCallback, useEffect, useRef, useState } from "react";
import type { Status } from "./types";

/**
 * 빌드할 때 VITE_STATUS_URL 로 raw.githubusercontent.com 주소를 넣는다.
 * 그러면 크롤러가 status.json 을 커밋할 때마다 대시보드를 다시 빌드하지 않아도 최신 값이 보인다.
 * 개발 중에는 vite 가 ../data/status.json 을 /status.json 으로 내려준다.
 */
const STATUS_URL = import.meta.env.VITE_STATUS_URL || "./status.json";
const REFRESH_MS = 60_000;

type LoadState =
  | { kind: "loading" }
  | { kind: "ready"; data: Status; fetchedAt: number }
  | { kind: "error"; message: string; data?: Status };

export function useStatus() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });
  const [refreshing, setRefreshing] = useState(false);
  const lastData = useRef<Status | undefined>(undefined);

  const load = useCallback(async () => {
    setRefreshing(true);
    try {
      const sep = STATUS_URL.includes("?") ? "&" : "?";
      const res = await fetch(`${STATUS_URL}${sep}t=${Date.now()}`, { cache: "no-store" });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as Status;
      lastData.current = data;
      setState({ kind: "ready", data, fetchedAt: Date.now() });
    } catch (e) {
      setState({ kind: "error", message: (e as Error).message, data: lastData.current });
    } finally {
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    load();
    const timer = window.setInterval(load, REFRESH_MS);
    // 앱을 다시 열었을 때 바로 새로고침
    const onVisible = () => document.visibilityState === "visible" && load();
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [load]);

  return { state, refreshing, reload: load };
}
