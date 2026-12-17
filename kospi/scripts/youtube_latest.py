#!/usr/bin/env python3
"""유튜브 채널별 최신 영상 수집 (API 키 불필요, 채널 RSS 사용).

kospi/data/youtube_channels.json의 채널마다 RSS(최근 15개)를 읽어
업로드 시각(KST)·제목·설명·조회수·링크를 모은다.

  python3 kospi/scripts/youtube_latest.py                # 최근 3일, 채널당 5개, 화면 출력
  python3 kospi/scripts/youtube_latest.py --days 2 --save   # kospi/data/youtube/YYYY-MM-DD.json 저장
  python3 kospi/scripts/youtube_latest.py --since 2026-12-14 --per 0 --save   # 그 날짜 0시(KST)부터 전부

- 표준 라이브러리만 쓴다.
- 쇼츠는 is_short로 표시만 하고 고르는 것은 사람(또는 예약 작업)이 한다.
- 설명은 업로더가 쓴 소개 문구다. 본편 요약이 아니라는 점을 지면에 밝힌다.
"""
import argparse
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CHANNELS = REPO / "kospi" / "data" / "youtube_channels.json"
OUT_DIR = REPO / "kospi" / "data" / "youtube"
KST = timezone(timedelta(hours=9))
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015",
      "m": "http://search.yahoo.com/mrss/"}
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id={}"


def fetch(ch):
    req = urllib.request.Request(FEED.format(ch["channel_id"]), headers={"User-Agent": "market-daily/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            root = ET.fromstring(r.read())
    except Exception as e:  # 한 채널이 실패해도 나머지는 계속
        return {"channel": ch["name"], "handle": ch["handle"], "error": f"{type(e).__name__}: {e}", "videos": []}
    vids = []
    for e in root.findall("a:entry", NS):
        link = e.find("a:link", NS).get("href")
        pub = datetime.fromisoformat(e.findtext("a:published", namespaces=NS)).astimezone(KST)
        g = e.find("m:group", NS)
        stats = g.find("m:community/m:statistics", NS) if g is not None else None
        vids.append({
            "id": e.findtext("yt:videoId", namespaces=NS),
            "title": e.findtext("a:title", namespaces=NS),
            "published_kst": pub.strftime("%Y-%m-%d %H:%M"),
            "url": link,
            "is_short": "/shorts/" in link,
            "views": int(stats.get("views")) if stats is not None and stats.get("views") else None,
            "description": (g.findtext("m:description", default="", namespaces=NS) if g is not None else "").strip(),
        })
    return {"channel": ch["name"], "handle": ch["handle"], "subscribers": ch.get("subscribers"), "videos": vids}


def topic_ok(v, f):
    """종합 채널용 주제 거르기: 제목 키워드, 또는 설명 앞부분의 코너 이름."""
    if any(k in v["title"] for k in f.get("title_keywords", [])):
        return True
    head = v["description"][: f.get("desc_head_chars", 100)]
    return any(k in head for k in f.get("desc_head_keywords", []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=3, help="지금부터 며칠 전까지 (기본 3)")
    ap.add_argument("--since", help="YYYY-MM-DD 0시(KST)부터 (주면 --days 대신 씀)")
    ap.add_argument("--per", type=int, default=5, help="채널당 최대 영상 수 (기본 5, 0이면 제한 없음)")
    ap.add_argument("--desc", type=int, default=500, help="설명 최대 글자 수 (기본 500)")
    ap.add_argument("--save", action="store_true", help="kospi/data/youtube/오늘.json으로 저장")
    a = ap.parse_args()

    chans = json.loads(CHANNELS.read_text(encoding="utf-8"))["channels"]
    now = datetime.now(KST)
    cutoff = f"{a.since} 00:00" if a.since else (now - timedelta(days=a.days)).strftime("%Y-%m-%d %H:%M")
    with ThreadPoolExecutor(max_workers=6) as ex:
        res = list(ex.map(fetch, chans))
    for ch, r in zip(chans, res):
        f = ch.get("topic_filter")
        if f and r["videos"]:
            n0 = len(r["videos"])
            r["videos"] = [v for v in r["videos"] if topic_ok(v, f)]
            r["filter_note"] = f.get("note", "주제 거름")
            r["filtered_out"] = n0 - len(r["videos"])
    for r in res:
        r["latest_any"] = r["videos"][0]["published_kst"] if r["videos"] else None
        r["videos"] = [dict(v, description=v["description"][:a.desc]) for v in r["videos"] if v["published_kst"] >= cutoff][:a.per or None]

    out = {"collected_kst": now.strftime("%Y-%m-%d %H:%M"), "since_kst": cutoff, "channels": res}
    if a.save:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        p = OUT_DIR / f"{now:%Y-%m-%d}.json"
        p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"저장: {p.relative_to(REPO)}")
    for r in res:
        if r.get("error"):
            print(f"\n[{r['channel']}] 실패: {r['error']}")
            continue
        note = f" · {r['filter_note']}({r['filtered_out']}개 뺌)" if r.get("filter_note") else ""
        print(f"\n[{r['channel']}] {cutoff} 이후 {len(r['videos'])}개{note} (가장 최근 업로드 {r['latest_any']})")
        for v in r["videos"]:
            tag = " [쇼츠]" if v["is_short"] else ""
            views = f"{v['views']:,}회" if v["views"] is not None else "조회수 없음"
            print(f"  {v['published_kst']} · {views}{tag} · {v['title']}\n    {v['url']}")
    return 1 if all(r.get("error") for r in res) else 0


if __name__ == "__main__":
    sys.exit(main())
