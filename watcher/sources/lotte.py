"""롯데시네마 지점별 상영 시간표.

POST https://www.lottecinema.co.kr/LCWS/Ticketing/TicketingData.aspx
  form 필드 paramList 에 JSON 문자열을 넣는다.
  - MethodName: GetPlaySequence
  - cinemaID: "구분|세부구분|지점ID" (광명아울렛 = 1|0002|3025, 월드타워 = 1|0001|1016)
  - representationMovieCode: "" 이면 모든 영화
응답의 PlaySeqs.Items 한 항목이 회차 하나다.
ScreenDivisionNameKR 에 "수퍼플렉스", "광음LED" 같은 특별관 이름이 들어 있다.
BookingSeatCount 는 남은 좌석 수다.
"""
from __future__ import annotations

import json

from ..http import post_form
from ..models import Showing

URL = "https://www.lottecinema.co.kr/LCWS/Ticketing/TicketingData.aspx"


def fetch(cinema: dict, date: str) -> list[Showing]:
    param = {
        "MethodName": "GetPlaySequence",
        "channelType": "HO",
        "osType": "W",
        "osVersion": "Mozilla/5.0",
        "playDate": date,
        "cinemaID": cinema["cinemaId"],
        "representationMovieCode": "",
    }
    data = post_form(URL, {"paramList": json.dumps(param, ensure_ascii=False)})
    items = (data.get("PlaySeqs") or {}).get("Items") or []
    result = []
    for x in items:
        result.append(
            Showing(
                source="lotte",
                cinema=cinema["name"],
                movie=x.get("MovieNameKR") or "",
                screen=x.get("ScreenNameKR") or "",
                screen_type=x.get("ScreenDivisionNameKR") or "",
                date=date,
                start=x.get("StartTime") or "",
                remaining=x.get("BookingSeatCount"),
                total=x.get("TotalSeatCount"),
                bookable=x.get("IsBookingYN") == "Y",
            )
        )
    return result
