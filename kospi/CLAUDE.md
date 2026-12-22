# 코스피 데일리 (개인투자자용 아침 브리핑)

최상위 CLAUDE.md의 공통 규칙을 함께 따른다. 이 폴더의 경로는 저장소 최상위 기준으로 적는다.

## 매 세션 시작 시
- kospi/docs/content-rules.md, kospi/docs/scoreboard.md를 먼저 읽는다.
- 오늘 판 작업이면 작업지시서 3장 워크플로 순서를 그대로 따른다
  (데이터 수집 → 유튜브 9개 채널 → 분해 모형 → HTML 갱신 → 채점 → 검수 → 게시와 기록).
  단계마다 결과를 kospi/data/daily/YYYY-MM-DD.json에 남긴다.

## 이 판만의 규칙
- 주체별 속마음은 '가상의 1인칭 독백, 실제 발언 아님' 표시를 유지한다.

## 도구
- 분해: `python3 kospi/model/decompose.py --date YYYY-MM-DD [--sox-prev 4.24] [--forecast --sox-last -3.07] [--refit]`
  - 계수는 작업지시서 값(0.12 / 0.93 / 0.39, SOXX = 0.05 + 2.18·S&P). 월 1회 `--refit`으로 확인.
  - SOXX 당일 값이 없으면 필라델피아 반도체지수 등락률을 `--sox-*`로 넣고 지면에 '추정' 표시.
- 유튜브 최신 영상: `python3 kospi/scripts/youtube_latest.py --since <발행일-3일> --per 0 --save` (채널 RSS, 키 불필요)
  → `python3 kospi/scripts/youtube_embed.py --date YYYY-MM-DD` 로 지면 채널별 3일 목록(const YT) 갱신
- 거래량 막대: volume.csv 갱신 뒤 `python3 kospi/scripts/volume_trend.py` (5거래일 칸 아래 div.vol5)
- 렌더 검사: `node shared/scripts/check_render.js kospi/site/index.html`

## 산출물
- kospi/site/index.html 갱신 → 렌더 검사 통과 → kospi/editions/에 스냅숏 → 커밋
- kospi/site/index.html은 내용 블록만 바꾸고 레이아웃·CSS·스크립트 구조는 유지한다
  (PTS 하루 경로, CAL 일정, QZ 1분 공부, D 2년 종가 배열, YT 채널별 3일 영상 목록).
- 게시: Claude 아티팩트 slug 2914c5c8-ce8d-45ae-addb-6ec68fd6dc59,
  shared_live "public", artifact_title "코스피 데일리 마감판", base_version은 직전 게시 버전.
- 커밋 메시지: "kospi: YYYY-MM-DD 아침판"

## 자동 제작 (평일 아침판, 토요일 주간판, 일요일 휴무)
- 07:30 전 완료가 목표라 06:10 KST에 시작한다. 토요일은 클라우드 예약 작업 '코스피 주간판'이 kospi/ops/weekly-task.md대로 만든다.
- 클라우드 예약 작업 '코스피 데일리 아침판'(평일 06:10 KST)이 kospi/ops/cowork-daily-task.md를 읽어 그대로 제작·게시한다.
  지시문 파일을 고쳐 push하면 다음 실행부터 반영된다.
- 마켓 데일리 웹앱 코스피 탭은 kospi/site/index.html 전체를 그대로 보여 주고, 지난 호는 kospi/editions/에서 연다.
- kospi/data/feed.json: 웹앱 지난 호 목록용 요약. 최신 항목이 맨 앞이고,
  항목 형식은 2026-12-15 항목과 같다. 데일리 브리프 앱(unevie/daily-brief)과는 별개다.
