# -*- coding: utf-8 -*-
"""월간 운영 보고서 초안 예시: '기록 → 코드 집계 → 언어모델이 글로 씀 → 코드가 숫자를 대조'가 이어지는지 보는 시연 1건.

이것은 성능 시험이 아니라 예시다. 입력은 팀이 만든 가짜 한 달 기록이고, 보고서 틀도 실제 구청 서식이 아니라 팀이 만든 틀이다.
예시 프로그램은 2026년 11월 20일 대구창의도시재생위크에서 팀원이 해 본 체험(모나카, 찹쌀떡, 젓가락 받침, 어르신 제과)을 본떠 정했다.

사용
  python 시제품/월간보고/월간보고_예시.py make    # 예시 기록(월간보고_예시_기록.csv)과 집계(월간보고_예시_집계.json)를 만든다
  python 시제품/월간보고/월간보고_예시.py check   # 언어모델이 쓴 초안(월간보고_초안_예시.md)의 숫자와 날짜를 집계와 대조한다
규칙
  - 합계·평균·누계는 이 스크립트(코드)가 계산한다. 언어모델은 집계 파일의 숫자를 옮겨 적고 문장만 쓴다.
  - 확인이 필요하다고 표시된 기록은 운영자가 확인하기 전이므로 집계에 넣지 않고 '확인 대기'로 따로 센다.
"""
import csv
import datetime as dt
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.stdout.reconfigure(encoding="utf-8")
MONTH = (2026, 10)
FACILITY = "평리들마을 커뮤니티센터(시연용 예시)"
PROGRAMS = [  # (이름, 구분, 시간). 화면 시제품(app/src/model.ts)의 PROGRAMS와 같다
    ("모나카 만들기 체험", "단체 체험", "10:00–11:00"), ("찹쌀떡 만들기 체험", "단체 체험", "14:00–15:30"),
    ("젓가락 받침 만들기", "단체 체험", "10:00–11:30"), ("어르신 제과 모임", "주민 정기", "16:00–17:00")]
# 프로그램이 어느 사업으로 열리는가(사업 구분). 보고서는 사업마다 따로 내므로 일정에 미리 붙여 둔다. 화면 시제품(app/src/model.ts)의 PROGRAMS와 같다
PROJECT = {"모나카 만들기 체험": "자체사업", "찹쌀떡 만들기 체험": "자체사업",
           "젓가락 받침 만들기": "문화재단 생활문화 지원사업", "어르신 제과 모임": "구청 마을공동체 지원사업"}
# 팀이 정한 한 달 기록. (날짜, 프로그램, 단체, 예약 인원, 참석 인원, 메모). 참석이 None이면 인원을 적지 않은 기록(확인 대기)이다.
# 단체 체험은 센터가 연결한 단체가 예약하고 온다. 주민 정기 모임은 예약 없이 매주 목요일에 모인다.
ROWS = [
    ("2026-10-01", "찹쌀떡 만들기 체험", "○○경로당", 16, 15, ""),
    ("2026-10-01", "어르신 제과 모임", "", None, 9, ""),
    ("2026-10-06", "모나카 만들기 체험", "○○지역아동센터", 20, 19, ""),
    ("2026-10-07", "젓가락 받침 만들기", "○○중학교 동아리", 15, 15, ""),
    ("2026-10-08", "어르신 제과 모임", "", None, "휴강", "오븐 고장"),
    ("2026-10-10", "모나카 만들기 체험", "○○가족센터", 18, 18, ""),
    ("2026-10-13", "찹쌀떡 만들기 체험", "○○초등학교 돌봄교실", 18, 18, ""),
    ("2026-10-14", "모나카 만들기 체험", "○○유치원", 20, 20, ""),
    ("2026-10-15", "어르신 제과 모임", "", None, 10, ""),
    ("2026-10-16", "젓가락 받침 만들기", "○○대학교 봉사동아리", 15, 14, ""),
    ("2026-10-17", "모나카 만들기 체험", "○○청소년문화의집", 18, 17, ""),
    ("2026-10-20", "젓가락 받침 만들기", "○○초등학교 돌봄교실", 15, 15, ""),
    ("2026-10-22", "찹쌀떡 만들기 체험", "○○복지관", 18, 17, "재료(팥앙금)가 모자람"),
    ("2026-10-22", "어르신 제과 모임", "", None, 8, ""),
    ("2026-10-23", "모나카 만들기 체험", "○○어린이집", 20, 20, ""),
    ("2026-10-24", "젓가락 받침 만들기", "○○가족센터", 15, 14, ""),
    ("2026-10-27", "젓가락 받침 만들기", "○○복지관", 15, None, ""),
    ("2026-10-28", "찹쌀떡 만들기 체험", "○○노인대학", 18, 18, ""),
    ("2026-10-29", "어르신 제과 모임", "", None, 9, ""),
    ("2026-10-31", "모나카 만들기 체험", "○○지역아동센터", 18, 18, ""),
]
F_REC, F_AGG, F_DRAFT = "월간보고_예시_기록.csv", "월간보고_예시_집계.json", "월간보고_초안_예시.md"
WEEKDAY = "월화수목금토일"
# 초안을 쓴 작업자(별도 작업 창의 Claude)가 판단하기 어려웠다고 보고한 것. 초안을 새로 쓰면 그 보고에 맞춰 고친다.
WORKER_NOTES = [
    "방문 단체 수는 지침의 '한 달 요약' 항목에 없지만 집계에 있어 1절에 한 문장으로 넣었다고 했다.",
    "오븐 고장은 '메모'가 아니라 '휴강 사유'에만 있어, 지침이 '조치 필요'를 붙이라고 한 대상(특이사항의 메모)에 들지 않았다고 했다. 그래서 3절에 '오븐을 고쳤는지는 운영자 확인 필요'라고 적었다. 지침의 빈틈이다.",
    "팥앙금 부족은 시설 고장은 아니지만 재료를 채워야 하는 일로 보고 '조치 필요'를 붙였다고 했다.",
    "확인 대기 1건이 젓가락 받침 만들기의 진행 횟수에 든 것처럼 읽힐까 봐, 집계 기준 문장을 표 아래에 한 줄 옮겼다고 했다(틀에 없는 줄이다).",
]


def make():
    kind = {n: k for n, k, _ in PROGRAMS}
    time = {n: t for n, _, t in PROGRAMS}
    rows = []
    for date, name, group, booked, came, memo in ROWS:
        assert dt.date.fromisoformat(date).month == MONTH[1] and name in kind and (group != "") == (kind[name] == "단체 체험")
        rows.append({"날짜": date, "시간": time[name], "프로그램": name, "구분": kind[name], "단체": group, "예약": "" if booked is None else booked,
                     "상태": "휴강" if came == "휴강" else "진행", "참석": came if isinstance(came, int) else "",
                     "확인 필요": "예" if came is None else "", "메모": "참석 인원을 적지 않음" if came is None else memo, "사업": PROJECT[name]})
    with open(os.path.join(HERE, F_REC), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    done = lambda rs: [r for r in rs if r["상태"] == "진행" and not r["확인 필요"]]
    agg = []
    for name, k, _ in PROGRAMS:
        mine = [r for r in rows if r["프로그램"] == name]
        d = done(mine)
        tot = sum(int(r["참석"]) for r in d)
        agg.append({"프로그램": name, "구분": k, "진행 횟수": len(d), "참석 연인원": tot, "회당 평균": round(tot / len(d), 1) if d else 0,
                    "휴강": sum(1 for r in mine if r["상태"] == "휴강" and not r["확인 필요"]), "확인 대기": sum(1 for r in mine if r["확인 필요"])})
    groups = {r["단체"] for r in done(rows) if r["단체"]}
    out = {"시설": FACILITY, "대상 월": "%d년 %d월" % MONTH, "주의": "팀이 만든 가짜 기록이다. 실제 시설의 실적이 아니다.",
           "집계 기준": ["확인 대기 기록은 진행 횟수, 참석 연인원, 휴강 어디에도 넣지 않았다.",
                      "방문 단체 수는 진행한 단체 체험에 온 단체를 중복 없이 센 값이다. 주민 정기 모임은 단체 예약 없이 운영한다."],
           "프로그램별": agg,
           "전체": {"프로그램 수": len(agg), "진행 횟수": sum(a["진행 횟수"] for a in agg), "참석 연인원": sum(a["참석 연인원"] for a in agg),
                    "휴강": sum(a["휴강"] for a in agg), "확인 대기": sum(a["확인 대기"] for a in agg), "방문 단체 수": len(groups)},
           "휴강 사유": [{"날짜": r["날짜"], "프로그램": r["프로그램"], "사유": r["메모"]} for r in rows if r["상태"] == "휴강" and not r["확인 필요"]],
           "확인 대기 기록": [{"날짜": r["날짜"], "프로그램": r["프로그램"], "단체": r["단체"], "예약 인원": r["예약"], "내용": r["메모"]} for r in rows if r["확인 필요"]],
           "메모": [{"날짜": r["날짜"], "프로그램": r["프로그램"], "내용": r["메모"]} for r in done(rows) if r["메모"]]}
    json.dump(out, open(os.path.join(HERE, F_AGG), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("기록 %d줄, 프로그램 %d개, 전체 %s" % (len(rows), len(agg), out["전체"]))


def check():
    agg = json.load(open(os.path.join(HERE, F_AGG), encoding="utf-8"))
    text = open(os.path.join(HERE, F_DRAFT), encoding="utf-8").read()
    cols = ["진행 횟수", "참석 연인원", "회당 평균", "휴강", "확인 대기"]
    header = ["프로그램"] + cols
    m2 = re.search(r"## 2\.[^\n]*\n(.*?)(?=\n## 3\.)", text, re.S)
    rows = [[c.strip().replace("**", "") for c in ln.strip().strip("|").split("|")] for ln in (m2.group(1) if m2 else "").splitlines() if ln.strip().startswith("|")]
    rows = [r for r in rows if not all(set(c) <= set("-: ") and c for c in r)]   # 구분행(|---|) 빼기
    want = {a["프로그램"]: [a[c] for c in cols] for a in agg["프로그램별"]}
    want["합계"] = [agg["전체"]["진행 횟수"], agg["전체"]["참석 연인원"], None, agg["전체"]["휴강"], agg["전체"]["확인 대기"]]
    # 표의 모양: 머리행, 칸 수, 집계에 없는 행, 같은 행 두 번(이런 표는 숫자가 맞아도 틀린 것으로 본다)
    shape = []
    if not rows or rows[0] != header:
        shape.append("머리행이 다름: %s" % (" | ".join(rows[0]) if rows else "(표 없음)"))
    table = {}
    for r in rows[1:]:
        if len(r) != len(header):
            shape.append("%s: 칸 수가 %d개" % (r[0], len(r)))
        if r[0] in table:
            shape.append("%s: 같은 행이 두 번 있음" % r[0])
        elif r[0] not in want:
            shape.append("%s: 집계에 없는 행" % r[0])
        table[r[0]] = r[1:6]
    n_ok, n_all, bad = 0, 0, []
    for name, vals in want.items():
        got = table.get(name)
        for i, v in enumerate(vals):
            if v is None:
                continue
            n_all += 1
            g = got[i].strip() if got and i < len(got) else ""
            # 칸 전체가 0 이상의 수여야 한다('-6'이나 '6회'를 6으로 읽지 않는다)
            if re.fullmatch(r"\d+(\.\d+)?", g) and float(g) == float(v):
                n_ok += 1
            else:
                bad.append("%s의 %s: 집계 %s, 초안 %s" % (name, cols[i], v, g if got else "(행 없음)"))
    # 초안의 1절 글에 나온 전체 값이 맞는지 본다. 같은 말에 붙은 숫자를 모두 읽어 하나라도 다르면 틀린 것으로 본다
    m1 = re.search(r"## 1\.[^\n]*\n(.*?)\n## 2\.", text, re.S)
    sec1 = m1.group(1) if m1 else ""

    def pick(*pats):
        # 부호까지 함께 읽는다('-274명'을 274명으로 읽지 않는다). 음수는 아래에서 틀린 것으로 본다
        vals = [int(m.group(1).replace(",", "")) for p in pats for m in re.finditer(p, sec1)]
        return sorted(set(vals)) if vals else None
    got1 = {"진행 횟수": pick(r"(-?\d+)\s*회\s*(?:를\s*)?진행", r"진행[^\d\n-]{0,12}?(-?\d+)\s*회"),
            "참석 연인원": pick(r"참석\s*연인원[^\d\n-]{0,8}?(-?[\d,]+)\s*명"),
            "휴강": pick(r"휴강[^\d\n-]{0,8}?(-?\d+)\s*회", r"(-?\d+)\s*회\s*휴강")}
    tot_ok = bool(sec1) and all(got1[k] == [agg["전체"][k]] for k in got1)
    # 합계 줄의 회당 평균 칸은 지침대로 '-'여야 한다
    if "합계" in table and (len(table["합계"]) < 3 or table["합계"][2].strip() != "-"):
        shape.append("합계: 회당 평균 칸이 '-'가 아님")
    # '10월 22일(목)'처럼 적은 날짜의 요일이 달력과 맞는지 본다
    days = [(int(m.group(1)), int(m.group(2)), m.group(3)) for m in re.finditer(r"(\d{1,2})월\s*(\d{1,2})일\s*\(([월화수목금토일])\)", text)]
    wrong_days = ["%d월 %d일(%s)" % d for d in days if WEEKDAY[dt.date(MONTH[0], d[0], d[1]).weekday()] != d[2]]
    # 휴강 사유·확인 대기·메모는 그 날짜(요일까지)와 그 프로그램이 한 줄에 함께 적혀야 한다(날짜가 다른 사건에 붙지 않았는지 본다)
    lines = text.splitlines()
    missing_days = ["%s %s" % (r["날짜"], r["프로그램"]) for k in ("휴강 사유", "확인 대기 기록", "메모") for r in agg[k]
                    if not any(re.search(r"%d월\s*%d일\s*\([월화수목금토일]\)" % (int(r["날짜"][5:7]), int(r["날짜"][8:])), ln) and r["프로그램"] in ln for ln in lines)]
    # 확인 대기 기록은 표의 실적이 아니라 4절(운영자가 확인할 것)에 날짜와 프로그램이 함께 적혀야 한다
    m4 = re.search(r"## 4\.[^\n]*\n(.*?)\n## 5\.", text, re.S)
    sec4 = m4.group(1) if m4 else ""
    pend_ok = bool(sec4) and all(any(re.search(r"%d월\s*%d일" % (int(r["날짜"][5:7]), int(r["날짜"][8:])), ln) and r["프로그램"] in ln for ln in sec4.splitlines())
                                 for r in agg["확인 대기 기록"])
    sha = lambda name: hashlib.sha256(open(os.path.join(HERE, name), "rb").read()).hexdigest()
    all_ok = not bad and not shape and tot_ok and not wrong_days and not missing_days and pend_ok
    res = {"대조한 표 숫자": n_all, "집계와 같은 숫자": n_ok, "다른 숫자": bad, "표 모양 문제": shape,
           "글에 전체 참석 연인원이 맞게 들어 있는가": tot_ok, "1절 글에서 읽은 숫자": got1,
           "요일을 대조한 날짜 표기": len(days), "요일이 틀린 날짜": wrong_days, "날짜(요일)와 프로그램이 한 줄에 함께 적히지 않은 기록": missing_days,
           "확인 대기 기록이 4절에 따로 적혔는가": pend_ok, "모두 맞음": all_ok,
           "대조한 파일": {F_DRAFT: sha(F_DRAFT), F_AGG: sha(F_AGG)},
           "주의": "예시 1건의 대조다. 2절 표의 숫자와 모양, 1절 글의 세 값(진행 횟수, 참석 연인원, 휴강), 날짜의 요일, 4절의 확인 대기 기록을 대조했고, 그 밖의 문장이 적절한지는 사람이 읽어야 한다."}
    json.dump(res, open(os.path.join(HERE, "월간보고_예시_대조.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))
    E = agg["전체"]
    L = ["# 월간 보고서 시연 결과 (예시 1건)\n",
         "시연일 2026-11-23. 성능 시험이 아니라 '기록 → 코드 집계 → 언어모델이 글로 씀 → 코드가 숫자를 대조'가 이어지는지 본 예시 한 건이다. "
         "11월 19일에 한 같은 시연을, 화면 시제품의 새 시나리오(단체 체험)에 맞춘 기록으로 다시 했다.\n",
         "## 한 일\n",
         "1. `월간보고_예시.py make`가 팀이 정한 한 달 기록(`월간보고_예시_기록.csv`, %s, 프로그램 %d개, 기록 %d줄)으로 집계(`월간보고_예시_집계.json`)를 냈다. 합계와 평균은 코드가 계산했다." % (
             agg["대상 월"], E["프로그램 수"], E["진행 횟수"] + E["휴강"] + E["확인 대기"]),
         "2. Claude 모델(별도 작업 창)이 집계 파일과 지침(`지침_월간보고.md`) 두 개만 읽고 초안(`월간보고_초안_예시.md`)을 썼다. 기록 파일과 이 스크립트는 보지 않았다. 지침은 11월 19일 시연 때와 같다.",
         "3. `월간보고_예시.py check`가 초안의 숫자와 날짜를 집계와 대조했다.\n",
         "## 결과\n",
         "- 2절 표의 숫자 %d개 가운데 집계와 같은 숫자: **%d개**. 다른 숫자: %s" % (n_all, n_ok, "없음" if not bad else "; ".join(bad)),
         "- 1절의 글에서 숫자를 뽑아 집계와 대조: 진행 %d회, 참석 연인원 %d명, 휴강 %d회가 모두 맞게 들어 있는가: %s" % (
             E["진행 횟수"], E["참석 연인원"], E["휴강"], "예" if tot_ok else "아니오"),
         "- 표의 모양(머리행, 칸 수, 집계에 없는 행, 같은 행): %s" % ("문제 없음" if not shape else "; ".join(shape)),
         "- 날짜 표기 %d곳의 요일을 달력과 대조: %s. 휴강 사유·확인 대기·메모가 저마다 그 날짜(요일)와 프로그램을 한 줄에 함께 적었는가: %s" % (
             len(days), "모두 맞음" if not wrong_days else "틀림 " + ", ".join(wrong_days), "예" if not missing_days else "아니오(" + ", ".join(missing_days) + ")"),
         "- 확인 대기 기록 %d건이 4절 '운영자가 확인할 것'에 따로 적혔는가: %s (실적에 넣지 않았는지는 위의 표 대조로 본다)\n" % (E["확인 대기"], "예" if pend_ok else "아니오"),
         "## 작업자가 판단하기 어려웠다고 보고한 것\n"]
    L += ["- " + n for n in WORKER_NOTES] or ["- 없음"]
    L += ["",
          "## 지난 시연(11월 19일)에서 고친 것\n",
          "- 지난 작업자가 '확인 대기 기록이 진행 횟수에 들어 있는지 집계만으로는 알 수 없다'고 보고해, 집계 파일에 '집계 기준'을 적어 두었다.",
          "- 보고서 틀에 자리가 없어 쓰이지 않던 '가장 많이 온 날 / 가장 적게 온 날'은 집계에서 뺐다.",
          "- 날짜의 요일은 사람이 달력과 대조하던 것을 코드가 대조하게 했다.",
          "- 11월 23일 codex 10회차 검토 뒤: 표 칸은 0 이상의 수만 읽고(전에는 '-6'을 6으로 읽을 수 있었다), 표의 모양, 1절의 모순된 숫자, 빠진 날짜 표기, 4절의 프로그램 이름까지 대조하게 했다. 대조한 초안과 집계의 지문(SHA-256)을 남겨, 대조 뒤에 파일이 바뀌면 화면 시제품 빌드가 멈춘다.\n",
          "## 한계\n",
          "- 예시 한 건이다. 정확도를 잰 것이 아니다.",
          "- 기록은 팀이 만든 가짜다. 보고서 틀도 실제 구청 서식이 아니라 팀이 만든 것이다.",
          "- 코드는 2절 표의 숫자와 모양, 1절 글의 세 값, 날짜의 요일, 4절의 확인 대기 기록만 대조했다. 그 밖의 문장이 적절한지는 사람이 읽어야 한다.",
          "- 기록을 정한 쪽과 초안을 쓴 쪽이 같은 계열의 언어모델(Claude)이다.\n"]
    open(os.path.join(HERE, "월간보고_시연_결과.md"), "w", encoding="utf-8").write("\n".join(L))


if __name__ == "__main__":
    {"make": make, "check": check}[sys.argv[1]]()
