"""ntfy(https://ntfy.sh) 푸시 알림.

휴대폰에 ntfy 앱을 설치하고 NTFY_TOPIC 과 같은 이름의 주제를 구독하면 된다.
주제 이름을 아는 사람은 누구나 알림을 받을 수 있으므로 길고 무작위로 정한다.
JSON 방식으로 보내서 한글 제목도 별도 인코딩 없이 전송된다.
"""
from __future__ import annotations

import json
import os
import urllib.request

PRIORITY = {"min": 1, "low": 2, "default": 3, "high": 4, "max": 5}


def send(title: str, message: str, priority: str = "default", click: str | None = None) -> None:
    topic = os.environ.get("NTFY_TOPIC")
    server = os.environ.get("NTFY_SERVER", "https://ntfy.sh")
    if not topic:
        print(f"[notify:dry-run] ({priority}) {title}\n{message}\n")
        return
    body = {
        "topic": topic,
        "title": title,
        "message": message,
        "priority": PRIORITY[priority],
        "tags": ["movie_camera"],
    }
    if click:
        body["click"] = click
    req = urllib.request.Request(
        server,
        data=json.dumps(body, ensure_ascii=False).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as res:
        res.read()
