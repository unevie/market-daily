#!/usr/bin/env python3
"""수집한 유튜브 목록을 지면에 넣는다.

kospi/data/youtube/YYYY-MM-DD.json(youtube_latest.py --save 결과)을 읽어
kospi/site/index.html의 `const YT=...;` 한 줄을 채널 핸들별 영상 목록으로 바꾼다.
지면에서 채널명을 탭하면 이 목록이 펼쳐진다.

  python3 kospi/scripts/youtube_embed.py --date 2026-12-17
"""
import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True, help="수집 파일 날짜 YYYY-MM-DD")
    ap.add_argument("--html", default="kospi/site/index.html")
    a = ap.parse_args()
    d = json.loads((REPO / "kospi/data/youtube" / f"{a.date}.json").read_text(encoding="utf-8"))
    yt = {"since": d.get("since_kst", "")[:10], "at": d["collected_kst"], "ch": {}, "note": {}}
    for c in d["channels"]:
        if c.get("error"):
            continue
        if c.get("filter_note"):
            yt["note"][c["handle"]] = c["filter_note"]
        yt["ch"][c["handle"]] = [[v["published_kst"][5:].replace("-", "/"), v["title"], v["url"], int(v["is_short"])]
                                 for v in c["videos"]]
    line = "const YT=" + json.dumps(yt, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";"
    p = REPO / a.html
    s = p.read_text(encoding="utf-8")
    s, n = re.subn(r"^const YT=.*;$", lambda m: line, s, flags=re.M)
    if n != 1:
        sys.exit(f"{a.html}에 'const YT=' 줄이 {n}개 있습니다(1개여야 함).")
    p.write_text(s, encoding="utf-8")
    print(f"{a.html}: {len(yt['ch'])}개 채널, 영상 {sum(len(v) for v in yt['ch'].values())}개 넣음 ({yt['since']} 이후)")


if __name__ == "__main__":
    main()
