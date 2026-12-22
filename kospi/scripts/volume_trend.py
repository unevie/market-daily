#!/usr/bin/env python3
"""지면 '최근 5거래일' 칸 아래 코스피 거래량 막대(div.vol5)를 volume.csv로 다시 그린다.

사용: python3 kospi/scripts/volume_trend.py [--html kospi/site/index.html]
lead5 칸의 날짜(MM/DD)를 읽어 같은 날의 kospi_volume을 막대로 넣는다. 값이 없으면 '미확인'.
"""
import argparse, csv, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
CSS = ('.vol5{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;margin-top:6px;align-items:end}'
       '.vol5 div{display:flex;flex-direction:column;align-items:center;justify-content:flex-end;height:64px;font-size:12px;font-variant-numeric:tabular-nums}'
       '.vol5 i{display:block;width:60%;min-height:2px;border-radius:3px 3px 0 0;background:var(--sub);opacity:.45}'
       '.vol5 div.now i{background:var(--ink);opacity:1}'
       '.vol5 b{font-size:12px;margin-top:3px}'
       '.vol5h{display:flex;justify-content:space-between;margin-top:10px;font-size:12px;color:var(--sub)}')

def fmt(v):
    return f'{v/1e8:.2f}억'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--html', default='kospi/site/index.html')
    a = ap.parse_args()
    p = ROOT / a.html
    s = p.read_text(encoding='utf-8')
    vol = {}
    with open(ROOT / 'kospi/data/volume.csv', encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r['kospi_volume']:
                vol[r['date'][5:].replace('-', '/')] = int(r['kospi_volume'])
    # 이전에 넣은 막대 줄(<!--vol5--> ~ <!--/vol5-->)만 지운다
    s = re.sub(r'\n<!--vol5-->.*?<!--/vol5-->', '', s, flags=re.S)
    m = re.search(r'<div class="lead5">(.*?)\n</div>', s, re.S)
    cells = re.findall(r'<div( class="now")?><span class="tag">(\d\d/\d\d)</span>', m.group(1))
    # 예전 형식(칸 안 small) 제거
    block = re.sub(r'<small>[^<]*억주</small>|<small>미확인</small>', '', m.group(0))
    vals = [vol.get(d) for _, d in cells]
    top = max([v for v in vals if v] or [1])
    cols = []
    for (now, d), v in zip(cells, vals):
        if v:
            cols.append(f'<div{now}><i style="height:{max(4, round(v / top * 48))}px"></i><b>{fmt(v)}</b></div>')
        else:
            cols.append(f'<div{now}><b class="muted">미확인</b></div>')
    chg = ''
    if len(vals) >= 2 and vals[-1] and vals[-2]:
        pct = (vals[-1] / vals[-2] - 1) * 100
        chg = f'{cells[-1][1]} 전일 대비 {pct:+.0f}%'.replace('-', '−')
    new = (block + '\n<!--vol5-->\n<div class="vol5h"><span>코스피 거래량 흐름</span><span>' + chg + '</span></div>'
           '\n<div class="vol5" role="img" aria-label="최근 5거래일 코스피 거래량 '
           + ', '.join(f'{d} {fmt(v)}주' if v else f'{d} 미확인' for (_, d), v in zip(cells, vals)) + '">\n'
           + '\n'.join(cols) + '\n</div>\n<!--/vol5-->')
    s = s.replace(m.group(0), new, 1)
    s = re.sub(r'\n\.lead5 div small\{[^}]*\}', '', s)
    if '.vol5{' not in s:
        s = s.replace('.lead5 div.now{outline:2px solid var(--ink)}', '.lead5 div.now{outline:2px solid var(--ink)}\n' + CSS, 1)
    p.write_text(s, encoding='utf-8')
    print(' / '.join(f'{d} {fmt(v) if v else "미확인"}' for (_, d), v in zip(cells, vals)), chg)

if __name__ == '__main__':
    main()
