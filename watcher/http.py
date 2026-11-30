"""표준 라이브러리만 쓰는 작은 HTTP 헬퍼. GitHub Actions에서 설치 없이 돌리기 위함."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/130.0 Safari/537.36"
)


def _request(req: urllib.request.Request, retries: int = 2, timeout: int = 20) -> bytes:
    last: Exception | None = None
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                return res.read()
        except Exception as e:  # 네트워크 오류는 잠깐 쉬고 재시도
            last = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"요청 실패: {req.full_url} ({last})")


def post_json(url: str, body: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"User-Agent": UA, "Content-Type": "application/json; charset=UTF-8"},
        method="POST",
    )
    return json.loads(_request(req))


def post_form(url: str, fields: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=urllib.parse.urlencode(fields).encode(),
        headers={"User-Agent": UA, "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    return json.loads(_request(req))
