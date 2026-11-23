# -*- coding: utf-8 -*-
"""모은 강좌 목록을 하나의 표로 합치고, 센터까지의 거리와 대상·요일·시간대를 붙인다.

입력: data/raw/seogu_jumin_programs.txt (주민자치센터), seogu_gu_programs.txt (평생학습센터·문화회관·국민체육센터·뮤직아카데미),
      seogu_library_programs.txt (서구통합도서관 8곳. '작은도서관' 탭에는 강좌가 없었다), data/processed/center.json, organs_geo.csv,
      data/raw/kakao_places.json (행정복지센터·서구문화회관 위치. collect_kakao_places.py 가 만든다)
출력: data/processed/venues.csv, data/processed/programs.csv, data/processed/program_slots.csv
      (venues_walk.csv 가 있으면 걸어서 가는 길의 거리와 시간도 붙인다. 순서: build_programs → collect_walk_routes → build_programs)
규칙
  - 2026년 4분기(10~12월)에 운영 중인 정기 강좌와 연중 강좌만 쓴다. 하루짜리 특강과 3분기 강좌는 뺀다.
  - 이름으로 시설 이용임을 알 수 있는 것(마을문고·체력단련실·헬스센터·헬스클럽·탁구장)은 종류 = '시설 이용'으로 따로 둔다.
    이름으로는 알 수 없지만 하루 6시간 이상 여는 것(예: 헬스교실, 탁구교실)은 '장시간 운영(강습 여부 미확인)'으로 따로 둔다.
    둘 다 강좌 칸 집계에는 넣지 않는다.
  - '주 1회 수업 한 번'을 한 칸(slot)으로 센다. 화·목 수업이면 두 칸이다.
  - 대상은 목록에 적힌 글로 다섯 가지로 나눈다(target_group). 대상이 적혀 있지 않은 구청 강좌는 '대상 미기재(성인으로 가정)'로 따로 둔다.
    대상란이나 반 이름, 강좌 이름에 '성인'이라는 글자가 있으면 '성인(대상 명시)'로 본다(예: 성인문해교실, 국민체육센터의 '성인' 반).
    '실버' 같은 다른 낱말은 대상으로 읽지 않는다. '오전·주간·야간·초급반' 같은 반 이름도 대상이 아니다.
  - 도서관 목록에서 같은 강좌가 '(추가모집)' 같은 꼬리표만 달리해 두 번 올라온 것(기관·강좌명·기간·요일·시간이 같음)은 한 번만 센다.
  - 분기 안에서 기간이 서로 다른 단기 강좌(예: 2주짜리 특강 두 개가 같은 요일·시각에 이어서 열림)도 각각 한 칸으로 센다. 기간(원문)을 표에 남긴다.
"""
import csv
import json
import math
import os
import re
import sys

from pyproj import Transformer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import PROC, RAW, ensure_dirs, sgis  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
TO_UTMK = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True)

# 행정복지센터 17곳과 서구문화회관의 위치: 카카오맵 장소 검색(data/raw/kakao_places.json)
KAKAO_PLACES = ["내당1동", "내당2,3동", "내당4동", "비산1동", "비산2,3동", "비산4동", "비산5동", "비산6동", "비산7동",
                "상중이동", "원대동", "평리1동", "평리2동", "평리3동", "평리4동", "평리5동", "평리6동", "서구문화회관"]
# 주소로 찾는 곳(SGIS 주소 검색). 주소 출처: 각 기관 누리집
ADDR = {
    "서구국민체육센터": "대구광역시 서구 문화로 72",
    "비원뮤직홀": "대구광역시 서구 달서천로 374",
    "New평리도서관": "대구광역시 서구 평리로73길 37",
    "비원도서관": "대구광역시 서구 달서천로61안길 10",
    "서구어린이도서관": "대구광역시 서구 문화로 123",
    "비산도서관": "대구광역시 서구 달서로14길 13",
    "영어도서관": "대구광역시 서구 평리로35길 90-6",
    "원고개도서관": "대구광역시 서구 달서로43길 12",
    "서구어린이영어도서관": "대구광역시 서구 문화로 160",
    "내당도서관": "대구광역시 서구 서대구로7길 36",
}
DAYS = "월화수목금토일"
WALK_M_PER_MIN = 4000 / 60.0        # 걷는 속도: 시속 4km (collect_walk_routes.py 와 같은 값)


def venues():
    c = json.load(open(os.path.join(PROC, "center.json"), encoding="utf-8"))
    cx, cy = c["x"], c["y"]
    out = {}
    kp = json.load(open(os.path.join(RAW, "kakao_places.json"), encoding="utf-8"))["장소"]
    for name in KAKAO_PLACES:
        p = kp[name]
        x, y = TO_UTMK.transform(p["lon"], p["lat"])
        out[name] = {"x": x, "y": y, "위치 출처": "카카오맵 장소 검색(%s, %s)" % (p["장소 이름"], p["도로명 주소"] or p["주소"])}
    for name, addr in ADDR.items():
        r = sgis("addr/geocode.json", {"address": addr, "pagenum": "0", "resultcount": "1"})
        d = (r.get("result") or {}).get("resultdata") or []
        if d:
            out[name] = {"x": float(d[0]["x"]), "y": float(d[0]["y"]), "위치 출처": "SGIS 주소 검색(%s)" % addr}
    # 서구 평생학습센터: 평생학습포털 기관 목록의 '서구평생학습관' 좌표를 쓴다
    for r in csv.DictReader(open(os.path.join(PROC, "organs_geo.csv"), encoding="utf-8-sig")):
        if r["ins_name"] == "서구평생학습관" and r["x"]:
            out["서구평생학습센터"] = {"x": float(r["x"]), "y": float(r["y"]), "위치 출처": "평생학습포털 기관 주소(%s)" % r["organ_addr"]}
    # 걸어서 가는 길의 거리(collect_walk_routes.py 가 만든 venues_walk.csv). 아직 없으면 비워 둔다
    wp, walk = os.path.join(PROC, "venues_walk.csv"), {}
    if os.path.exists(wp):
        walk = {r["기관"]: r for r in csv.DictReader(open(wp, encoding="utf-8-sig"))}
    for name, v in out.items():
        v["기관"] = name
        v["센터까지_m"] = round(math.hypot(v["x"] - cx, v["y"] - cy))
        v["보행거리_m"] = float(walk[name]["보행거리_m"]) if name in walk else ""     # 소수 첫째 자리까지. 범위 판정에 쓴다
        v["걸어서_분"] = round(v["보행거리_m"] / WALK_M_PER_MIN, 1) if name in walk else ""
    return out


def expand_days(text):
    """글에서 요일을 뽑는다. '월~금', '평일', '월,수,금', '매주 목요일' 등을 처리한다."""
    t = text.replace("요일", "").replace("ㆍ", ",").replace("·", ",").replace("∼", "~")
    days = []
    if "평일" in t:
        days += list("월화수목금")
    for a, b in re.findall(r"([월화수목금토일])\s*~\s*([월화수목금토일])", t):
        i, j = DAYS.index(a), DAYS.index(b)
        days += list(DAYS[i:j + 1])
    t2 = re.sub(r"[월화수목금토일]\s*~\s*[월화수목금토일]", " ", t)
    # 요일 글자는 앞뒤가 한글이 아닐 때만 요일로 본다(예: '수강', '금액'의 글자를 요일로 읽지 않게)
    for m in re.finditer(r"(?<![가-힣])([월화수목금토일])(?![가-힣])", t2):
        days.append(m.group(1))
    seen = []
    for d in days:
        if d not in seen:
            seen.append(d)
    return seen


TIME = re.compile(r"(\d{1,2})\s*(?::|시)\s*(\d{2})?\s*분?\s*[~\-]\s*(\d{1,2})\s*(?::|시)\s*(\d{2})?")


def slots(text):
    """글에서 (요일, 시작, 끝) 목록을 만든다.
    시간대마다 요일을 이렇게 짝짓는다: ① 그 시간대 앞에 적힌 요일(앞 시간대가 쓴 글은 빼고), ② 없으면 바로 뒤에 붙은 요일
    (예: '07:00-21:00(평일), 07:00~17:00(토요일)'), ③ 그것도 없으면 글 전체의 요일."""
    ms = list(TIME.finditer(text))
    all_days = expand_days(TIME.sub(" ", text))
    out, cursor = [], 0
    for i, m in enumerate(ms):
        h1, m1, h2, m2 = int(m.group(1)), int(m.group(2) or 0), int(m.group(3)), int(m.group(4) or 0)
        nxt = ms[i + 1].start() if i + 1 < len(ms) else len(text)
        days = expand_days(text[cursor:m.start()])
        cursor = m.end()
        if not days:
            days = expand_days(text[m.end():nxt])
            if days:
                cursor = nxt                 # 뒤에 붙은 요일은 이 시간대가 썼으므로 다음 시간대의 '앞'에서 뺀다
            else:
                days = all_days
        for d in days:
            out.append((d, h1 * 60 + m1, h2 * 60 + m2))
    return out


def band(day, start):
    if day == "토":
        return "토요일"
    if day == "일":
        return "일요일"
    if start < 12 * 60:
        return "평일 오전(12시 전)"
    if start < 15 * 60:
        return "평일 이른 오후(12~15시)"
    if start < 18 * 60:
        return "평일 늦은 오후(15~18시)"
    return "평일 저녁(18시 이후)"


TODDLER_ONLY, MIXED, ELEM, ADULT, UNSPEC = "유아만(7세 이하)", "유아·초등 함께", "초등학생", "성인(대상 명시)", "대상 미기재(성인으로 가정)"


def target_group(t, title=""):
    """대상 글을 다섯 가지 중 하나로 나눈다. 나이는 'N세'와 'N~M세'에서만 읽는다(출생연도 숫자는 읽지 않는다).
    7세 이하가 들어 있고 8세 이상이나 초등·중학생도 들어 있으면 '유아·초등 함께'다(예: 7~9세, 7세~중학생).
    유아·초등 표시가 없을 때, 대상 글이나 강좌 이름에 '성인'이 있으면 '성인(대상 명시)', 없으면 '대상 미기재'다."""
    t = (t or "").strip()
    ages = []
    for a, b in re.findall(r"(\d{1,2})\s*~\s*(\d{1,2})\s*세", t):
        ages += [int(a), int(b)]
    ages += [int(a) for a in re.findall(r"(\d{1,2})\s*세", t)]
    toddler = bool(ages) and min(ages) <= 7
    elem = ("초등" in t) or ("중학생" in t) or (bool(ages) and max(ages) >= 8)
    if toddler and elem:
        return MIXED
    if toddler:
        return TODDLER_ONLY
    if elem:
        return ELEM
    if "성인" in t or "성인" in (title or ""):
        return ADULT
    assert not t or t in CLASS_NAMES, "대상 글을 분류하지 못했다: %r" % t
    return UNSPEC


# 국민체육센터 목록의 '반/대상' 칸에 적힌 반 이름. 수강 대상이 아니라 반을 가리킨다.
CLASS_NAMES = {"오전", "주간", "야간", "초·중급반", "기초반", "초급반", "중급반", "고급반"}
# 대상란이 빈 강좌의 이름에 어린이를 가리키는 낱말이 있으면 '성인으로 가정'이 틀릴 수 있으므로 멈춘다(지금은 한 건도 없다).
CHILD_WORDS = re.compile("어린이|아동|유아|초등|청소년|키즈|주니어")


FACILITY = re.compile(r"문고|체력단련|헬스센터|헬스클럽|헬스장|탁구장|어린이도서관")


def lines(name, section=None):
    cur = None
    for ln in open(os.path.join(RAW, name), encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("## ["):
            cur = ln[4:ln.index("]")]
            continue
        if not ln.strip() or ln.startswith("#") or ln.startswith("("):
            continue
        if section is None or cur == section:
            yield cur, [p.strip() for p in ln.split("|")]


def main():
    ensure_dirs()
    V = venues()
    with open(os.path.join(PROC, "venues.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["기관", "센터까지_m", "보행거리_m", "걸어서_분", "x", "y", "위치 출처"])
        w.writeheader()
        for v in sorted(V.values(), key=lambda v: v["센터까지_m"]):
            w.writerow({k: (round(v[k], 1) if k in ("x", "y") else v[k]) for k in w.fieldnames})
    P = []

    def add(src, venue, title, target_text, sched, cap="", period="", period_days=""):
        s = slots(sched)
        if not s and period_days:            # 시간란에 요일이 없으면 운영기간란에서 요일만 가져온다(운영기간란의 시간은 다시 읽지 않는다)
            dd = expand_days(TIME.sub(" ", period_days))
            s = [(d, int(m.group(1)) * 60 + int(m.group(2) or 0), int(m.group(3)) * 60 + int(m.group(4) or 0)) for m in TIME.finditer(sched) for d in dd]
        dur = max([b - a for _, a, b in s], default=0)
        # 이름으로 시설 이용임을 알 수 있는 것(문고·체력단련·헬스센터·헬스클럽·탁구장·어린이도서관)과,
        # 이름으로는 알 수 없지만 하루 6시간 이상 여는 것(강습인지 자유 이용인지 목록만으로는 알 수 없음)을 가른다.
        if FACILITY.search(title):
            kind = "시설 이용"
        elif dur >= 360:
            kind = "장시간 운영(강습 여부 미확인)"
        else:
            kind = "강좌"
        grp = target_group(target_text, title)
        assert not (kind == "강좌" and grp == UNSPEC and CHILD_WORDS.search(title)), "대상란이 빈 강좌인데 이름에 어린이 낱말이 있다: %s" % title
        P.append({"출처": src, "기관": venue, "강좌명": title, "대상(원문)": target_text, "대상군": grp,
                  "기간(원문)": period, "일정(원문)": sched, "정원(원문)": cap, "종류": kind, "칸 수": len(s), "_slots": s})

    # 주민자치센터: '동 강좌명' 형태. 운영기간에 요일이 적힌 경우가 있어 운영기간과 시간을 이어 붙여 읽는다.
    for _, p in lines("seogu_jumin_programs.txt"):
        dong, title = p[1].split(" ", 1)
        add("주민자치센터", dong, title, "", p[3] if TIME.search(p[3]) else (p[2] + " " + p[3]).strip(), p[4], period=p[2],
            period_days=p[2])
    for sec, p in lines("seogu_gu_programs.txt"):
        if sec == "평생학습센터":
            if "[4분기]" not in p[1]:
                continue                     # 4분기 정기 강좌만. 하루짜리 특강과 3분기 강좌는 뺀다
            add("평생학습센터", "서구평생학습센터", p[1].replace("[4분기]", "").strip(), "", p[3], p[4].split("/")[-1].strip(), period=p[2])
        elif sec == "서구문화회관 문화강좌":
            add("문화회관", "서구문화회관", p[2], "", p[3].split("/")[1] + " " + p[3].split("/")[0], period=p[4])
        elif sec == "서구국민체육센터 강습":
            add("국민체육센터", "서구국민체육센터", p[0] + ("(" + p[3] + ")" if len(p) > 3 and p[3] else ""), p[3] if len(p) > 3 else "", p[2] + " " + p[1])
        # 비원뮤직아카데미는 목록에 강습 시각이 없어 시간대 분석에 넣지 못한다(강좌 수만 따로 센다)
    seen = set()
    for sec, p in lines("seogu_library_programs.txt"):
        d1, d2 = p[2].split(" ", 1)[0].split("~")
        if d1 == d2:
            continue                         # 하루만 열리는 강좌는 뺀다(다른 출처와 같은 기준)
        # 같은 강좌가 '(추가모집)'이나 '★(서구 및 타구)신청★' 같은 꼬리표만 달리해 두 번 올라온 것은 한 번만 센다
        base = re.sub(r"\(추가모집\)|★[^★]*★", "", p[0]).strip()
        if (sec, base, p[2]) in seen:
            continue
        seen.add((sec, base, p[2]))
        add("도서관", sec, p[0], p[1], p[2].split(" ", 1)[1] if " " in p[2] else p[2], period="2026-" + p[2].split(" ", 1)[0].replace("~", "~2026-"))

    cols = ["출처", "기관", "센터까지_m", "보행거리_m", "걸어서_분", "강좌명", "대상(원문)", "대상군", "기간(원문)", "일정(원문)", "정원(원문)", "종류", "칸 수"]
    slot_rows = []
    for r in P:
        r["센터까지_m"] = V[r["기관"]]["센터까지_m"] if r["기관"] in V else ""
        r["보행거리_m"] = V[r["기관"]]["보행거리_m"] if r["기관"] in V else ""
        r["걸어서_분"] = V[r["기관"]]["걸어서_분"] if r["기관"] in V else ""
        for d, a, b in r["_slots"]:
            slot_rows.append({"출처": r["출처"], "기관": r["기관"], "센터까지_m": r["센터까지_m"], "보행거리_m": r["보행거리_m"], "걸어서_분": r["걸어서_분"], "강좌명": r["강좌명"], "대상군": r["대상군"],
                              "종류": r["종류"], "요일": d, "시작": "%02d:%02d" % divmod(a, 60), "끝": "%02d:%02d" % divmod(b, 60), "시간대": band(d, a)})
    with open(os.path.join(PROC, "programs.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(P)
    with open(os.path.join(PROC, "program_slots.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(slot_rows[0].keys()))
        w.writeheader()
        w.writerows(slot_rows)
    miss = [r for r in P if r["칸 수"] == 0]
    nov = [r["기관"] for r in P if r["센터까지_m"] == ""]
    print("강좌·시설 %d건, 칸 %d개, 일정을 읽지 못한 것 %d건, 위치 없는 기관 %s" % (len(P), len(slot_rows), len(miss), sorted(set(nov))))
    for r in miss:
        print("  읽지 못함:", r["출처"], r["기관"], r["강좌명"], "|", r["일정(원문)"])
    for v in sorted(V.values(), key=lambda v: v["센터까지_m"]):
        print("  %-12s %5dm  %s" % (v["기관"], v["센터까지_m"], v["위치 출처"][:40]))


if __name__ == "__main__":
    main()
