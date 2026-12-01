"""표준 라이브러리만 쓰는 작은 HTTP 헬퍼. GitHub Actions에서 설치 없이 돌리기 위함."""
from __future__ import annotations

import html
import json
import time
import urllib.parse
import urllib.request

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)

# 영화관 서버가 붐빌 때 JSON 대신 돌려주는 안내 페이지의 문구
BUSY_MARKERS = ("접속자가 많아", "이용에 불편을 드려")

# 혼잡 페이지는 보통 수 초 안에 풀리므로 조금씩 더 기다리며 다시 시도한다 (총 약 15초)
RETRY_DELAYS = (2, 5, 8)


class SiteBusy(RuntimeError):
    """영화관 서버가 혼잡 안내 페이지를 돌려준 경우."""


def _fetch_json(req: urllib.request.Request, timeout: int = 20) -> dict:
    last: Exception | None = None
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                raw = res.read()
            try:
                return json.loads(raw)
            except ValueError:
                # 안내 페이지의 한글이 &#51217; 같은 HTML 엔티티로 들어 있어서 풀어서 비교한다
                text = html.unescape(raw.decode("utf-8", errors="replace"))
                if any(m in text for m in BUSY_MARKERS):
                    raise SiteBusy("영화관 서버 혼잡 (접속자가 많다는 안내 페이지)") from None
                snippet = " ".join(text.split())[:80]
                raise ValueError(f"JSON 이 아닌 응답: {snippet}") from None
        except Exception as e:  # 네트워크 오류, 혼잡 페이지 모두 잠깐 쉬고 재시도
            last = e
            if attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
    if isinstance(last, SiteBusy):
        raise SiteBusy(f"{last} - {len(RETRY_DELAYS) + 1}회 시도 모두 실패")
    raise RuntimeError(f"요청 실패: {req.full_url} ({last})")


def post_json(url: str, body: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"User-Agent": UA, "Content-Type": "application/json; charset=UTF-8"},
        method="POST",
    )
    return _fetch_json(req)


def post_form(url: str, fields: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(fields).encode(),
        headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    return _fetch_json(req)
