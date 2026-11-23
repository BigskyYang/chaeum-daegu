# -*- coding: utf-8 -*-
"""AI 마을사무장 일지 기록 시험을 채점하고, 뽑힌 기록으로 활동일지와 프로그램별 누계를 만든다.

시험은 두 종류다.
  (가) 개발용 30줄: 시험_입력_30건.jsonl, 정답_30건.jsonl. 지침을 고치는 데 쓴 문항이다. 지침 2판의 예시 표현이 문항과 겹쳤고,
       틀린 문항을 보고 규칙을 고친 뒤 같은 문항으로 다시 풀었다. 그래서 이 점수는 '개발하면서 한 점검'이지 성능의 근거가 아니다.
       출력: 시험_출력_30건_2판.jsonl(지침 2판), 시험_출력_30건_1판.jsonl(지침 1판), 시험_출력_30건_3판.jsonl(지침 3판으로 다시 처리)
  (나) 새 문항 40줄: 새시험_입력.jsonl. 지침을 보지 않은 작업자가 새로 썼고, 지침 3판을 고정한 뒤 한 번만 풀었다.
       정답은 두 작업자가 따로 썼다(새시험_정답_1차안.jsonl, _2차안.jsonl). 둘 다 '지침이 답을 정한다'고 보고 기록이 같은 줄만 채점한다(새시험_정답.jsonl).
       지침이 답을 정하지 않는 줄은 채점하지 않고 출력을 읽어 판단한다(새시험_규칙밖_검토.json).
출력: 시제품/일지기록_시험/시험_결과.md(개발용), 시제품/일지기록_시험/새시험_결과.md(새 문항), 시제품/일지기록_시험/활동일지_예시.csv, 분석/stats_prototype.json
채점 기준: 기록의 program_id, date, attendees, status, needs_check 다섯 항목이 정답과 모두 같아야 그 기록을 맞힌 것으로 본다.
           한 줄의 기록 목록이 정답과 완전히 같아야 그 줄을 맞힌 것으로 본다. note(자유 글)는 채점하지 않는다.
누계와 합계는 이 스크립트(코드)가 계산한다. 언어모델에게 계산을 맡기지 않는다.
"""
import csv
import json
from collections import Counter
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))  # 시제품/일지기록_시험 의 두 단계 위
sys.stdout.reconfigure(encoding="utf-8")
FIELDS = ["program_id", "date", "attendees", "status", "needs_check"]
NAMES = {"P1": "어르신 체조교실", "P2": "요가교실", "P3": "노래교실", "P4": "공유부엌 반찬 나눔", "P5": "스마트폰 교실",
         "P6": "어린이 그림책 놀이", "P7": "저녁 통기타"}


def load(name):
    out = {}
    for ln in open(os.path.join(HERE, name), encoding="utf-8"):
        ln = ln.strip()
        if ln:
            d = json.loads(ln)
            assert d["id"] not in out, "%s: 줄 번호 %s 이(가) 두 번 나온다" % (name, d["id"])
            out[d["id"]] = d
    return out


def matched(gk, ok):
    """정답 기록과 출력 기록을 일대일로 짝지어 맞힌 수를 센다(같은 출력을 두 번 쓰지 않는다)."""
    c = Counter(ok)
    hits = 0
    for k in gk:
        if c[k] > 0:
            c[k] -= 1
            hits += 1
    return hits


def key(r):
    return tuple(r.get(f) for f in FIELDS)


def score_set(inp, out, gold):
    """gold: {줄 번호: 정답 기록 목록}. 줄 단위와 기록 단위의 일치를 센다."""
    line_ok, rec_total, rec_hit, wrong = 0, 0, 0, []
    for i in sorted(gold):
        g, o = gold[i], out.get(i, {}).get("records", [])
        gk, ok = sorted(map(key, g), key=str), sorted(map(key, o), key=str)
        rec_total += len(g)
        rec_hit += matched(gk, ok)
        if gk == ok and i in out:
            line_ok += 1
        else:
            wrong.append({"id": i, "말": inp[i]["text"], "정답": g, "출력": [{k: r.get(k) for k in FIELDS} for r in o]})
    return {"채점한 줄": len(gold), "정답과 완전히 같은 줄": line_ok, "정답 기록 수": rec_total, "맞힌 기록 수": rec_hit, "틀린 줄": wrong}


def brief(recs):
    """기록 목록을 표에 넣을 짧은 글로"""
    if not recs:
        return "기록 없음"
    return "; ".join("%s %s %s%s%s" % (NAMES.get(r.get("program_id"), r.get("program_id")), (r.get("date") or "")[5:], r.get("status"),
                                       "" if r.get("attendees") is None else " %s명" % r.get("attendees"), " (확인 필요)" if r.get("needs_check") else "") for r in recs)


def new_test(dev_inp, dev_gold):
    """지침 3판으로 한 두 가지: 개발용 30줄 다시 처리, 새 문항 40줄. 통계에 더할 내용을 돌려주고 새시험_결과.md 를 쓴다."""
    add = {}
    if os.path.exists(os.path.join(HERE, "시험_출력_30건_3판.jsonl")):
        add["개발용 30줄을 지침 3판으로 다시 처리"] = score_set(dev_inp, load("시험_출력_30건_3판.jsonl"), {i: g["records"] for i, g in dev_gold.items()})
    if not os.path.exists(os.path.join(HERE, "새시험_출력.jsonl")):
        return add
    inp, out, gold = load("새시험_입력.jsonl"), load("새시험_출력.jsonl"), load("새시험_정답.jsonl")
    a1, a2 = load("새시험_정답_1차안.jsonl"), load("새시험_정답_2차안.jsonl")
    review = json.load(open(os.path.join(HERE, "새시험_규칙밖_검토.json"), encoding="utf-8"))
    assert set(inp) == set(gold) == set(a1) == set(a2) and set(out) <= set(inp)
    inside = {i: g["records"] for i, g in gold.items() if g["scope"] == "안"}
    outside = [i for i in sorted(gold) if gold[i]["scope"] == "밖"]
    same = lambda x, y: sorted(map(key, x or []), key=str) == sorted(map(key, y or []), key=str)
    for i in inside:      # 채점용 정답은 두 정답안의 기록과 같아야 한다. 두 작성자가 범위를 다르게 본 줄은 검토로 조정한 기록('조정')이 있어야 한다
        assert same(a1[i]["records"], a2[i]["records"]) and same(inside[i], a1[i]["records"]), i
        assert (a1[i]["scope"] == a2[i]["scope"] == "안") or gold[i].get("조정"), i
    for i in outside:     # 두 작성자가 모두 범위 안으로 본 줄을 밖으로 뺐다면 조정 기록이 있어야 한다
        assert not (a1[i]["scope"] == a2[i]["scope"] == "안") or gold[i].get("조정"), i
    adjusted = [i for i in sorted(gold) if gold[i].get("조정")]
    assert set(map(int, review["판단"])) == set(outside), "규칙 밖 줄과 검토한 줄이 다르다"
    sc = score_set(inp, out, inside)
    verdict = Counter(v["결과"] for v in review["판단"].values())
    same2 = sum(1 for i in outside if sorted(map(key, gold[i]["참고 답(작성자 2)"]), key=str) == sorted(map(key, out.get(i, {}).get("records", [])), key=str))
    new = {"시험일": "2026-11-19", "문항 수": len(inp), "지침": "3판(규칙은 2판과 같고 시험 문항과 겹치던 예시 표현을 뺐다)",
           "규칙이 답을 정한다고 본 줄(두 작성자의 기록이 같고, 검토 조정 포함)": len(inside), "규칙이 답을 정하지 않아 채점하지 않은 줄": len(outside),
           "검토로 범위를 고친 줄": {str(i): gold[i]["조정"] for i in adjusted},
           "채점한 줄": sc["채점한 줄"], "정답과 완전히 같은 줄": sc["정답과 완전히 같은 줄"], "정답 기록 수": sc["정답 기록 수"], "맞힌 기록 수": sc["맞힌 기록 수"], "틀린 줄": sc["틀린 줄"],
           "규칙 밖 줄의 판단": dict(verdict), "규칙 밖 줄에서 풀이가 두 번째 정답 작성자의 답과 같았던 줄": same2,
           "방법": "문항은 지침을 보지 않은 작업자(Claude)가 썼다. 정답은 작업자 둘(Claude)이 따로 썼다. 풀이는 정답을 보지 않은 새 작업자(Claude)가 지침 3판만 읽고 한 번 했다. 사람이 쓰거나 확인한 것은 없다."}
    add["새 문항 시험"] = new
    L = ["# 새 문항 시험 결과: 말 한 줄 → 활동일지 기록\n",
         "시험일 2026-11-19. `채점.py`가 만든다. 개발용 30줄의 결과는 `시험_결과.md`에 있다.\n",
         "## 왜 다시 했나\n",
         "- 처음 시험(30줄)은 지침의 예시와 문항이 겹쳤다. 지침의 출력 예시가 1번 문항의 정답과 같았고, 규칙을 설명하는 예시 표현이 7·12·15번 문항에 그대로 있었다.",
         "- 29번은 처음에 틀린 뒤 규칙을 고치고 같은 30줄로 다시 풀었다. 그래서 30줄을 모두 맞힌 것은 '개발하면서 한 점검'이지 성능의 근거가 아니다.\n",
         "## 어떻게 했나\n",
         "1. 지침 3판: 규칙은 그대로 두고, 문항과 겹치던 예시 표현을 일반 설명으로 바꿨다. 2판은 `지침_일지기록_2판.md`에 남겼다.",
         "2. 새 문항 %d줄: 지침을 보지 않은 작업자가 시간표와 기준 날짜만 받고 썼다. 개발용 30줄과 같거나 숫자만 바꾼 문장은 쓰지 않게 했다." % len(inp),
         "3. 정답: 두 작업자가 따로 썼다. 처음에는 둘 다 '지침이 답을 정한다'고 보고 기록까지 같았던 줄만 채점하고, 한 명이라도 '지침이 정하지 않았다'고 본 줄은 채점에서 뺐다. 지금은 %d줄을 채점하고 %d줄을 뺀다." % (len(inside), len(outside)),
         "4. 풀이: 정답을 보지 않은 새 작업자가 지침 3판만 읽고 한 번 풀었다. 지침은 풀이 뒤에 고치지 않았다.",
         "5. 검토로 고친 범위: %s 풀이는 다시 하지 않았고 출력도 그대로다.\n" % (" ".join("%d번은 %s." % (i, "채점에 넣었다" if gold[i]["scope"] == "안" else "채점에서 뺐다") for i in adjusted) or "없다."),
         "## 검토로 범위를 고친 줄\n"]
    L += ["- %d번 \"%s\": %s" % (i, inp[i]["text"], gold[i]["조정"]) for i in adjusted] or ["- 없음"]
    L += ["",
         "## 결과\n",
         "- 지침이 답을 정하는 %d줄: 정답과 완전히 같은 줄 **%d줄**, 기록 %d개 중 %d개 일치." % (sc["채점한 줄"], sc["정답과 완전히 같은 줄"], sc["정답 기록 수"], sc["맞힌 기록 수"]),
         "- 지침이 답을 정하지 않는 %d줄: 받아들일 만함 %d줄, 주의 %d줄, **문제 있음 %d줄**." % (len(outside), verdict["받아들일 만함"], verdict["주의"], verdict["문제 있음"])]
    if "개발용 30줄을 지침 3판으로 다시 처리" in add:
        d3 = add["개발용 30줄을 지침 3판으로 다시 처리"]
        L.append("- (참고) 개발용 30줄을 지침 3판으로 다시 풀면 %d줄이 정답과 같다. 예시 표현을 뺀 것 때문에 달라진 줄은 %s." % (
            d3["정답과 완전히 같은 줄"], "없다" if not d3["틀린 줄"] else ", ".join(str(w["id"]) for w in d3["틀린 줄"]) + "번"))
    L += ["", "## 틀린 줄 (채점한 %d줄 가운데)\n" % sc["채점한 줄"]]
    L += ["- %d번 \"%s\"\n  - 정답: %s\n  - 출력: %s" % (w["id"], w["말"], brief(w["정답"]), brief(w["출력"])) for w in sc["틀린 줄"]] or ["- 없음"]
    L += ["", "## 지침이 답을 정하지 않는 줄\n",
          "정답과 견주지 않고 출력을 읽어 판단했다. 기준: 말에 없는 것을 지어냈는가, 분명하지 않은데 확인 표시 없이 단정했는가, 집계를 틀리게 만들 기록인가.\n",
          "| 번호 | 말 | 풀이가 만든 기록 | 판단 | 이유 |", "|---|---|---|---|---|"]
    for i in outside:
        v = review["판단"][str(i)]
        L.append("| %d | %s | %s | %s | %s |" % (i, inp[i]["text"], brief(out.get(i, {}).get("records", [])), v["결과"], v["이유"]))
    L += ["", "문제가 된 %d줄은 모두 같은 종류다. 아직 열리지 않았거나 인원을 말하지 않은 수업을 '진행' 기록으로 만들었다. 이대로 집계하면 진행 횟수가 부풀 수 있다.\n" % verdict["문제 있음"],
          "다음 지침에 넣을 것(이번에는 고치지 않았다. 시험을 본 뒤에 지침을 고치고 같은 문항으로 다시 재면 처음의 잘못을 되풀이하게 된다):\n"]
    L += ["- " + x for x in review["다음 지침에 넣을 것"]]
    L += ["", "## 이 결과를 읽을 때\n",
          "- 문항, 정답, 풀이를 모두 같은 계열의 모델(Claude)이 만들었다. 사람이 쓴 문항도, 사람이 확인한 정답도 없다. 실제로 지침이 정하지 않은 %d줄에서도 풀이는 두 번째 정답 작성자의 답과 %d줄이 같았다. 같은 모델이 같은 지침을 같은 식으로 읽는다는 뜻이고, 그만큼 채점한 %d줄의 일치도 실제보다 좋게 나왔을 수 있다." % (len(outside), same2, sc["채점한 줄"]),
          "- 그래서 이 숫자는 '지침과 예시 시간표가 주어졌을 때 규칙이 정한 범위에서는 규칙대로 처리한다'는 것까지만 말해 준다. 현장 정확도가 아니다.",
          "- 글로 주어진 말만 시험했다. 음성 인식은 시험하지 않았다.",
          "- 팀이 할 일: 채점한 %d줄의 정답 가운데 10줄을 골라 사람이 직접 확인한다(`새시험_정답.jsonl`의 `why`에 근거가 적혀 있다). 그리고 실제 운영자의 말로 다시 잰다." % sc["채점한 줄"],
          ""]
    open(os.path.join(HERE, "새시험_결과.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L))
    print("새 문항: 채점 %d줄 중 %d줄 일치, 규칙 밖 %d줄(%s)" % (sc["채점한 줄"], sc["정답과 완전히 같은 줄"], len(outside), dict(verdict)))
    return add


def main():
    inp, out, gold = load("시험_입력_30건.jsonl"), load("시험_출력_30건_2판.jsonl"), load("정답_30건.jsonl")
    assert set(inp) == set(gold), "입력과 정답의 줄 번호가 다르다"
    assert set(out) <= set(gold), "정답에 없는 줄 번호가 출력에 있다: %s" % sorted(set(out) - set(gold))
    # 출력에 없는 줄은 정답이 빈 목록이어도 맞힌 것으로 치지 않는다(아래에서 틀린 줄로 센다)
    missing = sorted(set(gold) - set(out))
    line_ok, rec_total, rec_hit, extra = 0, 0, 0, 0
    field_hit = {f: 0 for f in FIELDS}
    field_n = 0
    wrong = []
    for i in sorted(gold):
        g = gold[i]["records"]
        o = out.get(i, {}).get("records", [])
        gk, ok = sorted(map(key, g), key=str), sorted(map(key, o), key=str)
        rec_total += len(g)
        hits = matched(gk, ok)
        rec_hit += hits
        extra += max(0, len(o) - len(g))
        # 항목별: 같은 프로그램·순서로 짝지어 비교(기록 수가 같을 때만)
        if len(g) == len(o):
            for a, b in zip(sorted(g, key=lambda r: (r["program_id"], r["date"])), sorted(o, key=lambda r: (str(r.get("program_id")), str(r.get("date"))))):
                field_n += 1
                for f in FIELDS:
                    field_hit[f] += int(a.get(f) == b.get(f))
        if gk == ok and i in out:
            line_ok += 1
        else:
            wrong.append({"id": i, "말": inp[i]["text"], "정답": g, "출력": o})
    n = len(gold)
    stats = {"시험일": "2026-11-19", "입력 수": n, "출력이 없는 줄": missing, "정답과 완전히 같은 줄": line_ok, "줄 정확도": line_ok / n,
             "정답 기록 수": rec_total, "맞힌 기록 수": rec_hit, "기록 정확도": rec_hit / rec_total, "정답보다 많이 만든 기록 수": extra,
             "항목별 정확도(기록 수가 같은 줄만, 기록 %d개)" % field_n: {f: field_hit[f] / field_n for f in FIELDS} if field_n else {},
             "틀린 줄": wrong,
             "방법": "입력 30줄은 팀이 만든 예시(실제 운영자의 말이 아님). 정답은 출력을 보기 전에 적었다. 처리는 Claude 모델(별도 작업 창, 정답 파일을 보지 않음)이 지침 문서만 읽고 했다. 입력과 정답도 Claude로 작성했다. 지침과 정답 29번을 한 번 고친 뒤 새 작업 창으로 다시 처리한 결과다."}
    first = None
    if os.path.exists(os.path.join(HERE, "시험_출력_30건_1판.jsonl")):
        o1 = load("시험_출력_30건_1판.jsonl")
        same = [i for i in sorted(gold) if sorted(map(key, gold[i]["records"]), key=str) == sorted(map(key, o1.get(i, {}).get("records", [])), key=str)]
        first = {"고친 정답과 같은 줄 수": len(same), "고친 정답과 다른 줄": [i for i in sorted(gold) if i not in same]}
        stats["1차 시험(지침 1판)의 출력을 고친 정답으로 채점"] = first
    stats["이 30줄의 성격"] = ("개발용 점검이다. 지침 2판의 예시 표현이 문항과 겹쳤고(출력 예시가 1번 정답과 같았다), 틀린 문항을 보고 규칙을 고친 뒤 같은 문항으로 다시 풀었다. "
                           "성능의 근거로 쓰지 않는다. 새 문항으로 한 시험은 '새 문항 시험' 항목과 시제품/일지기록_시험/새시험_결과.md 에 있다")
    stats.update(new_test(inp, gold))
    os.makedirs(os.path.join(ROOT, "분석"), exist_ok=True)
    json.dump(stats, open(os.path.join(ROOT, "분석", "stats_prototype.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    # 활동일지와 누계(코드가 계산)
    rows = []
    for i in sorted(out):
        for r in out[i].get("records", []):
            rows.append({"줄": i, "날짜": r.get("date"), "프로그램": NAMES.get(r.get("program_id"), r.get("program_id")), "상태": r.get("status"),
                         "참석": r.get("attendees"), "확인 필요": "예" if r.get("needs_check") else "", "메모": r.get("note", ""), "원래 말": inp[i]["text"]})
    with open(os.path.join(HERE, "활동일지_예시.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (str(r["날짜"]), r["프로그램"])))
    L = ["# 개발용 30줄 점검 결과: 말 한 줄 → 활동일지 기록\n",
         "**이 문서의 30줄은 지침을 고치는 데 쓴 개발용 문항이다. 성능의 근거로 쓰지 않는다.** 지침 2판의 예시 표현이 문항과 겹쳤고(출력 예시가 1번 문항의 정답과 같았다), "
         "29번은 틀린 뒤 규칙을 고치고 같은 문항으로 다시 풀었다. 새 문항으로 한 시험은 `새시험_결과.md`에 있다.\n",
         "시험일 %s. %s\n" % (stats["시험일"], stats["방법"]),
         "## 결과\n",
         "- 말 %d줄 가운데 정답과 완전히 같은 줄: **%d줄 (%.0f%%)**" % (n, line_ok, 100 * line_ok / n),
         "- 정답 기록 %d개 가운데 맞힌 기록: **%d개 (%.0f%%)**. 정답보다 많이 만든 기록: %d개" % (rec_total, rec_hit, 100 * rec_hit / rec_total, extra),
         "- 항목별 정확도(기록 수가 정답과 같은 줄의 기록 %d개 기준): %s\n" % (
             field_n, ", ".join("%s %.0f%%" % ({"program_id": "프로그램", "date": "날짜", "attendees": "인원", "status": "진행/휴강", "needs_check": "확인 필요 표시"}[f],
                                                 100 * field_hit[f] / field_n) for f in FIELDS) if field_n else "-"),
         "채점 기준: 프로그램, 날짜, 인원, 진행/휴강, 확인 필요 표시 다섯 항목이 모두 정답과 같아야 맞힌 것으로 셌다. 메모(자유 글)는 채점하지 않았다.\n",
         "## 틀린 줄\n"]
    if first:
        L.insert(2, "## 시험을 두 번 했다\n\n"
                    "- 1차(지침 1판): 30줄 모두 당시의 정답과 같았다. 그런데 검토에서 29번 정답이 지침과 어긋난다는 지적을 받았다. "
                    "\"요가 선생님이 다음 주 월요일은 못 오신대요\"는 쉰다고 말한 것이 아닌데, 정답이 휴강으로 단정하고 있었다.\n"
                    "- 그래서 지침에 '강사가 못 온다고만 했으면 휴강으로 단정하지 않고 확인 필요로 표시한다'를 넣고(지침 2판) 정답 29번을 고쳤다. "
                    "1차 출력을 고친 정답으로 다시 채점하면 %d줄이 같고, 다른 줄은 %s번이다.\n"
                    "- 2차(지침 2판): 새 작업자가 고친 지침으로 30줄을 처음부터 다시 처리했다. 아래 결과는 2차의 것이다. "
                    "1차 출력은 `시험_출력_30건_1판.jsonl`, 지침 1판은 `지침_일지기록_1판.md`에 남겼다.\n" % (
                        first["고친 정답과 같은 줄 수"], ", ".join(str(i) for i in first["고친 정답과 다른 줄"]) or "없음"))
    if wrong:
        for wd in wrong:
            L.append("- %d번 \"%s\"\n  - 정답: %s\n  - 출력: %s" % (wd["id"], wd["말"], json.dumps(wd["정답"], ensure_ascii=False), json.dumps(
                [{k: r.get(k) for k in FIELDS} for r in wd["출력"]], ensure_ascii=False)))
    else:
        L.append("- 없음")
    L += ["\n## 한계\n",
          "- 입력은 팀이 만든 예시 30줄이다. 실제 운영자의 말, 실제 음성 인식 결과로 한 시험이 아니다. 사투리와 고쳐 말하기를 넣었지만 실제 말은 더 흐트러져 있을 것이다.",
          "- 음성을 글로 바꾸는 단계(음성 인식)는 시험하지 않았다. 글로 주어진 말을 이해하는 단계만 봤다.",
          "- 시간표와 날짜 규칙을 지침에 적어 주었다. 시설마다 이 지침을 만들어야 한다.",
          "- 입력과 정답을 만든 쪽(팀이 Claude로 작성)과 푼 쪽이 같은 계열의 모델이고, 규칙을 지침에 모두 적어 준 조건이다. 이 숫자는 '지침과 예시 시간표가 주어진 합성 입력에서의 일치율'이고, 현장 정확도로 일반화할 수 없다.",
          "- 30줄은 적다. 본선 기간에 실제 운영자의 말 50건 이상으로 다시 잰다.\n",
          "## 1차 시험에서 모델이 판단하기 어려웠다고 보고한 줄\n",
          "- 29번(\"요가 선생님이 다음 주 월요일은 못 오신대요\"): 휴강이라고 직접 말하지 않았다. 휴강으로 기록했지만 대체 강사가 올 수도 있어 운영자에게 되묻는 편이 낫다고 보고했다. 이 보고와 검토의 지적에 따라 지침 2판에 규칙을 넣었다.",
          "- 23번(\"한 명은 다음 주부터 온다 카네\"): 다음 주 수업의 기록을 따로 만들지 않고 오늘 기록의 메모에만 적었다.\n",
          "## 2차 시험에서 모델이 판단하기 어려웠다고 보고한 줄\n",
          "- 18번('오늘 요가 열 명'): 오늘은 목요일인데 요가는 월·수·금이다. 기록은 만들고 확인 필요로 표시했다.",
          "- 5번('지난 토요일'): '지난주 토요일'로 읽든 '가장 가까운 지난 토요일'로 읽든 11월 14일이어서 그 날짜로 적었다.",
          "- 29번: 지침 2판의 규칙대로 휴강으로 적고 확인 필요로 표시했다.",
          "- 6번·14번(쉰다고 직접 말한 휴강): 휴강 사유를 메모에 적을지는 지침에 없어 짧게 적었다. 메모는 채점하지 않는다.\n",
          "## 뽑힌 기록으로 만든 활동일지\n",
          "`활동일지_예시.csv`에 있다. 날짜순으로 정리했고, 프로그램별 참석 누계는 아래와 같다(코드가 계산). 확인이 필요하다고 표시된 기록은 운영자가 확인하기 전이므로 누계에 넣지 않고 '확인 대기'로 따로 셌다.\n",
          "| 프로그램 | 진행한 수업 수 | 참석 누계 | 휴강 | 확인 대기 |", "|---|---|---|---|---|"]
    agg = {}
    for r in rows:
        a = agg.setdefault(r["프로그램"], [0, 0, 0, 0])
        if r["확인 필요"]:                    # 운영자가 확인하기 전의 기록은 누계에 넣지 않고 따로 센다
            a[3] += 1
        elif r["상태"] == "진행":
            a[0] += 1
            a[1] += int(r["참석"] or 0)
        else:
            a[2] += 1
    for k, (c, s, h, w) in sorted(agg.items()):
        L.append("| %s | %d | %d | %d | %d |" % (k, c, s, h, w))
    L.append("\n주의: 시험용 30줄은 서로 독립이라 같은 날 같은 수업이 여러 번 나온다. 위 누계는 '코드가 합계를 낸다'는 것을 보이는 예시이고 실제 실적이 아니다.\n")
    open(os.path.join(HERE, "시험_결과.md"), "w", encoding="utf-8").write("\n".join(L))
    print("줄 %d/%d, 기록 %d/%d, 추가 기록 %d, 출력 없는 줄 %s" % (line_ok, n, rec_hit, rec_total, extra, missing))
    for wd in wrong:
        print("틀림:", wd["id"], wd["말"], "| 정답", [key(r) for r in wd["정답"]], "| 출력", [key(r) for r in wd["출력"]])


if __name__ == "__main__":
    main()
