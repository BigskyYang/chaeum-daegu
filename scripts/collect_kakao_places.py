# -*- coding: utf-8 -*-
"""카카오맵 장소 검색으로 행정복지센터·서구문화회관·대구비산초등학교의 위치를 받는다.

출처: 카카오맵 API 키워드로 장소 검색 (GET https://dapi.kakao.com/v2/local/search/keyword.json)
인증키: 이 폴더의 .env 의 KAKAO_REST_API_KEY
출력: data/raw/kakao_places.json (고른 장소의 이름·주소·좌표. build_programs.py 와 analyze_diagnosis.py 가 읽는다)
고르는 규칙: 주소가 '대구 서구'로 시작하고, 띄어쓰기·쉼표·가운뎃점을 뺀 장소 이름이 찾는 이름과 같은 것.
            같은 것이 없으면 찾는 이름을 포함하되 '주차장'이 붙지 않은 것. 그래도 없으면 멈춘다.
사용: python scripts/collect_kakao_places.py
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import RAW, ensure_dirs, kakao  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
URL = "https://dapi.kakao.com/v2/local/search/keyword.json"
DONG = ["내당1동", "내당2,3동", "내당4동", "비산1동", "비산2,3동", "비산4동", "비산5동", "비산6동", "비산7동",
        "상중이동", "원대동", "평리1동", "평리2동", "평리3동", "평리4동", "평리5동", "평리6동"]
# (표에 쓰는 이름, 검색어, 장소 이름이 이것과 같아야 함)
TARGETS = [(d, "대구 서구 %s 행정복지센터" % d, d + "행정복지센터") for d in DONG] + [
    ("서구문화회관", "대구 서구문화회관", "서구문화회관"),
    ("대구비산초등학교", "대구비산초등학교", "대구비산초등학교"),
]


def norm(s):
    return re.sub(r"[\s.,·ㆍ]", "", s)


def pick(docs, want):
    docs = [d for d in docs if d.get("address_name", "").startswith("대구 서구")]
    exact = [d for d in docs if norm(d["place_name"]) == norm(want)]
    if exact:
        return exact[0]
    part = [d for d in docs if norm(want) in norm(d["place_name"]) and "주차장" not in d["place_name"]]
    return part[0] if part else None


def main():
    ensure_dirs()
    out = {"출처": "카카오맵 API 키워드로 장소 검색", "조회일": time.strftime("%Y-%m-%d"), "장소": {}}
    for name, query, want in TARGETS:
        r = kakao(URL, {"query": query, "size": 15})
        d = pick(r.get("documents", []), want)
        assert d, "카카오맵에서 '%s'를 찾지 못했다(검색어: %s). 결과: %s" % (want, query, [x["place_name"] for x in r.get("documents", [])][:5])
        out["장소"][name] = {"검색어": query, "장소 이름": d["place_name"], "주소": d["address_name"], "도로명 주소": d.get("road_address_name", ""),
                           "분류": d.get("category_name", ""), "lon": float(d["x"]), "lat": float(d["y"]), "장소 id": d.get("id", "")}
        print("%-10s → %s | %s | %s" % (name, d["place_name"], d.get("road_address_name") or d["address_name"], d.get("category_name", "")))
        time.sleep(0.2)
    json.dump(out, open(os.path.join(RAW, "kakao_places.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("저장: data/raw/kakao_places.json (%d곳)" % len(out["장소"]))


if __name__ == "__main__":
    main()
