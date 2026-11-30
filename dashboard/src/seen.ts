/**
 * 이 기기에서 이미 본 회차 키를 기억해서, 새로 생긴 회차에 NEW 표시를 붙인다.
 * localStorage 를 못 쓰는 환경(사생활 보호 모드 등)에서는 조용히 표시만 생략한다.
 */
const KEY = "movie-watcher:seen";

export function loadSeen(): Set<string> | null {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? new Set(JSON.parse(raw) as string[]) : null;
  } catch {
    return null;
  }
}

export function saveSeen(keys: Iterable<string>) {
  try {
    localStorage.setItem(KEY, JSON.stringify([...keys]));
  } catch {
    /* 무시 */
  }
}
