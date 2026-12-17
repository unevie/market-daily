# market-daily (개인투자자용 데일리 브리핑 모음)

판마다 폴더가 따로 있고, 각 폴더의 CLAUDE.md에 그 판의 워크플로와 게시 정보가 있다.
- kospi/  코스피 데일리 아침판 (운영 중)
- us/     미국증시 데일리 (준비 중)
- shared/ 공통 시세 데이터, 렌더 검사 등 공통 스크립트

## 웹앱 (마켓 데일리)
- 저장소 최상위 index.html·sw.js·manifest.webmanifest·icons/가 GitHub Pages 웹앱이다
  (https://unevie.github.io/market-daily/). 데일리 브리프 앱과는 따로 운영한다.
- 판 탭은 그 판의 전체 페이지를 앱 화면에 그대로 띄운다: 최신호 <판>/site/index.html,
  지난 호 <판>/editions/YYYY-MM-DD.html. <판>/data/feed.json은 지난 호 목록(날짜·제목)에만 쓴다.
  새 판은 index.html의 BOARDS에 한 줄 더한다.
- 앱 화면(index.html 등)을 바꾸면 sw.js의 SHELL 버전을 올린다.

## 공통 절대 규칙
- 숫자는 오늘 웹에서 직접 확인한 것만 쓴다. 기억이나 짐작으로 채우지 않는다.
- 매체별 수치가 다르면 대표값 하나를 쓰고 나머지는 각주에 적는다. 추정치는 '추정'으로 표시한다.
- 특정 종목 매수·매도 권유 표현 금지. '관찰 포인트'로 쓴다.
- 유튜버·연구원 발언은 확인한 출처만, 의역으로, 직접 인용은 15단어 미만·출처당 1개.
- 제목·헤딩·이메일 제목에 이모지를 쓰지 않는다.
- 한국 관례: 상승 빨강(--up), 하락 파랑(--dn).
- API 키는 저장소에 두지 않는다(GitHub Secrets 또는 로컬 환경변수).
- 게시와 이메일 발송은 사용자가 그날 요청했을 때만 한다.

## 공통 자료
- shared/data/raw/prices.csv: date,kospi,spx,soxx. 원천은 구글 시트 '코스피 변수 영향도 백데이터'의 '원시시세' 탭
  (시트 커넥터로 갱신). 원/달러·IEF·VIX·삼성전자·SK하이닉스 열은 아직 옮기지 않았다.
  미국판에 필요한 시세도 이 파일에 열을 더해 함께 관리한다.
- 렌더 검사: `node shared/scripts/check_render.js <판>/site/index.html`
  (Playwright 필요: `npm i -D playwright && npx playwright install chromium`)

## 커밋
- 판 이름을 앞에 붙인다: "kospi: YYYY-MM-DD 아침판", "us: YYYY-MM-DD 마감판"
- 공통 파일만 바꾼 커밋은 "shared: ..."
