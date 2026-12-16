"""코스피 등락 분해: ① 글로벌(S&P500) · ③ 반도체 공급망(반도체 초과분) · 국내 몫.

모형 (작업지시서 3장)
  코스피_t      = 0.12 + 0.93 * S&P500_{t-1} + 0.39 * 반도체초과분_{t-1} + 국내 몫_t
  반도체초과분 = SOXX - (0.05 + 2.18 * S&P500)

- t-1은 '한국 거래일 t 직전의 미국 거래일'(밤사이 미국)이다.
- 계수 추정은 일간 로그 수익률(%), 하루 분해 표시는 단순 등락률(%)로 한다.
- 상수항 0.12는 국내 몫에 넣는다(지면의 막대는 글로벌·반도체·국내 셋뿐).
- SOXX가 없는 날은 --sox로 필라델피아 반도체지수 등락률(%)을 넣고 '추정'으로 표시한다.

사용 예
  python3 kospi/model/decompose.py --date 2026-12-14 --sox-prev 4.24
  python3 kospi/model/decompose.py --date 2026-12-14 --refit
  python3 kospi/model/decompose.py --forecast --sox-last -3.07
표준 라이브러리만 쓴다.
"""
import argparse
import csv
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]  # market-daily/
PRICES = REPO / "shared" / "data" / "raw" / "prices.csv"

# 작업지시서 3장 계수 (2024.12.02~2026.12.11, 493거래일)
COEF = {"c": 0.12, "b_spx": 0.93, "b_semi": 0.39, "a_sox": 0.05, "beta_sox": 2.18}
FOREIGN_LED = {"spx": 1.5, "excess": 2.0}  # 해외 주도일 조건 (%)
FIT_START, FIT_END = "2024-12-02", "2026-12-11"


def load(path=PRICES):
    cols = {"kospi": {}, "spx": {}, "soxx": {}}
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            for k in cols:
                if row[k]:
                    cols[k][row["date"]] = float(row[k])
    return cols


def returns(series, log=False):
    ds = sorted(series)
    out = {}
    for p, d in zip(ds, ds[1:]):
        r = series[d] / series[p]
        out[d] = 100 * (math.log(r) if log else r - 1)
    return out


def prev_us(date, us_dates):
    """한국 거래일 date 직전(엄격히 이전)의 미국 거래일."""
    best = None
    for d in us_dates:
        if d < date:
            best = d
        else:
            break
    return best


def ols(y, xs):
    """y = b0 + b1 x1 + ... 최소제곱. 정규방정식을 가우스 소거로 푼다."""
    n, k = len(y), len(xs) + 1
    X = [[1.0] + [x[i] for x in xs] for i in range(n)]
    A = [[sum(X[r][i] * X[r][j] for r in range(n)) for j in range(k)] for i in range(k)]
    b = [sum(X[r][i] * y[r] for r in range(n)) for i in range(k)]
    for i in range(k):
        p = max(range(i, k), key=lambda r: abs(A[r][i]))
        A[i], A[p], b[i], b[p] = A[p], A[i], b[p], b[i]
        for r in range(i + 1, k):
            f = A[r][i] / A[i][i]
            A[r] = [a - f * c for a, c in zip(A[r], A[i])]
            b[r] -= f * b[i]
    beta = [0.0] * k
    for i in reversed(range(k)):
        beta[i] = (b[i] - sum(A[i][j] * beta[j] for j in range(i + 1, k))) / A[i][i]
    fit = [sum(bj * xj for bj, xj in zip(beta, X[r])) for r in range(n)]
    ybar = sum(y) / n
    r2 = 1 - sum((a - f) ** 2 for a, f in zip(y, fit)) / sum((a - ybar) ** 2 for a in y)
    return beta, r2


def refit(cols, start=FIT_START, end=FIT_END):
    ks, sp, sx = (returns(cols[k], log=True) for k in ("kospi", "spx", "soxx"))
    us = sorted(set(sp) & set(sx))
    (a, beta), r2_sox = ols([sx[d] for d in us], [[sp[d] for d in us]])
    ex = {d: sx[d] - (a + beta * sp[d]) for d in us}
    y, x1, x2 = [], [], []
    for d in sorted(ks):
        if not (start <= d <= end):
            continue
        u = prev_us(d, us)
        if u is None:
            continue
        y.append(ks[d]); x1.append(sp[u]); x2.append(ex[u])
    (c, b1, b2), r2 = ols(y, [x1, x2])
    return {"c": c, "b_spx": b1, "b_semi": b2, "a_sox": a, "beta_sox": beta,
            "n": len(y), "r2": r2, "r2_sox": r2_sox}


def split(kospi, spx, sox, coef=COEF):
    excess = sox - (coef["a_sox"] + coef["beta_sox"] * spx)
    g = coef["b_spx"] * spx
    s = coef["b_semi"] * excess
    led = abs(spx) >= FOREIGN_LED["spx"] or abs(excess) >= FOREIGN_LED["excess"]
    out = {"spx": spx, "sox": sox, "excess": excess, "global": g, "semi": s,
           "expected": coef["c"] + g + s, "foreign_led": led}
    if kospi is not None:
        out["kospi"] = kospi
        out["domestic"] = kospi - g - s  # 상수항 포함
    return out


def day(cols, date, sox_override=None, coef=COEF):
    ks, sp, sx = (returns(cols[k]) for k in ("kospi", "spx", "soxx"))
    u = prev_us(date, sorted(sp))
    sox = sox_override if sox_override is not None else sx[u]
    r = split(ks[date], sp[u], sox, coef)
    r.update(date=date, us_date=u, sox_source="SOX 지수(추정)" if sox_override is not None else "SOXX")
    return r


def forecast(cols, sox_override=None, coef=COEF):
    sp, sx = returns(cols["spx"]), returns(cols["soxx"])
    u = sorted(sp)[-1]
    sox = sox_override if sox_override is not None else sx[u]
    r = split(None, sp[u], sox, coef)
    r.update(us_date=u, sox_source="SOX 지수(추정)" if sox_override is not None else "SOXX")
    return r


def fmt(x):
    return f"{x:+.2f}".replace("-", "−")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default="2026-12-14", help="분해할 한국 거래일")
    ap.add_argument("--sox-prev", type=float, help="그 전날 밤 반도체 등락률(%%) 대체값")
    ap.add_argument("--sox-last", type=float, help="최근 미국 밤 반도체 등락률(%%) 대체값(예상치용)")
    ap.add_argument("--refit", action="store_true", help="prices.csv로 계수를 다시 추정해 함께 보인다")
    ap.add_argument("--forecast", action="store_true", help="최근 미국 마감으로 오늘 예상치")
    a = ap.parse_args()
    cols = load()

    coefs = [("작업지시서 계수", COEF)]
    if a.refit:
        rf = refit(cols)
        print(f"[재추정] n={rf['n']}  코스피 = {rf['c']:.3f} + {rf['b_spx']:.3f}·S&P + "
              f"{rf['b_semi']:.3f}·초과분  (R²={rf['r2']:.3f});  "
              f"SOXX = {rf['a_sox']:.3f} + {rf['beta_sox']:.3f}·S&P")
        coefs.append(("재추정 계수", rf))

    for name, c in coefs:
        r = day(cols, a.date, a.sox_prev, c)
        print(f"\n[{name}] {r['date']} 코스피 {fmt(r['kospi'])}%  (미국 {r['us_date']}: "
              f"S&P {fmt(r['spx'])}%, 반도체 {fmt(r['sox'])}% {r['sox_source']}, 초과분 {fmt(r['excess'])}%)")
        print(f"  ① 글로벌        {fmt(r['global'])} %p")
        print(f"  ③ 반도체 공급망 {fmt(r['semi'])} %p")
        print(f"  국내 몫          {fmt(r['domestic'])} %p  (상수항 {c['c']:.2f} 포함)")
        print(f"  해외 주도일: {'예' if r['foreign_led'] else '아니오'}")
        if a.forecast:
            f = forecast(cols, a.sox_last, c)
            print(f"  오늘 예상(미국 {f['us_date']}): {fmt(f['expected'])}%  = {c['c']:.2f} "
                  f"{fmt(f['global'])}(S&P {fmt(f['spx'])}) {fmt(f['semi'])}(초과분 {fmt(f['excess'])}, {f['sox_source']})")


if __name__ == "__main__":
    main()
