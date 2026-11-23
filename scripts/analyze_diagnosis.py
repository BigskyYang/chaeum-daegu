# -*- coding: utf-8 -*-
"""동네 진단: 평리들마을 커뮤니티센터 주변의 공공 강좌를 대상·요일·시간대로 세고, 인구 구성과 나란히 놓는다.

입력: data/processed/programs.csv, program_slots.csv, venues.csv, organs_geo.csv, lectures.csv, 분석/stats_population.json,
      data/raw/kakao_center_place.json (카카오맵의 센터 장소 정보, 2026-11-19 조회),
      data/raw/kakao_places.json (카카오맵 장소 검색의 대구비산초등학교 위치. collect_kakao_places.py 가 만든다),
      data/raw/kakao_walk_routes.json, data/processed/venues_walk.csv (카카오맵 도보 경로. collect_walk_routes.py 가 만든다)
출력: 분석/stats_diagnosis.json, 분석/동네진단_표.md, 분석/fig_timetable.png
해석 문장은 쓰지 않는다. 숫자와 표만 만든다(해석은 render_diagnosis.py 에서 조건을 따져 쓴다).

대상 구분(build_programs.target_group): 유아만(7세 이하) / 유아·초등 함께 / 초등학생 / 성인(대상 명시) / 대상 미기재(성인으로 가정)
  - '7세 이하가 참여할 수 있는 강좌' = 유아만 + 유아·초등 함께
  - '초등학생이 참여할 수 있는 강좌' = 초등학생 + 유아·초등 함께
  - '성인으로 본 강좌' = 성인(대상 명시) + 대상 미기재(성인으로 가정). 둘을 항상 나눠서도 적는다.
집계 대상은 종류가 '강좌'인 것만이다. '시설 이용'과 '장시간 운영(강습 여부 미확인)'은 따로 적는다.
"""
import json
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from pyproj import Transformer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import OUT, PROC, RAW  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
BANDS = ["평일 오전(12시 전)", "평일 이른 오후(12~15시)", "평일 늦은 오후(15~18시)", "평일 저녁(18시 이후)", "토요일", "일요일"]
DAYTIME = BANDS[:3]
EVE, WEEKEND = "평일 저녁(18시 이후)", ["토요일", "일요일"]
T_ONLY, MIXED, ELEM, ADULT, UNSPEC = "유아만(7세 이하)", "유아·초등 함께", "초등학생", "성인(대상 명시)", "대상 미기재(성인으로 가정)"
GROUPS = [T_ONLY, MIXED, ELEM, ADULT, UNSPEC]
RADII = [("반경 500m", 500), ("반경 1km", 1000), ("반경 2km", 2000)]
LONG = "장시간 운영(강습 여부 미확인)"
TO_UTMK = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)


def md(df):
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.values) + " |")
    return "\n".join(out)


def matrix(slots):
    return slots.groupby(["대상군", "시간대"]).size().unstack(fill_value=0).reindex(index=GROUPS, columns=BANDS, fill_value=0)


def adult_stats(s):
    """성인으로 본 수업 칸의 시간대 구성."""
    day = s[s["시간대"].isin(DAYTIME)]
    return {"칸 수": len(s), "평일 18시 전": len(day), "평일 18시 전 비율": (len(day) / len(s)) if len(s) else None,
            "평일 저녁": int((s["시간대"] == EVE).sum()), "주말": int(s["시간대"].isin(WEEKEND).sum())}


def part_stats(sub, subc, subo):
    """어떤 범위(반경, 기관 종류)의 강좌 칸(sub), 강좌(subc), 강좌가 아닌 것(subo)을 받아 요약한다."""
    m = matrix(sub)
    a_all, a_exp, a_un = sub[sub["대상군"].isin([ADULT, UNSPEC])], sub[sub["대상군"] == ADULT], sub[sub["대상군"] == UNSPEC]
    return m, {
        "기관 수": int(subc["기관"].nunique()), "일정을 확인한 기관 수": int(subc[subc["칸 수"] > 0]["기관"].nunique()),
        "기관": sorted(subc["기관"].unique()), "강좌 수": len(subc), "칸 수": len(sub),
        "가장 먼 기관까지_m": int(subc["센터까지_m"].max()) if len(subc) else None,
        "대상×시간대": {gname: {b: int(m.loc[gname, b]) for b in BANDS} for gname in GROUPS},
        "성인으로 본 수업": adult_stats(a_all), "그중 대상을 성인으로 명시한 수업": adult_stats(a_exp), "그중 대상 미기재 수업": adult_stats(a_un),
        "초등학생이 참여할 수 있는 칸": int(sub["대상군"].isin([ELEM, MIXED]).sum()),
        "초등학생이 참여할 수 있는 강좌 수": int(subc["대상군"].isin([ELEM, MIXED]).sum()),
        "초등학생이 참여할 수 있는 강좌를 여는 기관": sorted(subc[subc["대상군"].isin([ELEM, MIXED])]["기관"].unique()),
        "초등 평일 늦은 오후 칸": int((sub["대상군"].isin([ELEM, MIXED]) & (sub["시간대"] == "평일 늦은 오후(15~18시)")).sum()),
        "초등 토요일 칸": int((sub["대상군"].isin([ELEM, MIXED]) & (sub["시간대"] == "토요일")).sum()),
        "7세 이하가 참여할 수 있는 칸": int(sub["대상군"].isin([T_ONLY, MIXED]).sum()),
        "일정을 읽지 못한 강좌": [{"기관": x["기관"], "강좌명": x["강좌명"], "센터까지_m": int(x["센터까지_m"])} for _, x in subc[subc["칸 수"] == 0].iterrows()],
        LONG: [{"기관": x["기관"], "강좌명": x["강좌명"], "센터까지_m": int(x["센터까지_m"]), "일정": x["일정(원문)"]}
               for _, x in subo[subo["종류"] == LONG].iterrows()],
        "시설 이용 건수": int((subo["종류"] == "시설 이용").sum())}


def main():
    P = pd.read_csv(os.path.join(PROC, "programs.csv"))
    S = pd.read_csv(os.path.join(PROC, "program_slots.csv"))
    V = pd.read_csv(os.path.join(PROC, "venues.csv"))
    O = pd.read_csv(os.path.join(PROC, "organs_geo.csv"), dtype={"ord_cd": str})
    pop = json.load(open(os.path.join(OUT, "stats_population.json"), encoding="utf-8"))
    center = json.load(open(os.path.join(PROC, "center.json"), encoding="utf-8"))
    assert set(P["대상군"].unique()) <= set(GROUPS), "알 수 없는 대상군: %s" % (set(P["대상군"].unique()) - set(GROUPS))
    courses, cs = P[P["종류"] == "강좌"], S[S["종류"] == "강좌"]
    other = P[P["종류"] != "강좌"]
    cx, cy = center["x"], center["y"]

    # 센터 위치의 근거: 주소를 좌표로 바꾼 점(SGIS)과, 카카오맵에 등록된 센터 장소의 좌표를 견준다. 보도의 '비산초등학교 남측'과도 견준다.
    kk = json.load(open(os.path.join(RAW, "kakao_center_place.json"), encoding="utf-8"))
    kx, ky = TO_UTMK.transform(kk["lon"], kk["lat"])
    sch = json.load(open(os.path.join(RAW, "kakao_places.json"), encoding="utf-8"))["장소"]["대구비산초등학교"]
    sx, sy = TO_UTMK.transform(sch["lon"], sch["lat"])
    assert sy > cy, "센터가 비산초등학교의 남쪽이 아니다. '비산초등학교 남측' 문장을 다시 볼 것"
    gap = math.hypot(kx - cx, ky - cy)
    assert kk["new_address"].replace("대구 서구 ", "") in center["주소"] and gap < 30, "카카오맵의 센터 위치가 주소 좌표와 다르다"
    welf = O[(O["센터까지_m"] <= 1000) & O["ins_name"].str.contains("복지관")].sort_values("센터까지_m")
    stats = {"조회일": "2026-11-19",
             "기준": "2026년 4분기(10~12월)에 운영됐거나 모집한 정기 강좌와 연중 강좌의 목록. 조회일에 이미 끝났거나 아직 시작하지 않은 강좌도 들어 있다. 하루짜리 특강은 뺐다",
             "자료 범위": "대구 서구청 통합예약의 주민자치센터·평생학습센터·문화회관·국민체육센터 강좌와, 서구통합도서관 8곳(누리집의 도서관 탭 9개 가운데 강좌가 올라온 곳 전부)의 강좌",
             "포함하지 못한 것": "노인복지관, 종합사회복지관, 학교(늘봄·방과후), 지역아동센터, 민간 학원. 센터에서 1km 안에 있는 복지관(%s)의 시간표는 웹 검색으로 찾지 못했다. "
                          "비원뮤직아카데미 11개 강좌는 목록에 시각이 없어 시간대 집계에서 뺐다" % ", ".join("%s %dm" % (r["ins_name"], r["센터까지_m"]) for _, r in welf.iterrows()),
             "센터 위치의 근거": ("주소(%s)를 SGIS 주소 검색으로 좌표로 바꿔 기준점으로 썼다. 카카오맵에 등록된 '%s' 장소(도로명 %s, %s 조회)의 좌표와 %.1fm 차이다. "
                           "보도가 적은 '비산초등학교 남측'과도 맞는다(카카오맵에 등록된 대구비산초등학교 위치에서 남쪽으로 %dm). 구청의 공식 문서로 주소를 확인한 것은 아니다"
                           % (center["주소"], kk["name"], kk["new_address"], kk["조회일"], gap, round(sy - cy))),
             "센터": center,
             "전체": {"강좌 수": len(courses), "주간 수업 칸 수": len(cs), "일정을 읽지 못한 강좌": int((courses["칸 수"] == 0).sum()),
                      "시설 이용 건수": int((P["종류"] == "시설 이용").sum()), "장시간 운영(강습 여부 미확인) 건수": int((P["종류"] == LONG).sum()),
                      "대상군별 강좌 수": {g: int((courses["대상군"] == g).sum()) for g in GROUPS},
                      "출처별 강좌 수": {k: int(v) for k, v in courses.groupby("출처").size().items()},
                      "강좌가 있는 기관 수": int(courses["기관"].nunique())}}
    L = ["# 동네 진단 표 (자동 생성)\n",
         "기준: %s. 조회일 %s.\n" % (stats["기준"], stats["조회일"]),
         "자료 범위: %s.\n" % stats["자료 범위"],
         "포함하지 못한 것: %s.\n" % stats["포함하지 못한 것"],
         "센터 위치: %s.\n" % stats["센터 위치의 근거"],
         "세는 단위: '주 1회 수업 한 번'을 한 칸으로 센다(화·목 수업은 두 칸). 시간대는 수업이 시작하는 시각으로 나눈다. '센터까지_m'와 '직선거리_m'는 센터에서 기관까지의 직선거리이고, '보행거리_m'는 걸어서 가는 길의 거리다.\n",
         "대상 구분: 목록에 적힌 대상 글로 나눈다. 대상이 적혀 있지 않은 구청 강좌는 '%s'로 따로 둔다. '%s'는 7세 이하와 초등학생 이상이 함께 들을 수 있는 강좌다(예: 7~9세, 7세~중학생).\n" % (UNSPEC, MIXED)]

    g = courses.groupby(["기관", "출처"]).agg(강좌수=("강좌명", "size"), 칸수=("칸 수", "sum"), 일정미상=("칸 수", lambda x: int((x == 0).sum()))).reset_index()
    g = g.merge(V[["기관", "센터까지_m"]], on="기관", how="left").sort_values("센터까지_m")
    adult_slots = cs[cs["대상군"].isin([ADULT, UNSPEC])]
    for col, mask in (("성인 평일 저녁 칸수", adult_slots["시간대"] == EVE), ("성인 주말 칸수", adult_slots["시간대"].isin(WEEKEND))):
        g = g.merge(adult_slots[mask].groupby("기관").size().rename(col), left_on="기관", right_index=True, how="left")
    g = g.merge(cs[cs["대상군"].isin([T_ONLY, MIXED, ELEM])].groupby("기관").size().rename("유아·초등 칸수"), left_on="기관", right_index=True, how="left").fillna(0)
    for c in ("성인 평일 저녁 칸수", "성인 주말 칸수", "유아·초등 칸수"):
        g[c] = g[c].astype(int)
    stats["기관별"] = g.to_dict("records")
    L += ["## 표 1. 기관별 강좌 수 (센터에서 가까운 순)\n",
          md(g[["기관", "출처", "센터까지_m", "강좌수", "칸수", "일정미상", "성인 평일 저녁 칸수", "성인 주말 칸수", "유아·초등 칸수"]]) + "\n"]

    for label, r in RADII:
        m, st = part_stats(cs[cs["센터까지_m"] <= r], courses[courses["센터까지_m"] <= r], other[other["센터까지_m"] <= r])
        stats[label] = st
        t = m.copy()
        t["합계"] = t.sum(axis=1)
        t.loc["합계"] = t.sum()
        L += ["## 대상 × 시간대 주간 수업 칸 수 — %s (기관 %d곳, 강좌 %d개)\n" % (label, st["기관 수"], st["강좌 수"]),
              "기관: %s\n" % ", ".join(st["기관"]), md(t.reset_index().rename(columns={"index": "대상군"})) + "\n",
              "일정이 적혀 있지 않아 세지 못한 강좌: %s. 장시간 운영(강습 여부 미확인): %s. 시설 이용 %d건은 세지 않았다.\n" % (
                  ", ".join("%s %s(%dm)" % (x["기관"], x["강좌명"], x["센터까지_m"]) for x in st["일정을 읽지 못한 강좌"]) or "없음",
                  ", ".join("%s %s(%dm, %s)" % (x["기관"], x["강좌명"], x["센터까지_m"], x["일정"]) for x in st[LONG]) or "없음",
                  st["시설 이용 건수"])]
    # 1km 안을 기관 종류로 나눈 것: 주민자치센터와 도서관
    for src in ("주민자치센터", "도서관"):
        _, st = part_stats(cs[(cs["센터까지_m"] <= 1000) & (cs["출처"] == src)], courses[(courses["센터까지_m"] <= 1000) & (courses["출처"] == src)],
                           other[(other["센터까지_m"] <= 1000) & (other["출처"] == src)])
        stats["반경 1km " + src] = st
    assert stats["반경 1km"]["기관 수"] == stats["반경 1km 주민자치센터"]["기관 수"] + stats["반경 1km 도서관"]["기관 수"], "1km 안에 주민자치센터·도서관 말고 다른 기관이 있다"
    ev1 = adult_slots[(adult_slots["센터까지_m"] <= 1000) & (adult_slots["시간대"] == EVE)]
    stats["반경 1km 성인 평일 저녁 수업을 여는 기관"] = [
        {"기관": k[0], "출처": k[1], "센터까지_m": int(k[2]), "칸": len(x), "요일": [d for d in "월화수목금" if d in set(x["요일"])],
         "가장 늦은 시작": x["시작"].max(), "그중 대상을 성인으로 명시한 칸": int((x["대상군"] == ADULT).sum())}
        for k, x in ev1.groupby(["기관", "출처", "센터까지_m"])]

    def nearest(mask):
        x = cs[mask].sort_values(["센터까지_m", "기관", "강좌명"])
        return None if x.empty else {"기관": x.iloc[0]["기관"], "센터까지_m": int(x.iloc[0]["센터까지_m"]), "강좌 예": x.iloc[0]["강좌명"], "대상군": x.iloc[0]["대상군"],
                                     "그 기관의 해당 칸 수": int((cs[mask]["기관"] == x.iloc[0]["기관"]).sum())}
    is_adult = cs["대상군"].isin([ADULT, UNSPEC])
    stats["가장 가까운 성인 평일 저녁 강좌"] = nearest(is_adult & (cs["시간대"] == EVE))
    stats["가장 가까운 성인 주말 강좌"] = nearest(is_adult & cs["시간대"].isin(WEEKEND))
    stats["가장 가까운 초등학생 참여 가능 강좌"] = nearest(cs["대상군"].isin([ELEM, MIXED]))
    stats["가장 가까운 7세 이하 참여 가능 강좌"] = nearest(cs["대상군"].isin([T_ONLY, MIXED]))
    stats["가장 가까운 유아 전용 강좌"] = nearest(cs["대상군"] == T_ONLY)
    eve_by = adult_slots[adult_slots["시간대"] == EVE].groupby("기관").size().sort_values(ascending=False)
    stats["성인 평일 저녁 칸이 가장 많은 기관"] = {"기관": eve_by.index[0], "칸": int(eve_by.iloc[0]),
                                        "센터까지_m": int(V[V["기관"] == eve_by.index[0]]["센터까지_m"].iloc[0])}
    teen = P[P["대상(원문)"].fillna("").str.contains("중학|중등|고등|청소년")]
    stats["중·고등학생이 대상에 들어 있는 강좌"] = [{"기관": r["기관"], "강좌명": r["강좌명"], "대상": r["대상(원문)"]} for _, r in teen.iterrows()]

    # 경계 민감도. 기준점은 확인했지만, 기관 좌표에는 오차가 있을 수 있고 '1km'라는 선도 임의로 그은 것이다.
    # 그래서 기준점을 사방으로 50m 옮기거나 반경을 바꿨을 때 '1km 안'의 결과가 어떻게 달라지는지 함께 계산한다.
    scen = [("기준: 반경 1,000m", cx, cy, 1000),
            ("기준점을 북쪽으로 50m", cx, cy + 50, 1000), ("기준점을 남쪽으로 50m", cx, cy - 50, 1000),
            ("기준점을 동쪽으로 50m", cx + 50, cy, 1000), ("기준점을 서쪽으로 50m", cx - 50, cy, 1000),
            ("반경 900m", cx, cy, 900), ("반경 1,100m", cx, cy, 1100), ("반경 1,200m", cx, cy, 1200)]
    have = set(courses["기관"].unique())
    src_of = dict(zip(courses["기관"], courses["출처"]))
    names = {"가장 가까운 성인 평일 저녁 수업 기관": set(adult_slots[adult_slots["시간대"] == EVE]["기관"]),
             "가장 가까운 성인 주말 수업 기관": set(adult_slots[adult_slots["시간대"].isin(WEEKEND)]["기관"]),
             "가장 가까운 초등학생 참여 가능 강좌 기관": set(cs[cs["대상군"].isin([ELEM, MIXED])]["기관"]),
             "가장 가까운 7세 이하 참여 가능 강좌 기관": set(cs[cs["대상군"].isin([T_ONLY, MIXED])]["기관"])}

    def inside_of(x, y, rad):
        return sorted(v["기관"] for _, v in V.iterrows() if v["기관"] in have and math.hypot(v["x"] - x, v["y"] - y) <= rad)

    def near(ns, x, y):
        return min((math.hypot(v["x"] - x, v["y"] - y), v["기관"]) for _, v in V.iterrows() if v["기관"] in ns)[1]
    sens, base_in = [], inside_of(cx, cy, 1000)
    for name, x, y, rad in scen:
        inside = inside_of(x, y, rad)
        sub = cs[cs["기관"].isin(inside)]
        a = adult_stats(sub[sub["대상군"].isin([ADULT, UNSPEC])])
        aj = adult_stats(sub[sub["대상군"].isin([ADULT, UNSPEC]) & (sub["출처"] == "주민자치센터")])
        diff = ["+" + k for k in inside if k not in base_in] + ["-" + k for k in base_in if k not in inside]
        row = {"가정": name, "강좌가 있는 기관 수": len(inside), "성인으로 본 칸": a["칸 수"], "평일 18시 전": a["평일 18시 전"], "평일 저녁": a["평일 저녁"], "주말": a["주말"],
               "주민자치센터의 성인 평일 저녁·주말 칸": aj["평일 저녁"] + aj["주말"],
               "평일 저녁 수업을 여는 기관": ", ".join(sorted(set(sub[sub["대상군"].isin([ADULT, UNSPEC]) & (sub["시간대"] == EVE)]["기관"]))) or "없음",
               "초등학생 참여 가능 칸": int(sub["대상군"].isin([ELEM, MIXED]).sum()), "7세 이하 참여 가능 칸": int(sub["대상군"].isin([T_ONLY, MIXED]).sum())}
        row.update({k: near(ns, x, y) for k, ns in names.items()})
        row["기준과 달라진 기관"] = ", ".join(diff) or "없음"
        sens.append(row)
    b0, r1s = sens[0], stats["반경 1km"]
    assert (b0["강좌가 있는 기관 수"], b0["성인으로 본 칸"], b0["평일 저녁"], b0["주말"]) == (
        r1s["기관 수"], r1s["성인으로 본 수업"]["칸 수"], r1s["성인으로 본 수업"]["평일 저녁"], r1s["성인으로 본 수업"]["주말"]), "민감도 기준 행이 반경 1km 결과와 다르다"
    common = sorted(set.intersection(*[set(inside_of(x, y, rad)) for _, x, y, rad in scen]))
    stats["경계 민감도"] = {
        "가정 수": len(scen), "가정별": sens,
        "성인 평일 저녁 칸의 범위": [min(r["평일 저녁"] for r in sens), max(r["평일 저녁"] for r in sens)],
        "성인 주말 칸의 범위": [min(r["주말"] for r in sens), max(r["주말"] for r in sens)],
        "성인 주말 칸이 0인 가정": [r["가정"] for r in sens if r["주말"] == 0],
        "성인 주말 칸이 생기는 가정": [r["가정"] for r in sens if r["주말"] > 0],
        "7세 이하 참여 가능 칸이 0인 가정": [r["가정"] for r in sens if r["7세 이하 참여 가능 칸"] == 0],
        "7세 이하 참여 가능 칸이 생기는 가정": [r["가정"] for r in sens if r["7세 이하 참여 가능 칸"] > 0],
        "모든 가정에서 주민자치센터의 성인 평일 저녁·주말 칸이 0인가": all(r["주민자치센터의 성인 평일 저녁·주말 칸"] == 0 for r in sens),
        "가정별 평일 저녁 수업을 여는 기관": sorted({r["평일 저녁 수업을 여는 기관"] for r in sens}),
        "어느 가정에서도 안에 드는 기관": common,
        "어느 가정에서도 안에 드는 주민자치센터": [k for k in common if src_of[k] == "주민자치센터"],
        "가정에 따라 안팎이 바뀌는 기관": sorted({d[1:] for r in sens for d in r["기준과 달라진 기관"].split(", ") if d != "없음"})}
    for k in names:
        stats["경계 민감도"]["가정별 " + k] = sorted({r[k] for r in sens})
    L += ["## 경계 민감도: 기준점을 50m 옮기거나 반경을 바꾸면 '1km 안'의 결과가 어떻게 바뀌나\n",
          "기준점은 확인했지만 기관 좌표에는 오차가 있을 수 있고 '1km'라는 선도 임의로 그은 것이다. 그래서 여덟 가지 가정으로 다시 셌다. 강좌 칸 기준이다.\n",
          md(pd.DataFrame(sens)) + "\n",
          "어느 가정에서도 안에 드는 기관: %s.\n" % ", ".join(common)]

    # ---------- 걸어서 가는 길 기준 ----------
    # 직선거리 대신, 센터에서 기관까지 걸어서 가는 길의 거리로 '가까운 범위'를 잡는다. 주된 기준은 걸어서 20분(시속 4km, 보행 약 1,333m)이다.
    assert courses["보행거리_m"].notna().all(), "보행 경로가 없는 기관이 있다. collect_walk_routes.py 와 build_programs.py 를 다시 실행할 것"
    wsrc = json.load(open(os.path.join(RAW, "kakao_walk_routes.json"), encoding="utf-8"))
    PER_MIN = 4000 / 60.0
    stats["보행 경로의 근거"] = ("센터에서 각 기관까지 걸어서 가는 길은 카카오맵 도보 경로(최단 경로, %s 조회)로 쟀다. "
                          "걷는 시간은 보행 거리를 시속 4km(분속 약 66.7m)로 나눠 계산했다. 건널목 대기나 오르막은 반영하지 못했다" % wsrc["조회일"])
    # 카카오맵의 기본 경로(큰길 우선)로 재면 걸어서 20분 안이 어떻게 달라지는지 함께 남긴다
    vw = pd.read_csv(os.path.join(PROC, "venues_walk.csv"))
    lim20_ = 20 * PER_MIN
    stats["큰길 우선 경로로 잰 경우"] = {
        "20분 안 기관 수(최단)": int((vw["보행거리_m"] <= lim20_).sum()), "20분 안 기관 수(큰길 우선)": int((vw["큰길우선_m"] <= lim20_).sum()),
        "큰길 우선이면 빠지는 기관": [{"기관": r["기관"], "최단_m": int(r["보행거리_m"]), "큰길우선_m": int(r["큰길우선_m"])}
                              for _, r in vw[(vw["보행거리_m"] <= lim20_) & (vw["큰길우선_m"] > lim20_)].iterrows()]}
    WALKS = [("걸어서 10분", 10), ("걸어서 15분", 15), ("걸어서 20분", 20), ("걸어서 25분", 25)]
    zrows = []
    for label, mnt in WALKS:
        lim = mnt * PER_MIN
        _, st = part_stats(cs[cs["보행거리_m"] <= lim], courses[courses["보행거리_m"] <= lim], other[other["보행거리_m"] <= lim])
        evs = adult_slots[(adult_slots["보행거리_m"] <= lim) & (adult_slots["시간대"] == EVE)]
        st["성인 평일 저녁 수업을 여는 기관"] = [{"기관": k, "칸": int(v)} for k, v in evs.groupby("기관").size().sort_values(ascending=False).items()]
        stats[label] = st
        a = st["성인으로 본 수업"]
        zrows.append({"범위": label + " 안", "강좌가 있는 기관 수": st["기관 수"], "성인으로 본 칸": a["칸 수"], "평일 18시 전": a["평일 18시 전"], "평일 저녁": a["평일 저녁"], "주말": a["주말"],
                      "평일 저녁 수업을 여는 기관": ", ".join("%s %d칸" % (x["기관"], x["칸"]) for x in st["성인 평일 저녁 수업을 여는 기관"]) or "없음",
                      "초등학생 참여 가능 칸": st["초등학생이 참여할 수 있는 칸"], "7세 이하 참여 가능 칸": st["7세 이하가 참여할 수 있는 칸"], "기관": ", ".join(st["기관"])})
    a = stats["반경 1km"]["성인으로 본 수업"]
    zrows.append({"범위": "(참고) 직선 1km 안", "강좌가 있는 기관 수": stats["반경 1km"]["기관 수"], "성인으로 본 칸": a["칸 수"], "평일 18시 전": a["평일 18시 전"], "평일 저녁": a["평일 저녁"], "주말": a["주말"],
                  "평일 저녁 수업을 여는 기관": ", ".join("%s %d칸" % (x["기관"], x["칸"]) for x in stats["반경 1km 성인 평일 저녁 수업을 여는 기관"]) or "없음",
                  "초등학생 참여 가능 칸": stats["반경 1km"]["초등학생이 참여할 수 있는 칸"], "7세 이하 참여 가능 칸": stats["반경 1km"]["7세 이하가 참여할 수 있는 칸"], "기관": ", ".join(stats["반경 1km"]["기관"])})
    lim20 = 20 * PER_MIN
    for src in ("주민자치센터", "도서관"):
        _, st = part_stats(cs[(cs["보행거리_m"] <= lim20) & (cs["출처"] == src)], courses[(courses["보행거리_m"] <= lim20) & (courses["출처"] == src)],
                           other[(other["보행거리_m"] <= lim20) & (other["출처"] == src)])
        stats["걸어서 20분 " + src] = st
    assert stats["걸어서 20분"]["기관 수"] == stats["걸어서 20분 주민자치센터"]["기관 수"] + stats["걸어서 20분 도서관"]["기관 수"], "걸어서 20분 안에 주민자치센터·도서관 말고 다른 기관이 있다"
    ev20 = adult_slots[(adult_slots["보행거리_m"] <= lim20) & (adult_slots["시간대"] == EVE)]
    stats["걸어서 20분 성인 평일 저녁 수업을 여는 기관"] = [
        {"기관": k[0], "출처": k[1], "센터까지_m": int(k[2]), "보행거리_m": int(round(k[3])), "걸어서_분": int(round(k[3] / PER_MIN)), "칸": len(x),
         "요일": [dd for dd in "월화수목금" if dd in set(x["요일"])], "가장 늦은 시작": x["시작"].max(), "그중 대상을 성인으로 명시한 칸": int((x["대상군"] == ADULT).sum())}
        for k, x in ev20.groupby(["기관", "출처", "센터까지_m", "보행거리_m"])]
    stats["전체 성인으로 본 수업"] = adult_stats(adult_slots)
    stats["전체 대상을 성인으로 명시한 수업"] = adult_stats(adult_slots[adult_slots["대상군"] == ADULT])

    def nearest_walk(mask):
        x = cs[mask].sort_values(["보행거리_m", "기관", "강좌명"])
        if x.empty:
            return None
        r0 = x.iloc[0]
        return {"기관": r0["기관"], "센터까지_m": int(r0["센터까지_m"]), "보행거리_m": int(round(r0["보행거리_m"])), "걸어서_분": int(round(r0["보행거리_m"] / PER_MIN)),
                "강좌 예": r0["강좌명"], "대상군": r0["대상군"], "그 기관의 해당 칸 수": int((cs[mask]["기관"] == r0["기관"]).sum())}
    stats["걸어서 가장 가까운 성인 평일 저녁 강좌"] = nearest_walk(is_adult & (cs["시간대"] == EVE))
    stats["걸어서 가장 가까운 성인 주말 강좌"] = nearest_walk(is_adult & cs["시간대"].isin(WEEKEND))
    stats["걸어서 가장 가까운 초등학생 참여 가능 강좌"] = nearest_walk(cs["대상군"].isin([ELEM, MIXED]))
    stats["걸어서 가장 가까운 7세 이하 참여 가능 강좌"] = nearest_walk(cs["대상군"].isin([T_ONLY, MIXED]))
    vh = V[V["기관"].isin(set(courses["기관"].unique()))].copy()
    vh["걸어서_분"] = (vh["보행거리_m"] / PER_MIN).round().astype(int)
    vin, vout = vh[vh["보행거리_m"] <= lim20].sort_values("보행거리_m"), vh[vh["보행거리_m"] > lim20].sort_values("보행거리_m")
    stats["걸어서 20분 경계"] = {"안에서 가장 먼 기관": {"기관": vin.iloc[-1]["기관"], "보행거리_m": int(round(vin.iloc[-1]["보행거리_m"])), "걸어서_분": int(vin.iloc[-1]["걸어서_분"])},
                           "밖에서 가장 가까운 기관": {"기관": vout.iloc[0]["기관"], "보행거리_m": int(round(vout.iloc[0]["보행거리_m"])), "걸어서_분": int(vout.iloc[0]["걸어서_분"])}}
    # 직선으로는 1.2km 안인데 걸어서는 20분을 넘는 기관(직선거리 기준을 버린 이유를 보여 주는 예)
    far = vh[(vh["센터까지_m"] <= 1200) & (vh["보행거리_m"] > lim20)].sort_values("센터까지_m")
    stats["직선거리보다 걷는 길이 훨씬 먼 기관"] = [{"기관": r["기관"], "센터까지_m": int(r["센터까지_m"]), "보행거리_m": int(round(r["보행거리_m"])), "걸어서_분": int(r["걸어서_분"])} for _, r in far.iterrows()]
    L += ["## 걸어서 가는 길 기준 (주된 기준)\n", stats["보행 경로의 근거"] + ". 범위는 반올림하지 않은 보행 거리로 판정했다(걸어서 10분 = 666.7m, 15분 = 1,000m, 20분 = 1,333.3m, 25분 = 1,666.7m 이하).\n",
          md(pd.DataFrame(zrows)) + "\n",
          "기관별 직선거리와 걸어서 가는 길(강좌가 있는 기관, 가까운 순):\n",
          md(vh.sort_values("보행거리_m")[["기관", "센터까지_m", "보행거리_m", "걸어서_분"]].rename(columns={"센터까지_m": "직선거리_m"})) + "\n"]

    # 인구: 총인구는 SGIS의 총인구 항목(tot_ppltn)을 쓴다. 연령대 비율의 분모는 연령대(0~99세, 10세 단위) 합이다.
    for k in ("반경 500m", "반경 1km"):
        a, tot = pop[k]["연령대"], pop[k]["연령대 합"]
        st = {"집계구 수": pop[k]["집계구 수"], "총인구": int(pop[k]["총인구"]), "연령대 합": int(tot), "값이 없는 연령 칸(합계)": pop[k]["값이 없는 연령 칸 수"]["합계"],
              "그중 N/A로 온 칸": pop[k]["값이 없는 연령 칸 수"]["N/A로 온 칸"], "그중 응답에 없는 칸": pop[k]["값이 없는 연령 칸 수"]["응답에 없는 칸"],
              "0~9세": int(a["0~9세"]), "10~19세": int(a["10~19세"]),
              "20~59세": int(sum(a[x] for x in ("20~29세", "30~39세", "40~49세", "50~59세"))),
              "60~99세": int(sum(a[x] for x in ("60~69세", "70~79세", "80~89세", "90~99세"))),
              "가구": int(pop[k]["가구"]), "1인가구": int(pop[k]["1인가구"]),
              "확인: 70~99세 합": int(pop[k]["확인: 70~99세 합"]), "확인: age_type 40 값의 합": int(pop[k]["확인: age_type 40 값의 합"])}
        st["60~99세 비율"] = st["60~99세"] / tot
        st["20~59세 비율"] = st["20~59세"] / tot
        st["0~19세 비율"] = (st["0~9세"] + st["10~19세"]) / tot
        st["1인가구 비율"] = st["1인가구"] / st["가구"]
        stats["인구 " + k] = st
    stats["인구 기준 연도"] = pop["기준 연도"]
    stats["인구 집계 방법"] = ("SGIS 집계구 통계. 집계구의 중심점이 반경 안에 드는 집계구를 합쳤다. 총인구는 SGIS의 총인구 항목이고, 연령대 비율은 0~99세를 10세 단위로 받은 값의 합을 분모로 계산했다. "
                         "연령대 합이 총인구와 조금 다른데(작은 값은 가려지고 일부 값은 조정되는 것으로 보이나 원인은 확인하지 못했다) 두 값을 표에 함께 적는다. "
                         "age_type 40 은 70~99세 합과 거의 같은 값이어서(표의 '확인' 열) 다른 연령대와 겹치는 것으로 보고 쓰지 않았다. 100세 이상은 따로 받지 못했다")
    pr = pd.DataFrame([dict(범위=k.replace("인구 ", ""), **{c: (("%.1f%%" % (100 * v)) if "비율" in c else v) for c, v in stats[k].items()})
                       for k in ("인구 반경 500m", "인구 반경 1km")])
    L += ["## 인구와 가구 (%s년)\n" % pop["기준 연도"], stats["인구 집계 방법"] + ".\n", md(pr) + "\n"]

    Lc = pd.read_csv(os.path.join(PROC, "lectures.csv"), dtype=str)
    q4 = Lc[(Lc["impl_start_dt"].fillna("") <= "2026.12.31") & (Lc["impl_finish_dt"].fillna("") >= "2026.10.01")]
    O["강좌(전체 기간)"] = O["ord_cd"].map(Lc.groupby("ord_cd").size()).fillna(0).astype(int)
    O["강좌(2026년 4분기)"] = O["ord_cd"].map(q4.groupby("ord_cd").size()).fillna(0).astype(int)
    sg, near_o = O[O["구"] == "서구"], O[O["센터까지_m"] <= 1000]
    stats["평생학습포털"] = {"전체 기관": len(O), "전체 강좌": len(Lc), "기간이 2026년 4분기와 겹치는 강좌": len(q4),
                        "서구 기관": len(sg), "서구 기관 중 강좌가 한 건이라도 있는 곳": int((sg["강좌(전체 기간)"] > 0).sum()),
                        "서구 기관의 강좌(전체 기간)": int(sg["강좌(전체 기간)"].sum()), "서구 기관의 강좌(2026년 4분기)": int(sg["강좌(2026년 4분기)"].sum()),
                        "센터 1km 안 기관": len(near_o), "센터 1km 안 기관 중 강좌가 있는 곳": int((near_o["강좌(전체 기간)"] > 0).sum()),
                        "센터 1km 안 강좌(2026년 4분기)": int(near_o["강좌(2026년 4분기)"].sum())}
    t = near_o.sort_values("센터까지_m")[["ins_name", "센터까지_m", "강좌(전체 기간)", "강좌(2026년 4분기)"]].rename(columns={"ins_name": "기관"})
    L += ["## 참고: 대구 평생학습포털에 등록된 기관과 강좌 (센터 1km 안)\n",
          "대구 평생학습포털(공공데이터포털 API)에는 기관 %d곳, 강좌 %d건이 있다. 서구 기관은 %d곳이고 그중 강좌가 한 건이라도 올라온 곳은 %d곳이다. "
          "강좌 기간이 2026년 4분기(10~12월)와 겹치는 서구 기관의 강좌는 %d건이다(조회일에 운영 중이라는 뜻은 아니다). 이 포털 말고 다른 통합 자료가 있는지는 조사하지 않았다.\n" % (
              len(O), len(Lc), len(sg), stats["평생학습포털"]["서구 기관 중 강좌가 한 건이라도 있는 곳"], stats["평생학습포털"]["서구 기관의 강좌(2026년 4분기)"]),
          md(t) + "\n"]

    json.dump(stats, open(os.path.join(OUT, "stats_diagnosis.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    open(os.path.join(OUT, "동네진단_표.md"), "w", encoding="utf-8").write("\n".join(L))

    all_n = int(courses["기관"].nunique())
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.0))
    panels = [("센터에서 걸어서 20분 안(기관 %d곳)" % stats["걸어서 20분"]["기관 수"], cs[cs["보행거리_m"] <= 20 * 4000 / 60.0]),
              ("모은 강좌 전체(서구 %d개 기관)" % all_n, cs)]
    for ax, (label, part) in zip(axes, panels):
        m = matrix(part)
        ax.imshow(m.values, cmap="YlGnBu", aspect="auto", vmin=0)
        ax.set_xticks(range(len(BANDS)))
        ax.set_xticklabels([b.replace("(", "\n(") for b in BANDS], fontsize=7.5)
        ax.set_yticks(range(len(GROUPS)))
        ax.set_yticklabels([x.replace("(", "\n(") for x in GROUPS], fontsize=8)
        for i in range(m.shape[0]):
            for j in range(m.shape[1]):
                v = int(m.values[i, j])
                ax.text(j, i, str(v), ha="center", va="center", fontsize=11, color=("white" if v > m.values.max() * 0.55 else "black"))
        ax.set_title("%s, 주간 수업 칸 수" % label, fontsize=10)
    fig.text(0.01, 0.01, "2026년 4분기 정기 강좌 목록 기준(수업 시작 시각으로 구분). 걷는 길은 카카오맵 도보 경로(최단), 시속 4km. 자료: 대구 서구청 통합예약, 서구통합도서관 8곳. "
                         "노인복지관·종합사회복지관·학교·지역아동센터·민간 학원은 포함하지 못함.\n"
                         "색의 진하기는 그림마다 따로 맞춘 것이라 왼쪽과 오른쪽을 색으로 비교할 수 없다(칸 안의 숫자를 볼 것).", fontsize=7, color="gray")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(OUT, "fig_timetable.png"), dpi=170)
    r1, r2 = stats["반경 1km"], stats["반경 2km"]
    print(json.dumps({"전체": stats["전체"], "1km 성인": r1["성인으로 본 수업"], "1km 명시": r1["그중 대상을 성인으로 명시한 수업"], "1km 미기재": r1["그중 대상 미기재 수업"],
                      "1km 주민자치센터 성인": stats["반경 1km 주민자치센터"]["성인으로 본 수업"], "1km 도서관 성인": stats["반경 1km 도서관"]["성인으로 본 수업"],
                      "1km 저녁 기관": stats["반경 1km 성인 평일 저녁 수업을 여는 기관"],
                      "1km 초등 칸": r1["초등학생이 참여할 수 있는 칸"], "1km 유아 칸": r1["7세 이하가 참여할 수 있는 칸"], "1km 미상": r1["일정을 읽지 못한 강좌"],
                      "1km 기관": [r1["기관 수"], r1["일정을 확인한 기관 수"], r1["기관"]],
                      "2km 성인": r2["성인으로 본 수업"], "2km 명시": r2["그중 대상을 성인으로 명시한 수업"], "2km 유아 칸": r2["7세 이하가 참여할 수 있는 칸"],
                      "가까운": {k: stats[k] for k in stats if k.startswith("가장 가까운")}, "저녁 최다": stats["성인 평일 저녁 칸이 가장 많은 기관"],
                      "민감도": {k: v for k, v in stats["경계 민감도"].items() if k != "가정별"},
                      "걸어서 20분": {k: stats["걸어서 20분"][k] for k in ("기관 수", "일정을 확인한 기관 수", "기관", "성인으로 본 수업", "그중 대상을 성인으로 명시한 수업", "그중 대상 미기재 수업", "초등학생이 참여할 수 있는 칸", "7세 이하가 참여할 수 있는 칸")},
                      "걸어서 20분 주민자치센터": stats["걸어서 20분 주민자치센터"]["성인으로 본 수업"], "걸어서 20분 저녁 기관": stats["걸어서 20분 성인 평일 저녁 수업을 여는 기관"],
                      "걸어서 가까운": {k: stats[k] for k in stats if k.startswith("걸어서 가장 가까운")}, "경계": stats["걸어서 20분 경계"], "돌아가는 기관": stats["직선거리보다 걷는 길이 훨씬 먼 기관"],
                      "전체 성인": stats["전체 성인으로 본 수업"], "전체 성인 명시": stats["전체 대상을 성인으로 명시한 수업"],
                      "위치": stats["센터 위치의 근거"], "빠진 것": stats["포함하지 못한 것"]}, ensure_ascii=False, default=str, indent=1))


if __name__ == "__main__":
    main()
