const WEEKDAY = ["일", "월", "화", "수", "목", "금", "토"];

/** "2026-12-16" -> "12/16 (수)" */
export function formatDate(ymd: string): string {
  const [y, m, d] = ymd.split("-").map(Number);
  const day = new Date(Date.UTC(y, m - 1, d)).getUTCDay();
  return `${m}/${d} (${WEEKDAY[day]})`;
}

/** 지난 시간을 "방금", "3분 전", "2시간 전" 으로 */
export function timeAgo(iso: string, now = Date.now()): string {
  const diff = Math.max(0, now - new Date(iso).getTime());
  const min = Math.floor(diff / 60_000);
  if (min < 1) return "방금";
  if (min < 60) return `${min}분 전`;
  const hour = Math.floor(min / 60);
  if (hour < 24) return `${hour}시간 전`;
  return `${Math.floor(hour / 24)}일 전`;
}

export function minutesSince(iso: string, now = Date.now()): number {
  return (now - new Date(iso).getTime()) / 60_000;
}

/** "2026-11-30T09:59:01+09:00" -> "11/30 09:59" */
export function formatClock(iso: string): string {
  const d = new Date(iso);
  const kst = new Date(d.getTime() + 9 * 3600_000);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${kst.getUTCMonth() + 1}/${kst.getUTCDate()} ${p(kst.getUTCHours())}:${p(kst.getUTCMinutes())}`;
}
