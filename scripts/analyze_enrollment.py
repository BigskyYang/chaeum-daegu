# -*- coding: utf-8 -*-
"""도서관 강좌의 '정원 및 신청현황'으로, 어느 시간대·대상의 강좌에 신청이 차는지 본다(수요를 짐작하는 간접 신호).

입력: data/raw/seogu_library_enrollment.txt (서구통합도서관 누리집, 2026-11-19 조회), data/processed/programs.csv, venues.csv
출력: 분석/stats_enrollment.json, 분석/신청현황_표.md
규칙
  - 접수 전(접수예정)인 강좌와 하루만 열리는 강좌는 뺀다(강좌 표 build_programs.py 와 같은 기준).
  - 같은 강좌가 '(추가모집)' 같은 꼬리표만 달리해 두 번 올라온 것은 한 강좌로 보고 신청과 정원을 더한다.
    두 줄의 정원이 서로 겹치지 않는다는 가정이다(확인하지 못했다). 그래서 이 강좌들을 뺀 값도 함께 낸다.
  - 신청 = 온라인 신청 + 오프라인 신청, 정원 = 온라인 정원 + 오프라인 정원. 누리집에 적힌 값 그대로다(신청이 정원보다 큰 값도 그대로 둔다).
  - 대상과 시간대는 build_programs.py 의 target_group, slots, band 를 그대로 쓴다.
읽을 때 주의
  - 신청률은 '신청한 사람 수 ÷ 정원'이다. 실제로 나온 사람 수(참석률)가 아니다.
  - 도서관 강좌만의 자료다. 주민자치센터·문화회관 강좌의 신청 현황은 모으지 않았다.
  - 강좌마다 내용·강사·정원이 달라서, 시간대 차이가 곧 시간대 탓이라고 말할 수는 없다.
"""
import json
import os
import re
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_programs import ADULT, ELEM, MIXED, TODDLER_ONLY, band, slots, target_group  # noqa: E402
from util import OUT, PROC, RAW  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
DAY = ("평일 오전(12시 전)", "평일 이른 오후(12~15시)", "평일 늦은 오후(15~18시)")
WHEN = ["평일 18시 전", "평일 저녁(18시 이후)", "주말"]


def when_of(b):
    return "평일 18시 전" if b in DAY else ("평일 저녁(18시 이후)" if b.startswith("평일 저녁") else "주말")


def md(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(out)


def load():
    rows, venue, skipped = {}, None, {"접수 전": 0, "하루짜리": 0}
    for ln in open(os.path.join(RAW, "seogu_library_enrollment.txt"), encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("@@"):
            venue = ln[2:].split("|")[0].strip()
            continue
        if not ln.strip() or ln.startswith("#"):
            continue
        title, target, when, cap, status = [x.strip() for x in ln.split(" ## ")]
        period, days, time = [x.strip() for x in when.split(" | ")]
        if status == "접수예정":
            skipped["접수 전"] += 1
            continue
        if "~" not in period:
            skipped["하루짜리"] += 1
            continue
        parts = re.findall(r"(온라인|오프라인)\s*(\d+)\s*/\s*(\d+)", cap)
        assert parts, cap
        wait = re.search(r"대기자\s*(\d+)\s*/\s*(\d+)", cap)
        s = slots(days + " " + time)
        assert len(s) == 1, (title, days, time, s)
        base = re.sub(r"\(추가모집\)|★[^★]*★", "", title).strip()
        key = (venue, base, when)
        r = rows.setdefault(key, {"기관": venue, "강좌명": base, "대상(원문)": target, "대상군": target_group(target, title), "요일": s[0][0],
                                  "시작": "%02d:%02d" % divmod(s[0][1], 60), "시간대": band(s[0][0], s[0][1]), "신청": 0, "정원": 0, "대기자": 0,
                                  "오프라인 정원": 0, "오프라인 신청": 0, "합친 줄 수": 0})
        r["신청"] += sum(int(a) for _, a, _ in parts)
        r["정원"] += sum(int(b) for _, _, b in parts)
        r["오프라인 정원"] += sum(int(b) for k, _, b in parts if k == "오프라인")
        r["오프라인 신청"] += sum(int(a) for k, a, _ in parts if k == "오프라인")
        r["대기자"] += int(wait.group(1)) if wait else 0
        r["합친 줄 수"] += 1
    return pd.DataFrame(list(rows.values())), skipped


def summarize(df):
    n = len(df)
    if not n:
        return {"강좌 수": 0}
    return {"강좌 수": n, "신청": int(df["신청"].sum()), "정원": int(df["정원"].sum()), "신청률": float(df["신청"].sum() / df["정원"].sum()),
            "정원이 찬 강좌 수": int((df["신청"] >= df["정원"]).sum()), "신청이 정원의 절반에 못 미친 강좌 수": int((df["신청"] < df["정원"] / 2).sum()),
            "대기자가 있는 강좌 수": int((df["대기자"] > 0).sum()), "대기자 합": int(df["대기자"].sum())}


def main():
    df, skipped = load()
    df["때"] = df["시간대"].map(when_of)
    V = pd.read_csv(os.path.join(PROC, "venues.csv"))
    df = df.merge(V[["기관", "센터까지_m"]], on="기관", how="left")
    assert df["센터까지_m"].notna().all()
    # 강좌 표(programs.csv)의 도서관 강좌와 같은 묶음인지 확인한다: 기관별 강좌 수와 (요일, 시작) 구성이 같아야 한다
    P = pd.read_csv(os.path.join(PROC, "programs.csv"))
    S = pd.read_csv(os.path.join(PROC, "program_slots.csv"))
    lib = S[(S["출처"] == "도서관") & (S["종류"] == "강좌")]
    for v, g in df.groupby("기관"):
        a = sorted(zip(g["요일"], g["시작"], g["대상군"]))
        b = sorted(zip(lib[lib["기관"] == v]["요일"], lib[lib["기관"] == v]["시작"], lib[lib["기관"] == v]["대상군"]))
        assert a == b, "강좌 표와 신청 현황의 구성이 다르다: %s\n%s\n%s" % (v, [x for x in a if x not in b], [x for x in b if x not in a])
    assert len(df) == int(((P["출처"] == "도서관") & (P["종류"] == "강좌")).sum())

    adult = df[df["대상군"] == ADULT]
    kid = df[df["대상군"].isin([ELEM, MIXED])]
    tod = df[df["대상군"].isin([TODDLER_ONLY, MIXED])]
    won = "원고개도서관"
    off0 = df[(df["오프라인 정원"] > 0)].groupby("기관").agg(강좌=("강좌명", "size"), 오프라인정원=("오프라인 정원", "sum"), 오프라인신청=("오프라인 신청", "sum")).reset_index()
    stats = {"조회일": "2026-11-19", "출처": "대구 서구통합도서관 누리집 온라인수강신청 목록의 '정원 및 신청현황'",
             "강좌 수": len(df), "기관 수": int(df["기관"].nunique()), "뺀 것": skipped, "두 줄을 한 강좌로 합친 것": int((df["합친 줄 수"] > 1).sum()),
             "대상군별 강좌 수": {k: int(v) for k, v in df.groupby("대상군").size().items()},
             "성인": {w: summarize(adult[adult["때"] == w]) for w in WHEN},
             "성인(원고개도서관 제외)": {w: summarize(adult[(adult["때"] == w) & (adult["기관"] != won)]) for w in WHEN},
             "성인 전체": summarize(adult),
             "초등학생이 참여할 수 있는 강좌": {w: summarize(kid[kid["때"] == w]) for w in WHEN},
             "7세 이하가 참여할 수 있는 강좌": summarize(tod),
             "오프라인 정원이 있는 강좌의 오프라인 신청": off0.to_dict("records"),
             "합친 강좌": df[df["합친 줄 수"] > 1][["기관", "강좌명", "대상군", "때", "신청", "정원"]].to_dict("records"),
             "합친 강좌를 뺀 값": {"성인": {w: summarize(adult[(adult["때"] == w) & (adult["합친 줄 수"] == 1)]) for w in WHEN},
                              "초등학생이 참여할 수 있는 강좌": {w: summarize(kid[(kid["때"] == w) & (kid["합친 줄 수"] == 1)]) for w in WHEN},
                              "7세 이하가 참여할 수 있는 강좌": summarize(tod[tod["합친 줄 수"] == 1])},
             "원고개도서관의 오프라인 신청이 모두 0인가": bool((df[df["기관"] == won]["오프라인 신청"] == 0).all() and (df[df["기관"] == won]["오프라인 정원"] > 0).any())}
    ev = adult[adult["때"] == WHEN[1]]
    stats["성인 평일 저녁 강좌(기관별)"] = [dict(기관=v, 센터까지_m=int(g["센터까지_m"].iloc[0]), **summarize(g)) for v, g in sorted(ev.groupby("기관"), key=lambda x: x[1]["센터까지_m"].iloc[0])]
    cols = ["기관", "센터까지_m", "강좌명", "요일", "시작", "신청", "정원", "대기자"]
    stats["성인 평일 저녁 강좌 목록"] = ev.sort_values(["센터까지_m", "요일", "시작"])[cols].to_dict("records")
    stats["성인 주말 강좌 목록"] = adult[adult["때"] == WHEN[2]].sort_values(["센터까지_m", "요일", "시작"])[cols].to_dict("records")
    stats["7세 이하가 참여할 수 있는 강좌 목록"] = tod.sort_values(["센터까지_m", "요일", "시작"])[cols].to_dict("records")
    json.dump(stats, open(os.path.join(OUT, "stats_enrollment.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def rows_of(block):
        out = []
        for w in WHEN:
            x = block[w]
            if x["강좌 수"]:
                out.append({"시간대": w, "강좌 수": x["강좌 수"], "신청": x["신청"], "정원": x["정원"], "신청률": "%.0f%%" % (100 * x["신청률"]),
                            "정원이 찬 강좌": x["정원이 찬 강좌 수"], "절반에 못 미친 강좌": x["신청이 정원의 절반에 못 미친 강좌 수"],
                            "대기자가 있는 강좌": x["대기자가 있는 강좌 수"], "대기자 합": x["대기자 합"]})
        return out
    c2 = ["시간대", "강좌 수", "신청", "정원", "신청률", "정원이 찬 강좌", "절반에 못 미친 강좌", "대기자가 있는 강좌", "대기자 합"]
    L = ["# 도서관 강좌의 신청 현황 (자동 생성)\n",
         "%s. 조회일 %s. 도서관 %d곳의 강좌 %d개(접수 전 %d개와 하루짜리 %d개는 뺐고, 같은 강좌가 두 줄로 올라온 %d건은 합쳤다).\n" % (
             stats["출처"], stats["조회일"], stats["기관 수"], len(df), skipped["접수 전"], skipped["하루짜리"], stats["두 줄을 한 강좌로 합친 것"]),
         "신청률 = 신청한 사람 수 ÷ 정원. 실제로 나온 사람 수가 아니다. 강좌마다 내용과 정원이 달라 시간대 차이를 시간대 탓으로만 볼 수는 없다. 표의 '센터까지_m'는 센터에서 도서관까지의 직선거리다(걸어서 가는 길의 거리는 `동네진단_표.md`에 있다).\n",
         "## 성인 강좌 (대상을 성인으로 명시한 강좌)\n", md(rows_of(stats["성인"]), c2) + "\n",
         "## 성인 강좌 — 원고개도서관을 뺀 값\n",
         "원고개도서관은 오프라인 정원이 있는 모든 강좌의 오프라인 신청이 0으로 적혀 있다. 오프라인 접수분이 누리집에 반영되지 않았을 수 있어, 이 도서관을 뺀 값을 함께 적는다.\n",
         md(rows_of(stats["성인(원고개도서관 제외)"]), c2) + "\n",
         "## 두 줄을 한 강좌로 합친 것과, 그것을 뺀 값\n",
         "같은 강좌가 '(추가모집)' 같은 꼬리표만 달리해 두 줄로 올라온 %d건은 두 줄의 신청과 정원을 더했다. 두 줄의 정원이 겹치지 않는다는 가정이고, 확인하지는 못했다. 아래는 합친 강좌와, 그 강좌들을 뺐을 때의 값이다.\n" % stats["두 줄을 한 강좌로 합친 것"],
         md(stats["합친 강좌"], ["기관", "강좌명", "대상군", "때", "신청", "정원"]) + "\n",
         "성인 강좌(합친 강좌 제외):\n", md(rows_of(stats["합친 강좌를 뺀 값"]["성인"]), c2) + "\n",
         "초등학생이 참여할 수 있는 강좌(합친 강좌 제외):\n", md(rows_of(stats["합친 강좌를 뺀 값"]["초등학생이 참여할 수 있는 강좌"]), c2) + "\n",
         "## 성인 평일 저녁 강좌 (기관별, 센터에서 가까운 순)\n",
         md([dict(r, 신청률="%.0f%%" % (100 * r["신청률"])) for r in stats["성인 평일 저녁 강좌(기관별)"]], ["기관", "센터까지_m", "강좌 수", "신청", "정원", "신청률", "정원이 찬 강좌 수", "대기자 합"]) + "\n",
         "## 성인 평일 저녁 강좌 목록\n", md(stats["성인 평일 저녁 강좌 목록"], cols) + "\n",
         "## 성인 주말 강좌 목록\n", md(stats["성인 주말 강좌 목록"], cols) + "\n",
         "## 초등학생이 참여할 수 있는 강좌\n", md(rows_of(stats["초등학생이 참여할 수 있는 강좌"]), c2) + "\n",
         "## 7세 이하가 참여할 수 있는 강좌\n", md(stats["7세 이하가 참여할 수 있는 강좌 목록"], cols) + "\n",
         "## 오프라인 정원이 있는 강좌의 오프라인 신청 (기관별)\n", md(stats["오프라인 정원이 있는 강좌의 오프라인 신청"], ["기관", "강좌", "오프라인정원", "오프라인신청"]) + "\n"]
    open(os.path.join(OUT, "신청현황_표.md"), "w", encoding="utf-8").write("\n".join(L))
    print(json.dumps({k: stats[k] for k in ("강좌 수", "뺀 것", "두 줄을 한 강좌로 합친 것", "성인", "성인(원고개도서관 제외)", "성인 평일 저녁 강좌(기관별)", "7세 이하가 참여할 수 있는 강좌",
                                            "초등학생이 참여할 수 있는 강좌", "오프라인 정원이 있는 강좌의 오프라인 신청", "원고개도서관의 오프라인 신청이 모두 0인가")}, ensure_ascii=False, indent=1))
    print(pd.DataFrame(stats["성인 주말 강좌 목록"]).to_string())


if __name__ == "__main__":
    main()
