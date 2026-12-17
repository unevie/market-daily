#!/usr/bin/env python3
"""원화 고유 몫 검증: 기존 분해 모형에 '원화만의 움직임'을 더하면 코스피 설명력이 오르는가.

자료
- shared/data/raw/prices.csv: 코스피(서울 종가), S&P500·SOXX(뉴욕 종가)
- shared/data/raw/fx_fred.csv: FRED 정오(뉴욕) 환율. usdkrw, 달러 광의지수, usdjpy, usdcny, usdtwd

시점
- 코스피 t일의 해외 변수는 t 이전 마지막 뉴욕 거래일(기존 모형과 같음).
- 환율 '동행'(t): 뉴욕 정오 t-1 → t. 서울 장(t)을 포함하므로 코스피와 동시에 움직인다(인과 섞임).
- 환율 '사전'(t-1): 뉴욕 정오 t-2 → t-1. 서울 개장 전에 이미 알려진 값.

원화 고유분 = 원/달러 변화 − (달러 전체 + 아시아 통화)로 설명되는 부분. 표본 전체로 한 번 추정한다.

  python3 kospi/model/test_fx.py
"""
import csv
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def pct(a, b):
    return (a / b - 1) * 100


def ols(X, y):
    """최소제곱. X 각 행 맨 앞에 상수 1을 넣는다. (계수, R², 잔차) 반환."""
    k = len(X[0]) + 1
    A = [[0.0] * k for _ in range(k)]
    v = [0.0] * k
    for xi, yi in zip(X, y):
        z = [1.0] + list(xi)
        for i in range(k):
            v[i] += z[i] * yi
            for j in range(k):
                A[i][j] += z[i] * z[j]
    # 가우스 소거
    M = [row[:] + [v[i]] for i, row in enumerate(A)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(k):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    beta = [M[i][k] / M[i][i] for i in range(k)]
    pred = [beta[0] + sum(b * x for b, x in zip(beta[1:], xi)) for xi in X]
    res = [a - b for a, b in zip(y, pred)]
    my = sum(y) / len(y)
    r2 = 1 - sum(e * e for e in res) / sum((a - my) ** 2 for a in y)
    return beta, r2, res


def predict(beta, X):
    return [beta[0] + sum(b * x for b, x in zip(beta[1:], xi)) for xi in X]


def r2_of(y, p):
    my = sum(y) / len(y)
    return 1 - sum((a - b) ** 2 for a, b in zip(y, p)) / sum((a - my) ** 2 for a in y)


def tstats(X, y, beta, res):
    """단순 t값(동분산 가정). 참고용."""
    n, k = len(y), len(beta)
    s2 = sum(e * e for e in res) / (n - k)
    # (X'X)^-1 대각
    Z = [[1.0] + list(x) for x in X]
    A = [[sum(z[i] * z[j] for z in Z) for j in range(k)] for i in range(k)]
    I = [[float(i == j) for j in range(k)] for i in range(k)]
    M = [A[i] + I[i] for i in range(k)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        d = M[c][c]
        M[c] = [x / d for x in M[c]]
        for r in range(k):
            if r != c:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [b / math.sqrt(s2 * M[i][k + i]) for i, b in enumerate(beta)]


def main():
    px = read(REPO / "shared/data/raw/prices.csv")
    fx = read(REPO / "shared/data/raw/fx_fred.csv")
    us = {r["date"]: (float(r["spx"]), float(r["soxx"])) for r in px if r["spx"] and r["soxx"]}
    ks = [(r["date"], float(r["kospi"])) for r in px if r["kospi"]]
    fxd = {r["date"]: {k: float(v) for k, v in r.items() if k != "date"} for r in fx}
    usd, fxdates = sorted(us), sorted(fxd)

    def prev(dates, t):
        lo = [d for d in dates if d < t]
        return lo[-1] if lo else None

    def chg(dates, table, t, key=None):
        """dates 안에서 t일과 그 전 날짜 사이 변화율."""
        if t not in table:
            return None
        i = dates.index(t)
        if i == 0:
            return None
        a, b = table[t], table[dates[i - 1]]
        return pct(a[key], b[key]) if key else (pct(a[0], b[0]), pct(a[1], b[1]))

    # 환율 하루 변화: 원/달러, 달러 광의, 엔, 위안, 대만달러
    fxchg = {}
    for i, t in enumerate(fxdates[1:], 1):
        a, b = fxd[t], fxd[fxdates[i - 1]]
        fxchg[t] = {k: pct(a[k], b[k]) for k in a}

    # 원화 고유분: krw ~ dollar_broad + jpy + cny + twd
    ft = sorted(fxchg)
    Xf = [[fxchg[t]["dollar_broad"], fxchg[t]["usdjpy"], fxchg[t]["usdcny"], fxchg[t]["usdtwd"]] for t in ft]
    yf = [fxchg[t]["usdkrw"] for t in ft]
    bf, r2f, rf = ols(Xf, yf)
    krw_ex = dict(zip(ft, rf))
    # 달러 지수만 뺀 버전
    bd, r2d, rd = ols([[x[0]] for x in Xf], yf)
    krw_exd = dict(zip(ft, rd))

    rows = []
    for (t, k), (tp, kp) in zip(ks[1:], ks[:-1]):
        u = prev(usd, t)
        if not u:
            continue
        sx = chg(usd, us, u)
        if not sx:
            continue
        spx, sox = sx
        f_now = t if t in krw_ex else None          # 뉴욕 정오 t-1 → t (서울 t장 포함)
        f_pre = prev(ft, t)                          # 서울 개장 전 마지막 뉴욕 정오
        if not f_now or not f_pre:
            continue
        rows.append({"t": t, "y": pct(k, kp), "spx": spx, "sox": sox,
                     "ex_now": krw_ex[f_now], "ex_pre": krw_ex[f_pre],
                     "exd_now": krw_exd[f_now], "raw_now": fxchg[f_now]["usdkrw"]})

    # 반도체 초과분(기존 정의와 같은 방식으로 표본에서 추정)
    b_s, _, r_s = ols([[r["spx"]] for r in rows], [r["sox"] for r in rows])
    for r, e in zip(rows, r_s):
        r["excess"] = e
    n = len(rows)
    half = n // 2
    y = [r["y"] for r in rows]

    specs = {
        "기존(미국 시장+미국 반도체)": ["spx", "excess"],
        "+ 원화 고유분, 사전(개장 전 값)": ["spx", "excess", "ex_pre"],
        "+ 원화 고유분, 동행(당일)": ["spx", "excess", "ex_now"],
        "+ 원/달러 그대로, 동행": ["spx", "excess", "raw_now"],
        "+ 달러지수만 뺀 원화, 동행": ["spx", "excess", "exd_now"],
    }
    print(f"표본 {n}거래일 ({rows[0]['t']} ~ {rows[-1]['t']}), 앞 {half}일로 추정 → 뒤 {n - half}일에 적용")
    print(f"원화 고유분 식: 원/달러 = {bf[0]:+.3f} {bf[1]:+.2f}·달러광의 {bf[2]:+.2f}·엔 {bf[3]:+.2f}·위안 {bf[4]:+.2f}·대만달러 (R² {r2f:.2f})")
    print(f"  달러지수만: 원/달러 = {bd[0]:+.3f} {bd[1]:+.2f}·달러광의 (R² {r2d:.2f})\n")
    print(f"{'모형':<28}{'전체R²':>8}{'표본밖R²':>10}{'환율계수':>10}{'t값':>7}")
    out = {}
    for name, ks_ in specs.items():
        X = [[r[c] for c in ks_] for r in rows]
        b, r2, res = ols(X, y)
        tv = tstats(X, y, b, res)
        b1, _, _ = ols(X[:half], y[:half])
        oos = r2_of(y[half:], predict(b1, X[half:]))
        fxc = f"{b[-1]:+.2f}" if len(ks_) > 2 else "-"
        fxt = f"{tv[-1]:+.1f}" if len(ks_) > 2 else "-"
        print(f"{name:<28}{r2:>8.3f}{oos:>10.3f}{fxc:>10}{fxt:>7}")
        out[name] = (b, r2, oos)

    # 동행 모형에서 원화 몫이 하루 평균 몇 %p인지, 국내 몫(잔차)을 얼마나 줄이는지
    b0, _, res0 = ols([[r["spx"], r["excess"]] for r in rows], y)
    b2, _, res2 = ols([[r["spx"], r["excess"], r["ex_now"]] for r in rows], y)
    fxpart = [b2[3] * r["ex_now"] for r in rows]
    mabs = lambda v: sum(abs(x) for x in v) / len(v)
    print(f"\n원화 고유 몫(동행) 하루 평균 크기 {mabs(fxpart):.2f}%p, 국내 몫 평균 크기 {mabs(res0):.2f}%p → {mabs(res2):.2f}%p")
    big = [i for i, r in enumerate(rows) if abs(r["ex_now"]) >= 0.5]
    if big:
        print(f"원화 고유분이 ±0.5% 넘은 날 {len(big)}일: 그날 국내 몫 평균 크기 {mabs([res0[i] for i in big]):.2f}%p → {mabs([res2[i] for i in big]):.2f}%p")
    # 방향성: 전날 코스피가 다음 날 원화 고유분을 예측하는가(역인과 단서)
    lag = [(rows[i - 1]["y"], rows[i]["ex_now"]) for i in range(1, n)]
    bl, r2l, _ = ols([[a] for a, _ in lag], [b for _, b in lag])
    same = ols([[r["y"]] for r in rows], [r["ex_now"] for r in rows])
    print(f"같은 날 코스피 → 원화 고유분 R² {same[1]:.3f}, 전날 코스피 → 오늘 원화 고유분 R² {r2l:.3f}")
    print("\n최근 5거래일 (동행 모형 기준, %p)")
    for r, e0, e2 in list(zip(rows, res0, res2))[-5:]:
        print(f"  {r['t']} 코스피 {r['y']:+.2f}  원화 고유분 {r['ex_now']:+.2f}%  원화 몫 {b2[3] * r['ex_now']:+.2f}  국내 몫 {e0:+.2f} → {e2:+.2f}")


if __name__ == "__main__":
    main()
