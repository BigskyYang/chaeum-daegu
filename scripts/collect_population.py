# -*- coding: utf-8 -*-
"""센터 주변 집계구의 인구(연령대별)와 가구(1인 가구)를 SGIS에서 받는다.

방법
  1. 센터를 중심으로 한 변 3km 상자 안의 집계구 경계를 받는다(중심점 좌표 포함).
  2. 그 집계구가 속한 행정동마다 집계구 단위 통계를 받는다: 총인구, 연령대(10세 단위), 가구 수, 1인 가구 수.
  3. 집계구 중심점이 센터에서 500m, 1km 안에 드는 것을 골라 합친다.
집계구 통계는 값이 작으면 'N/A'로 가려진다. 응답에 그 집계구의 연령 칸이 아예 없는 경우도 있다.
둘 다 0으로 두고, 'N/A로 온 칸'과 '응답에 없는 칸'을 나눠서 센다.

출력: data/raw/sgis_*.json, data/processed/population_blocks.csv, 분석/stats_population.json
"""
import csv
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import OUT, PROC, RAW, ensure_dirs, sgis  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
YEARS = ("2024", "2023")
AGE = {"30": "0~9세", "31": "10~19세", "32": "20~29세", "33": "30~39세", "34": "40~49세", "35": "50~59세",
       "36": "60~69세", "37": "70~79세", "38": "80~89세", "39": "90~99세"}
# 주의: age_type 40 은 '100세 이상'이 아니었다. 받아 보니 70~99세 합과 거의 같은 값(70세 이상을 묶은 값으로 보임)이라
# 다른 연령대와 겹친다. 그래서 쓰지 않는다. 30~39 코드의 합이 총인구와 맞는지로 확인한다.
BOX = 1500.0


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def main():
    ensure_dirs()
    c = json.load(open(os.path.join(PROC, "center.json"), encoding="utf-8"))
    cx, cy = c["x"], c["y"]
    b = sgis("boundary/userarea.geojson", {"minx": cx - BOX, "miny": cy - BOX, "maxx": cx + BOX, "maxy": cy + BOX, "cd": "4"})
    json.dump(b, open(os.path.join(RAW, "sgis_blocks_boundary.json"), "w", encoding="utf-8"), ensure_ascii=False)
    blocks = {}
    for f in b["features"]:
        p = f["properties"]
        blocks[p["adm_cd"]] = {"집계구": p["adm_cd"], "x": float(p["x"]), "y": float(p["y"]),
                               "센터까지_m": round(math.hypot(float(p["x"]) - cx, float(p["y"]) - cy))}
    dongs = sorted({k[:8] for k in blocks})
    print("상자 안 집계구 %d개, 행정동 %d개" % (len(blocks), len(dongs)))

    year = None
    for y in YEARS:      # 집계구 단위 통계가 있는 가장 최근 연도를 쓴다
        r = sgis("stats/population.json", {"year": y, "adm_cd": dongs[0], "low_search": "1"})
        if r.get("result"):
            year = y
            break
    print("기준 연도:", year)
    raw = {"연도": year, "동": {}}
    dong_name = {}
    for d in dongs:
        pop = sgis("stats/population.json", {"year": year, "adm_cd": d, "low_search": "1"}).get("result") or []
        hh = sgis("stats/household.json", {"year": year, "adm_cd": d, "low_search": "1"}).get("result") or []
        h1 = sgis("stats/household.json", {"year": year, "adm_cd": d, "low_search": "1", "household_type": "A0"}).get("result") or []
        ages = {a: (sgis("stats/searchpopulation.json", {"year": year, "adm_cd": d, "low_search": "1", "age_type": a, "gender": "0"}).get("result") or [])
                for a in AGE}
        # 확인용: age_type 40 의 응답도 받아 둔다(연령대 합에는 쓰지 않는다. 아래 '확인' 통계에서 70~99세 합과 견준다)
        age40 = sgis("stats/searchpopulation.json", {"year": year, "adm_cd": d, "low_search": "1", "age_type": "40", "gender": "0"}).get("result") or []
        raw["동"][d] = {"population": pop, "household": hh, "household_1": h1, "age": ages, "age_type_40_확인용": age40}
        for row in age40:
            if row.get("adm_cd") in blocks:
                blocks[row["adm_cd"]]["age_type_40"] = num(row.get("population"))
        for row in pop:
            k = row.get("adm_cd")
            if k in blocks:
                blocks[k]["행정동"] = row.get("adm_nm")
                blocks[k]["총인구"] = num(row.get("tot_ppltn"))
                dong_name[d] = row.get("adm_nm")
        for row in hh:
            if row.get("adm_cd") in blocks:
                blocks[row["adm_cd"]]["가구"] = num(row.get("household_cnt"))
        for row in h1:
            if row.get("adm_cd") in blocks:
                blocks[row["adm_cd"]]["1인가구"] = num(row.get("household_cnt"))
        for a, rows in ages.items():
            for row in rows:
                if row.get("adm_cd") in blocks:
                    blocks[row["adm_cd"]][AGE[a]] = num(row.get("population"))   # 'N/A'는 None으로 둔다
        print(d, dong_name.get(d), "집계구", len(pop))
    json.dump(raw, open(os.path.join(RAW, "sgis_population_raw.json"), "w", encoding="utf-8"), ensure_ascii=False)

    cols = ["집계구", "행정동", "센터까지_m", "총인구"] + list(AGE.values()) + ["age_type_40", "가구", "1인가구", "x", "y"]
    rows = sorted(blocks.values(), key=lambda r: r["센터까지_m"])
    with open(os.path.join(PROC, "population_blocks.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    def agg(radius):
        sel = [r for r in rows if r["센터까지_m"] <= radius and r.get("총인구") is not None]
        out = {"집계구 수": len(sel), "총인구": sum(r["총인구"] for r in sel)}
        out["연령대"] = {name: sum((r.get(name) or 0) for r in sel) for name in AGE.values()}
        out["연령대 합"] = sum(out["연령대"].values())
        na = sum(1 for r in sel for name in AGE.values() if name in r and r[name] is None)
        absent = sum(1 for r in sel for name in AGE.values() if name not in r)
        out["값이 없는 연령 칸 수"] = {"N/A로 온 칸": na, "응답에 없는 칸": absent, "합계": na + absent}
        out["확인: 70~99세 합"] = sum((r.get(x) or 0) for r in sel for x in ("70~79세", "80~89세", "90~99세"))
        out["확인: age_type 40 값의 합"] = sum((r.get("age_type_40") or 0) for r in sel)
        out["가구"] = sum((r.get("가구") or 0) for r in sel)
        out["1인가구"] = sum((r.get("1인가구") or 0) for r in sel)
        return out

    stats = {"기준 연도": year, "출처": "국가데이터처 SGIS 집계구 통계(인구주택총조사 기반)", "센터": c,
             "반경 500m": agg(500), "반경 1km": agg(1000), "반경 1.5km 상자 전체": agg(10 ** 9),
             "행정동": dong_name}
    json.dump(stats, open(os.path.join(OUT, "stats_population.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k in ("반경 500m", "반경 1km"):
        s = stats[k]
        print(k, "집계구", s["집계구 수"], "총인구", int(s["총인구"]), "연령대 합", int(s["연령대 합"]), "값이 없는 연령 칸", s["값이 없는 연령 칸 수"],
              "가구", int(s["가구"]), "1인가구", int(s["1인가구"]))
        print("   ", {a: int(v) for a, v in s["연령대"].items()})


if __name__ == "__main__":
    main()
