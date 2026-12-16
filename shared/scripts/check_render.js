// 1280px·390px에서 site/index.html을 렌더해 스크립트 오류와 가로 넘침을 확인한다.
// 사용: npm i -D playwright && npx playwright install chromium
//       node shared/scripts/check_render.js [html 경로]   (기본: kospi/site/index.html)
// 통과하면 종료 코드 0, 문제가 있으면 1.
const path = require('path');
const { chromium } = require('playwright');

const file = path.resolve(process.argv[2] || path.join(__dirname, '..', '..', 'kospi', 'site', 'index.html'));
const WIDTHS = [1280, 390];

// 브라우저 안에서 실행: 문서 폭이 뷰포트를 넘는지, 넘게 만드는 요소가 무엇인지
const probe = () => {
  const vw = document.documentElement.clientWidth;
  const sw = document.documentElement.scrollWidth;
  const offenders = [];
  for (const el of document.body.querySelectorAll('*')) {
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (el.closest('.scroll, .jump, dialog')) continue; // 의도된 가로 스크롤 영역
    if (r.right > vw + 1 || r.left < -1) {
      offenders.push(`${el.tagName.toLowerCase()}${el.id ? '#' + el.id : ''}${el.className && typeof el.className === 'string' ? '.' + el.className.split(' ').join('.') : ''} [${Math.round(r.left)}..${Math.round(r.right)}]`);
      if (offenders.length >= 8) break;
    }
  }
  return { vw, sw, offenders };
};

(async () => {
  const browser = await chromium.launch();
  let failed = false;
  for (const width of WIDTHS) {
    const page = await browser.newPage({ viewport: { width, height: 900 } });
    const errors = [];
    page.on('pageerror', e => errors.push('pageerror: ' + e.message));
    page.on('console', m => { if (m.type() === 'error' && !/Failed to load resource/.test(m.text())) errors.push('console: ' + m.text()); });
    await page.goto('file://' + file, { waitUntil: 'load' });
    await page.waitForTimeout(500);
    // 추세 대화상자도 열어서 그려 본다
    await page.click('#openTrend').catch(e => errors.push('openTrend: ' + e.message));
    await page.waitForTimeout(300);
    const dlgOk = await page.evaluate(() => document.querySelector('#tsvg').innerHTML.length > 0);
    await page.keyboard.press('Escape');
    const r = await page.evaluate(probe);
    const overflow = r.sw > r.vw + 1 || r.offenders.length > 0;
    const ok = !errors.length && !overflow && dlgOk;
    console.log(`${ok ? 'PASS' : 'FAIL'} ${width}px  scrollWidth=${r.sw} viewport=${r.vw}  errors=${errors.length}  trendChart=${dlgOk ? 'drawn' : 'empty'}`);
    errors.forEach(e => console.log('   ' + e));
    r.offenders.forEach(o => console.log('   overflow: ' + o));
    if (!ok) failed = true;
    await page.close();
  }
  await browser.close();
  process.exit(failed ? 1 : 0);
})();
