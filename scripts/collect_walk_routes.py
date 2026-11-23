# -*- coding: utf-8 -*-
"""센터에서 각 기관까지 '걸어서 가는 길'의 거리와 시간을 구한다.

출처: 카카오맵 API 도보 경로 조회 (GET https://dapi.kakao.com/v2/routing/walk, 2026년 7월 21일부터 제공)
      route_mode SHORTEST(최단 경로)를 기준으로 쓰고, BROAD_FIRST(큰길 우선, 카카오맵 기본값)도 함께 받아 비교용으로 남긴다.
인증키: 이 폴더의 .env 의 KAKAO_REST_API_KEY. 무료 한도는 하루 1,000건이고 기관 수 × 2건만 쓴다.
입력: data/processed/center.json, venues.csv
출력: data/raw/kakao_walk_routes.json (응답 요약), data/processed/venues_walk.csv
사용: python scripts/collect_walk_routes.py           (카카오에서 다시 받는다)
      python scripts/collect_walk_routes.py --reuse   (이미 받아 둔 kakao_walk_routes.json 으로 표만 다시 만든다. 네트워크를 쓰지 않는다)
읽을 때 주의
  - 걷는 시간은 카카오가 준 값이 아니라, 거리를 시속 4km(분속 약 66.7m)로 나눠 다시 계산한 값을 쓴다.
    어린아이나 어르신과 함께 걷는 속도에 가깝게 잡은 것이다.
  - 건널목 대기나 오르막은 반영하지 못한다.
"""
import csv
import json
import os
import sys
import time

from pyproj import Transformer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import PROC, RAW, kakao  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
TO_WGS = Transformer.from_crs("EPSG:5179", "EPSG:4326", always_xy=True)
URL = "https://dapi.kakao.com/v2/routing/walk"
MODES = ("SHORTEST", "BROAD_FIRST")
WALK_M_PER_MIN = 4000 / 60.0        # 시속 4km
RAW_PATH = os.path.join(RAW, "kakao_walk_routes.json")


def write_table(raw, straight):
    """받아 둔 응답으로 venues_walk.csv 를 만든다. 보행거리_m 은 최단 경로, 큰길우선_m 은 비교용이다."""
    rows = [{"기관": k, "직선거리_m": straight[k], "보행거리_m": r["SHORTEST"]["distance_m"],
             "보행시간_분": round(r["SHORTEST"]["distance_m"] / WALK_M_PER_MIN), "보행거리÷직선거리": round(r["SHORTEST"]["distance_m"] / max(1, straight[k]), 2),
             "큰길우선_m": r["BROAD_FIRST"]["distance_m"]}
            for k, r in raw["기관"].items()]
    with open(os.path.join(PROC, "venues_walk.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["보행거리_m"]))
    print("저장: venues_walk.csv (%d곳)" % len(rows))


def main():
    straight = {v["기관"]: int(v["센터까지_m"]) for v in csv.DictReader(open(os.path.join(PROC, "venues.csv"), encoding="utf-8-sig"))}
    if "--reuse" in sys.argv:
        raw = json.load(open(RAW_PATH, encoding="utf-8"))
        assert set(raw["기관"]) == set(straight), "받아 둔 경로의 기관이 venues.csv 와 다르다. --reuse 없이 다시 받을 것"
        write_table(raw, straight)
        return
    c = json.load(open(os.path.join(PROC, "center.json"), encoding="utf-8"))
    clon, clat = TO_WGS.transform(c["x"], c["y"])
    raw = {"출처": "카카오맵 API 도보 경로 조회", "조회일": time.strftime("%Y-%m-%d"), "기준점": [clon, clat], "기준 경로": "SHORTEST(최단)", "기관": {}}
    for v in csv.DictReader(open(os.path.join(PROC, "venues.csv"), encoding="utf-8-sig")):
        lon, lat = TO_WGS.transform(float(v["x"]), float(v["y"]))
        got = {"lon": lon, "lat": lat}
        for mode in MODES:
            r = kakao(URL, {"start_x": "%.7f" % clon, "start_y": "%.7f" % clat, "end_x": "%.7f" % lon, "end_y": "%.7f" % lat, "route_mode": mode})
            assert r.get("status") == "OK", (v["기관"], mode, r.get("status"))
            p = r["route"]["properties"]
            got[mode] = {"distance_m": p["totalDistance"], "time_s": p["totalTime"]}
            time.sleep(0.3)
        raw["기관"][v["기관"]] = got
        print("%-12s 직선 %5dm  최단 %5dm  큰길 우선 %5dm  약 %2d분" % (v["기관"], straight[v["기관"]], got["SHORTEST"]["distance_m"],
                                                                 got["BROAD_FIRST"]["distance_m"], round(got["SHORTEST"]["distance_m"] / WALK_M_PER_MIN)))
    json.dump(raw, open(RAW_PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_table(raw, straight)


if __name__ == "__main__":
    main()
