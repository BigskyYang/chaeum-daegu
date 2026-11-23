# -*- coding: utf-8 -*-
"""기관 주소를 좌표로 바꾸고 평리들마을 커뮤니티센터까지의 직선거리를 구한다.

입력: data/processed/organs.csv
출력: data/processed/organs_geo.csv (x, y 는 SGIS 좌표계 UTM-K, 단위 m), data/processed/center.json
좌표는 SGIS 주소 검색(지오코딩) API로 얻는다. 주소의 건물번호 뒤 상세(층, 호, 건물명)는 떼고 찾는다.
"""
import csv
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import CENTER_ADDR, PROC, ensure_dirs, sgis  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
ROAD = re.compile(r"^(.*?[시도]\s+\S+?[구군]\s+(?:\S+[읍면]\s+)?\S+?(?:로|길)\s*\d+(?:-\d+)?)")


def geocode(addr):
    """주소 → (x, y, 행정동 이름). 못 찾으면 None."""
    tries = [addr]
    m = ROAD.match(addr.replace("대구 ", "대구광역시 ", 1) if addr.startswith("대구 ") else addr)
    if m:
        tries.insert(0, m.group(1))
    for a in tries:
        try:
            r = sgis("addr/geocode.json", {"address": a, "pagenum": "0", "resultcount": "1"})
        except RuntimeError:
            continue
        data = (r.get("result") or {}).get("resultdata") or []
        if data:
            d = data[0]
            return float(d["x"]), float(d["y"]), d.get("adm_nm") or "", d.get("sgg_nm") or ""
    return None


def main():
    ensure_dirs()
    cx, cy, cdong, cgu = geocode(CENTER_ADDR)
    json.dump({"주소": CENTER_ADDR, "x": cx, "y": cy, "행정동": cdong, "구": cgu},
              open(os.path.join(PROC, "center.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("센터 좌표:", round(cx, 1), round(cy, 1), cgu, cdong)
    rows = list(csv.DictReader(open(os.path.join(PROC, "organs.csv"), encoding="utf-8-sig")))
    out, miss = [], 0
    for i, r in enumerate(rows, 1):
        addr = (r.get("organ_addr") or "").strip()
        g = geocode(addr) if addr else None
        rec = {"ord_cd": r["ord_cd"], "ins_name": r["ins_name"], "organ_addr": addr, "x": "", "y": "", "구": "", "행정동": "", "센터까지_m": ""}
        if g:
            x, y, dong, gu = g
            rec.update({"x": round(x, 1), "y": round(y, 1), "구": gu, "행정동": dong, "센터까지_m": round(math.hypot(x - cx, y - cy))})
        else:
            miss += 1
        out.append(rec)
        if i % 50 == 0:
            print("%d / %d (못 찾음 %d)" % (i, len(rows), miss))
    with open(os.path.join(PROC, "organs_geo.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)
    print("저장: 기관 %d곳, 좌표를 못 찾은 곳 %d" % (len(out), miss))


if __name__ == "__main__":
    main()
