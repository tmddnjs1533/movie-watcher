/** watcher/main.py 가 만드는 data/status.json 의 형태 */

export type Source = "megabox" | "lotte" | "cgv";

export interface Showing {
  key: string;
  source: Source;
  cinema: string;
  movie: string;
  screen: string;
  screen_type: string;
  date: string; // YYYY-MM-DD
  start: string; // HH:MM
  remaining: number | null;
  total: number | null;
  bookable: boolean;
}

export type TargetState = "open" | "waiting" | "error" | "disabled";

export interface Target {
  id: string;
  label: string;
  source: Source;
  cinema: string;
  movieKeyword: string;
  screenKeyword: string;
  bookingUrl: string;
  enabled: boolean;
  note?: string | null;
  state: TargetState;
  showings?: Showing[];
  otherScreens?: number;
  error?: string;
  errorCount?: number;
  /** 영화관 서버가 혼잡 안내 페이지를 돌려준 경우 */
  busy?: boolean;
}

export interface Status {
  checkedAt: string; // ISO, KST
  targets: Target[];
}
