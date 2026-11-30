# movie-watcher

12월 16일 개봉하는 '듄: 파트 3'와 '어벤져스: 둠스데이'의 특별관 예매 오픈을 5분마다 확인하고,
새 회차가 열리면 휴대폰으로 푸시 알림(ntfy)을 보낸다.

| 대상 | 방식 | 상태 |
|---|---|---|
| 듄: 파트 3 / 메가박스 목동 DOLBY VISION+ATMOS | 내부 JSON API | 동작 확인 |
| 둠스데이 / 롯데시네마 광명아울렛 수퍼플렉스(1관) | 내부 JSON API | 동작 확인 |
| 둠스데이 / 롯데시네마 월드타워 수퍼플렉스(21관) | 내부 JSON API | 동작 확인 |
| 둠스데이 / CGV 용산아이파크몰 IMAX | 크롤링하지 않음 | CGV 앱 알림·커뮤니티로 확인 |

## 구조

```
targets.json             감시 대상 (영화 키워드, 지점, 상영관 키워드, 날짜)
watcher/main.py          한 번 실행 → 확인 → 이전 상태와 비교 → 알림 → data/ 저장
watcher/sources/*.py     영화관별 수집기 (megabox, lotte)
watcher/notify.py        ntfy 푸시
data/state.json          이미 알린 회차 목록 (중복 알림 방지)
data/status.json         현재 상태 (React 대시보드가 읽을 파일)
.github/workflows/watch.yml  5분마다 크롤러 실행
.github/workflows/pages.yml  대시보드를 GitHub Pages 에 배포
dashboard/               React PWA 대시보드 (Vite + TypeScript)
```

## 로컬 실행

```bash
python3 -m watcher.main                      # NTFY_TOPIC 이 없으면 알림을 콘솔에만 출력
NTFY_TOPIC=내-주제-이름 python3 -m watcher.main
```

크롤러는 외부 라이브러리 없이 Python 표준 라이브러리만 사용한다.

대시보드 개발 서버 (`../data/status.json` 을 `/status.json` 으로 내려준다):

```bash
cd dashboard && npm install && npm run dev
```

## 배포 (GitHub Actions)

1. 휴대폰에 ntfy 앱 설치 → 길고 무작위인 주제 이름으로 구독 (예: `tickets-8f3k2q9x...`)
2. GitHub에 **공개** 저장소로 올린다. 비공개 저장소는 월 2,000분 제한이라 5분 주기면 초과한다.
3. 저장소 Settings → Secrets and variables → Actions → `NTFY_TOPIC` 추가
4. Actions 탭에서 `watch-tickets` 를 수동 실행해서 첫 알림("감시 시작")이 오는지 확인
5. Settings → Pages → Source 를 **GitHub Actions** 로 바꾸고 `deploy-dashboard` 실행
6. 휴대폰 Chrome 으로 `https://<아이디>.github.io/<저장소>/` 접속 → 메뉴 → **홈 화면에 추가**

대시보드는 `raw.githubusercontent.com` 의 `data/status.json` 을 1분마다 읽는다.
GitHub 쪽 캐시 때문에 최대 5분 정도 늦게 보일 수 있다. 빠른 알림은 ntfy 푸시가 담당한다.

## 알림 종류

- `[감시 시작]` 첫 실행 때 이미 열려 있는 목표 회차
- `[예매 오픈]` 목표 상영관에 새 회차가 생김 (우선순위 높음)
- `[신호]` 목표 지점에 영화가 처음 올라옴. 특별관은 아직 없음 → 곧 열릴 가능성
- `확인 실패` 같은 대상이 3회 연속 실패

## CGV 메모

CGV는 Cloudflare 봇 차단(IP, TLS 지문)과 요청 서명으로 자동 접속을 막고 있다.
이를 우회하는 것은 CGV가 의도적으로 걸어 둔 보호 장치를 속이는 일이라 구현하지 않는다.
대시보드에는 안내 카드만 표시한다.
