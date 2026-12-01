import { useEffect, useMemo, useState } from "react";
import { formatClock, formatDate, minutesSince, timeAgo } from "./format";
import { loadSeen, saveSeen } from "./seen";
import type { Showing, Target } from "./types";
import { useStatus } from "./useStatus";

/** GitHub Actions 예약 실행은 늦어질 수 있어서 20분 넘게 갱신이 없으면 경고 */
const STALE_MIN = 20;

const SOURCE_NAME = { megabox: "메가박스", lotte: "롯데시네마", cgv: "CGV" } as const;

export default function App() {
  const { state, refreshing, reload } = useStatus();
  const [now, setNow] = useState(Date.now());
  const [seen, setSeen] = useState<Set<string> | null>(() => loadSeen());

  // "n분 전" 표시를 갱신하기 위한 시계
  useEffect(() => {
    const t = window.setInterval(() => setNow(Date.now()), 30_000);
    return () => window.clearInterval(t);
  }, []);

  const data = state.kind === "loading" ? undefined : state.data;
  const allKeys = useMemo(
    () => data?.targets.flatMap((t) => t.showings ?? []).map((s) => s.key) ?? [],
    [data],
  );

  // 처음 방문한 기기는 현재 회차를 모두 "본 것"으로 기록한다
  useEffect(() => {
    if (data && seen === null) {
      const next = new Set(allKeys);
      saveSeen(next);
      setSeen(next);
    }
  }, [data, seen, allKeys]);

  const newKeys = useMemo(
    () => new Set(seen ? allKeys.filter((k) => !seen.has(k)) : []),
    [allKeys, seen],
  );

  const markAllSeen = () => {
    const next = new Set([...(seen ?? []), ...allKeys]);
    saveSeen(next);
    setSeen(next);
  };

  const stale = data ? minutesSince(data.checkedAt, now) > STALE_MIN : false;

  return (
    <div className="page">
      <header className="top">
        <div>
          <h1>예매 감시</h1>
          {data && (
            <p className={`checked ${stale ? "is-stale" : ""}`}>
              {timeAgo(data.checkedAt, now)} 확인 · {formatClock(data.checkedAt)}
            </p>
          )}
        </div>
        <button className="refresh" onClick={reload} disabled={refreshing} aria-label="새로고침">
          <RefreshIcon spinning={refreshing} />
        </button>
      </header>

      {state.kind === "loading" && <p className="notice">불러오는 중…</p>}

      {state.kind === "error" && (
        <p className="notice is-error">
          상태 파일을 불러오지 못했습니다 ({state.message}).
          {state.data ? " 마지막으로 받은 내용을 보여줍니다." : ""}
        </p>
      )}

      {stale && (
        <p className="notice is-warn">
          {STALE_MIN}분 넘게 갱신이 없습니다. GitHub Actions 실행이 늦어지거나 멈췄을 수 있습니다.
        </p>
      )}

      {newKeys.size > 0 && (
        <div className="notice is-new">
          <span>새로 열린 회차 {newKeys.size}건</span>
          <button onClick={markAllSeen}>확인함</button>
        </div>
      )}

      {data && (
        <main className="list">
          {sortTargets(data.targets).map((t) => (
            <TargetCard key={t.id} target={t} newKeys={newKeys} />
          ))}
        </main>
      )}

      <footer className="foot">
        크롤러는 5분마다 실행되고, 이 화면은 1분마다 새로 불러옵니다. 알림은 ntfy 앱으로 받습니다.
      </footer>
    </div>
  );
}

/** 예매 오픈 → 대기 → 오류 → 꺼짐 순서 */
function sortTargets(targets: Target[]) {
  const order = { open: 0, waiting: 1, error: 2, disabled: 3 };
  return [...targets].sort((a, b) => order[a.state] - order[b.state]);
}

const STATE_LABEL = {
  open: "예매 오픈",
  waiting: "대기 중",
  error: "확인 실패",
  disabled: "꺼짐",
} as const;

function TargetCard({ target: t, newKeys }: { target: Target; newKeys: Set<string> }) {
  const showings = t.showings ?? [];
  const byDate = groupByDate(showings);
  const available = showings.filter(isAvailable).length;
  const soldOut = t.state === "open" && available === 0;

  return (
    <article className={`card state-${t.state} ${soldOut ? "is-soldout" : ""}`}>
      <div className="card-head">
        <div className="card-title">
          <span className={`chain chain-${t.source}`}>{SOURCE_NAME[t.source]}</span>
          <h2>{t.movieKeyword}</h2>
          <p className="where">
            {t.cinema} · {t.screenKeyword}
          </p>
        </div>
        <span className={`badge ${soldOut ? "badge-soldout" : `badge-${t.state}`}`}>
          {soldOut ? "전 회차 매진" : t.busy ? "서버 혼잡" : STATE_LABEL[t.state]}
        </span>
      </div>

      {t.state === "open" && (
        <>
          <p className="summary">
            회차 {showings.length}개 중 예매 가능 <strong>{available}</strong>개
          </p>
          {byDate.map(([date, list]) => (
            <section key={date} className="day">
              <h3>{formatDate(date)}</h3>
              <ul className="slots">
                {list.map((s) => (
                  <Slot key={s.key} s={s} isNew={newKeys.has(s.key)} />
                ))}
              </ul>
            </section>
          ))}
        </>
      )}

      {t.state === "waiting" && (
        <p className="summary">
          아직 {t.screenKeyword} 회차가 없습니다.
          {!!t.otherScreens && (
            <span className="hint">
              {" "}
              다른 상영관에 {t.otherScreens}회차가 열려 있어서 곧 열릴 수 있습니다.
            </span>
          )}
        </p>
      )}

      {t.state === "error" && (
        <p className="summary is-error">
          {t.busy
            ? `${SOURCE_NAME[t.source]} 서버가 혼잡해서 확인하지 못했습니다 (${t.errorCount}회 연속). 접속자가 몰린 것이라 예매가 막 열렸을 수도 있습니다.`
            : `${t.errorCount}회 연속 실패: ${t.error}`}
        </p>
      )}

      {t.state === "disabled" && (
        <p className="summary muted">{t.note || "감시가 꺼져 있습니다."}</p>
      )}

      {(t.state !== "disabled" || t.note) && (
        <a className="book" href={t.bookingUrl} target="_blank" rel="noreferrer">
          {SOURCE_NAME[t.source]} 예매 페이지 열기
        </a>
      )}
    </article>
  );
}

function Slot({ s, isNew }: { s: Showing; isNew: boolean }) {
  const ok = isAvailable(s);
  return (
    <li className={`slot ${ok ? "" : "is-sold"} ${isNew ? "is-new" : ""}`}>
      <span className="time">{s.start}</span>
      <span className="seats">
        {ok ? `잔여 ${s.remaining ?? "?"}석` : "매진"}
      </span>
      {isNew && <span className="new">NEW</span>}
    </li>
  );
}

function isAvailable(s: Showing) {
  return s.bookable && s.remaining !== 0;
}

function groupByDate(list: Showing[]): [string, Showing[]][] {
  const map = new Map<string, Showing[]>();
  for (const s of [...list].sort((a, b) => (a.date + a.start).localeCompare(b.date + b.start))) {
    map.set(s.date, [...(map.get(s.date) ?? []), s]);
  }
  return [...map.entries()];
}

function RefreshIcon({ spinning }: { spinning: boolean }) {
  return (
    <svg
      className={spinning ? "spin" : ""}
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M21 12a9 9 0 1 1-2.64-6.36" />
      <path d="M21 3v6h-6" />
    </svg>
  );
}
