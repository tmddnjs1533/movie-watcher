from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Showing:
    """영화관 사이트에서 가져온 상영 회차 하나."""

    source: str          # megabox | lotte | cgv
    cinema: str          # 지점 이름
    movie: str           # 영화 제목
    screen: str          # 상영관 이름 (예: "DOLBY VISION+ATMOS", "1관")
    screen_type: str     # 상영관 종류 (예: "수퍼플렉스", "DOLBY VISION+ATMOS")
    date: str            # YYYY-MM-DD
    start: str           # HH:MM
    remaining: int | None
    total: int | None
    bookable: bool

    @property
    def key(self) -> str:
        """회차를 구분하는 고유 키. 이전 실행 결과와 비교할 때 사용한다."""
        return f"{self.source}|{self.cinema}|{self.date}|{self.screen}|{self.start}|{self.movie}"

    def to_dict(self) -> dict:
        return {**asdict(self), "key": self.key}


def normalize(text: str) -> str:
    """공백, 문장부호, 대소문자 차이를 없애서 키워드 비교를 쉽게 만든다.
    예: "듄: 파트 3" -> "듄파트3", "Dolby Vision+Atmos" -> "dolbyvisionatmos"
    """
    return "".join(ch for ch in text if ch.isalnum()).lower()


def matches(text: str, keyword: str) -> bool:
    return normalize(keyword) in normalize(text)
