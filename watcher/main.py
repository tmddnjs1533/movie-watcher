"""한 번 실행하면 모든 대상을 확인하고, 이전 결과와 비교해서 바뀐 점을 알린다.

GitHub Actions가 5분마다 이 파일을 실행한다.
  python -m watcher.main

알림 종류
  1. 예매 오픈 (high)  : 목표 영화 + 목표 지점 + 목표 상영관 회차가 새로 생김
  2. 신호 (default)    : 목표 지점에 목표 영화가 처음 보임 (특별관이 아니어도)
                         → 특별관 오픈이 가까워졌다는 신호로 쓸 수 있다
  3. 오류 (low)        : 같은 대상이 연속으로 실패할 때 3번째에 한 번만 알림
"""
from __future__ import annotations

import json
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import notify
from .http import SiteBusy
from .models import Showing, matches
from .sources import lotte, megabox

ROOT = Path(__file__).resolve().parent.parent
TARGETS = ROOT / "targets.json"
STATE = ROOT / "data" / "state.json"
STATUS = ROOT / "data" / "status.json"  # React 대시보드가 읽을 파일
KST = timezone(timedelta(hours=9))
ERROR_NOTIFY_AFTER = 3

BOOKING_URL = {
    "megabox": "https://www.megabox.co.kr/booking",
    "lotte": "https://www.lottecinema.co.kr/NLCHS/Ticketing",
    "cgv": "https://www.cgv.co.kr/",
}


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def fetch_target(target: dict, date: str) -> list[Showing]:
    src, cinema = target["source"], target["cinema"]
    if src == "megabox":
        return megabox.fetch(cinema, date)
    if src == "lotte":
        return lotte.fetch(cinema, date)
    raise ValueError(f"알 수 없는 source: {src}")


def check_target(target: dict, dates: list[str]) -> tuple[list[Showing], list[Showing]]:
    """(목표 회차, 목표 영화의 모든 회차) 를 돌려준다."""
    hits, movie_all = [], []
    for date in dates:
        for s in fetch_target(target, date):
            if not matches(s.movie, target["movieKeyword"]):
                continue
            movie_all.append(s)
            if matches(s.screen_type, target["screenKeyword"]) or matches(s.screen, target["screenKeyword"]):
                hits.append(s)
        time.sleep(0.5)  # 사이트에 부담을 주지 않도록 요청 사이에 쉰다
    return hits, movie_all


def fmt(s: Showing) -> str:
    seats = f" 잔여 {s.remaining}/{s.total}" if s.total else ""
    sold = "" if s.bookable and s.remaining != 0 else " (매진/마감)"
    return f"{s.date[5:]} {s.start} {s.screen}{seats}{sold}"


def run() -> int:
    config = load_json(TARGETS, None)
    state = load_json(STATE, {"seen": {}, "signals": {}, "errors": {}})
    first_run = not state["seen"]
    now = datetime.now(KST).isoformat(timespec="seconds")
    status = {"checkedAt": now, "targets": []}
    busy_notified: set[str] = set()

    for target in config["targets"]:
        tid = target["id"]
        entry = {
            "id": tid,
            "label": target["label"],
            "source": target["source"],
            "cinema": target["cinema"]["name"],
            "movieKeyword": target["movieKeyword"],
            "screenKeyword": target["screenKeyword"],
            "bookingUrl": BOOKING_URL[target["source"]],
            "enabled": target.get("enabled", True),
            "note": target.get("note"),
        }
        status["targets"].append(entry)
        if not entry["enabled"]:
            entry["state"] = "disabled"
            continue

        try:
            hits, movie_all = check_target(target, config["dates"])
        except Exception as e:
            count = state["errors"].get(tid, 0) + 1
            state["errors"][tid] = count
            busy = isinstance(e, SiteBusy)
            entry.update(state="error", error=str(e), errorCount=count, busy=busy)
            print(f"[error] {tid}: {e}", file=sys.stderr)
            if count == ERROR_NOTIFY_AFTER:
                if busy:
                    # 같은 영화관의 여러 지점이 동시에 혼잡이면 알림은 한 번만 보낸다
                    if target["source"] not in busy_notified:
                        busy_notified.add(target["source"])
                        notify.send(
                            f"[혼잡] {target['cinema']['name']} 서버 접속자 폭주",
                            f"{count}회 연속(약 {count * 5}분) 혼잡 페이지만 응답합니다.\n"
                            "예매가 막 열렸을 수 있으니 앱에서 직접 확인해 보세요.",
                            "default",
                            BOOKING_URL[target["source"]],
                        )
                else:
                    notify.send(f"확인 실패: {target['label']}", f"{count}회 연속 실패\n{e}", "low")
            continue

        state["errors"].pop(tid, None)
        seen = set(state["seen"].get(tid, []))
        new_hits = [s for s in hits if s.key not in seen]
        state["seen"][tid] = sorted(seen | {s.key for s in hits})

        entry.update(
            state="open" if hits else "waiting",
            showings=[s.to_dict() for s in sorted(hits, key=lambda s: (s.date, s.start))],
            otherScreens=len(movie_all) - len(hits),
        )

        # 1. 예매 오픈 알림
        if new_hits:
            lines = "\n".join(fmt(s) for s in sorted(new_hits, key=lambda s: (s.date, s.start))[:15])
            more = f"\n외 {len(new_hits) - 15}건" if len(new_hits) > 15 else ""
            title = ("[감시 시작] 이미 열려 있음: " if first_run else "[예매 오픈] ") + target["label"]
            notify.send(title, lines + more, "high", BOOKING_URL[target["source"]])

        # 2. 신호 알림: 지점에 영화가 처음 보였을 때 한 번만
        if movie_all and not hits and not state["signals"].get(tid):
            screens = sorted({s.screen_type or s.screen for s in movie_all})
            notify.send(
                f"[신호] {target['cinema']['name']}에 영화가 올라옴",
                f"{target['movieKeyword']} 회차 {len(movie_all)}건 (상영관: {', '.join(screens)})\n"
                f"아직 {target['screenKeyword']} 회차는 없습니다.",
                "default",
                BOOKING_URL[target["source"]],
            )
        if movie_all:
            state["signals"][tid] = True

    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    STATUS.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({t["id"]: t["state"] for t in status["targets"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(run())
