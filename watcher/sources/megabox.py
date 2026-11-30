"""메가박스 지점별 상영 시간표.

예매 화면이 호출하는 내부 API를 그대로 사용한다.
POST https://www.megabox.co.kr/on/oh/ohc/Brch/schedulePage.do
  - brchNo: 지점 번호 (목동 = 1581)
  - playDe: 상영일 YYYYMMDD
응답의 megaMap.movieFormList 한 항목이 회차 하나다.
"""
from __future__ import annotations

import html
from datetime import datetime, timedelta, timezone

from ..http import post_json
from ..models import Showing

URL = "https://www.megabox.co.kr/on/oh/ohc/Brch/schedulePage.do"
KST = timezone(timedelta(hours=9))


def fetch(cinema: dict, date: str) -> list[Showing]:
    brch_no = cinema["brchNo"]
    play_de = date.replace("-", "")
    today = datetime.now(KST).strftime("%Y%m%d")
    data = post_json(
        URL,
        {
            "masterType": "brch",
            "detailType": "area",
            "brchNo": brch_no,
            "brchNo1": brch_no,
            "firstAt": "N",
            "crtDe": today,
            "playDe": play_de,
        },
    )
    items = (data.get("megaMap") or {}).get("movieFormList") or []
    result = []
    for x in items:
        screen = html.unescape(x.get("theabExpoNm") or "")
        result.append(
            Showing(
                source="megabox",
                cinema=cinema["name"],
                movie=html.unescape(x.get("movieNm") or ""),
                screen=screen,
                screen_type=screen,  # 메가박스는 상영관 이름에 Dolby 등이 들어 있다
                date=date,
                start=x.get("playStartTime") or "",
                remaining=x.get("restSeatCnt"),
                total=x.get("totSeatCnt"),
                bookable=x.get("bokdAbleAt") == "Y",
            )
        )
    return result
