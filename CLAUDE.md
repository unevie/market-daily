# 코스피 데일리 (개인투자자용 아침 브리핑)

## 매 세션 시작 시
- docs/content-rules.md, docs/scoreboard.md를 먼저 읽는다.
- 오늘 판 작업이면 3장 워크플로 순서를 그대로 따른다
  (데이터 수집 → 유튜브 9개 채널 → 분해 모형 → HTML 갱신 → 채점 → 검수 → 게시와 기록).
  단계마다 결과를 data/daily/YYYY-MM-DD.json에 남긴다.

## 절대 규칙
- 숫자는 오늘 웹에서 직접 확인한 것만 쓴다. 기억이나 짐작으로 채우지 않는다.
- 매체별 수치가 다르면 대표값 하나를 쓰고 나머지는 각주에 적는다. 추정치는 '추정'으로 표시한다.
- 특정 종목 매수·매도 권유 표현 금지. '관찰 포인트'로 쓴다.
- 유튜버·연구원 발언은 확인한 출처만, 의역으로, 직접 인용은 15단어 미만·출처당 1개.
- 주체별 속마음은 '가상의 1인칭 독백, 실제 발언 아님' 표시를 유지한다.
- 제목·헤딩·이메일 제목에 이모지를 쓰지 않는다.
- 한국 관례: 상승 빨강(--up), 하락 파랑(--dn).
- API 키는 저장소에 두지 않는다(GitHub Secrets 또는 로컬 환경변수).

## 도구
- 분해: `python3 model/decompose.py --date YYYY-MM-DD [--sox-prev 4.24] [--forecast --sox-last -3.07] [--refit]`
  - 계수는 작업지시서 값(0.12 / 0.93 / 0.39, SOXX = 0.05 + 2.18·S&P). 월 1회 `--refit`으로 확인.
  - SOXX 당일 값이 없으면 필라델피아 반도체지수 등락률을 `--sox-*`로 넣고 지면에 '추정' 표시.
- 렌더 검사: `node scripts/check_render.js` (Playwright 필요: `npm i -D playwright && npx playwright install chromium`)
- data/raw/prices.csv: date,kospi,spx,soxx. 원천은 구글 시트 '코스피 변수 영향도 백데이터'의 '원시시세' 탭
  (시트 커넥터로 갱신). 원/달러·IEF·VIX·삼성전자·SK하이닉스 열은 아직 옮기지 않았다.

## 산출물
- site/index.html 갱신 → scripts/check_render.js 통과 → editions/에 스냅숏 → 커밋
- site/index.html은 내용 블록만 바꾸고 레이아웃·CSS·스크립트 구조는 유지한다
  (PTS 하루 경로, CAL 일정, QZ 1분 공부, D 2년 종가 배열).
- 게시: Claude 아티팩트 slug 2914c5c8-ce8d-45ae-addb-6ec68fd6dc59,
  shared_live "public", artifact_title "코스피 데일리 마감판", base_version은 직전 게시 버전.
  게시와 이메일 발송은 사용자가 그날 요청했을 때만 한다.
- 커밋 메시지: "edition: YYYY-MM-DD 아침판"
