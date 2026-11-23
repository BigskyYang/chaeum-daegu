# -*- coding: utf-8 -*-
"""누리집에서 옮겨 적은 원자료(data/raw/seogu_*.txt)를 누리집과 다시 대조한다.

왜 만들었나: 강좌 목록과 신청 인원은 누리집 화면에서 옮겨 적은 것이라, 옮기다 틀린 곳이 없는지 두 번째 확인이 필요했다.
무엇을 대조하나
  1) 구청 통합예약의 주민자치센터 강좌(4쪽), 평생학습센터 강좌(1~6쪽): 이 스크립트가 누리집을 다시 받아 줄마다 대조한다.
  2) 서구통합도서관 8곳의 강좌·신청 현황: 누리집이 스크립트의 접속을 받지 않는다(TLS 연결 실패. 검증을 끄지 않는다).
     그래서 브라우저로 탭 8개를 다시 열어 표를 같은 형식의 글로 만들고 그 글의 SHA-256을 받아 적었다(data/raw/recheck_library_hashes.json).
     이 스크립트는 옮겨 적은 파일의 도서관별 구역에서 같은 방식으로 SHA-256을 계산해 견준다. 같으면 한 글자도 다르지 않다는 뜻이다.
  3) 대조하지 않은 것: 서구문화회관, 서구국민체육센터, 비원뮤직아카데미 목록(화면 구조가 달라 자동 대조를 만들지 않았다).
주의: 누리집의 신청 인원은 시간이 지나면 바뀐다. 다른 줄이 나오면 옮겨 적다 틀린 것인지, 그 사이에 바뀐 것인지 사람이 봐야 한다.
출력: 검증/원자료_재확인.md, data/raw/recheck_gu_<날짜>.txt (다시 받은 줄. 강사 이름은 남기지 않는다)
사용: python scripts/recheck_sources.py          (구청 누리집을 다시 받는다. 1분쯤 걸린다)
      python scripts/recheck_sources.py --offline (이미 받아 둔 recheck_gu_*.txt 로 보고서만 다시 만든다)
"""
import glob
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import OUT, RAW, ROOT  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
UA = {"User-Agent": "research-script/0.1 (public course list check)"}
BASE = "https://www.dgs.go.kr"
LIB_URL = "https://library.daegu.go.kr/seogulib/module/course/index.do?menu_idx=32&searchCate1=17&homepage_id=%s"
SP = re.compile(r"\s+")


def clean(s):
    return SP.sub(" ", html.unescape(re.sub(r"<[^>]+>", " ", s)).replace(" ", " ")).strip()


def post(path, page):
    req = urllib.request.Request(BASE + path, data=urllib.parse.urlencode({"page": page}).encode(), headers=UA)
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")


def items(page_html):
    """목록의 강좌 한 건씩: (작은 글, 큰 글, {항목: 값})"""
    out = []
    for chunk in page_html.split('<div class="item">')[1:]:
        b = re.search(r'class="btxt">(.*?)</span>', chunk, re.S)
        if not b:
            continue
        s = re.search(r'class="stxt[^"]*">(.*?)</span>', chunk, re.S)
        li = {clean(k): clean(v) for k, v in re.findall(r"<li>\s*<span>(.*?)</span>(.*?)</li>", chunk, re.S)}
        out.append((clean(s.group(1)) if s else "", clean(b.group(1)), li))
    return out


def fetch_gu():
    """주민자치센터(끝 쪽까지)와 평생학습센터(1~6쪽)를 다시 받아, 옮겨 적은 파일과 같은 형식의 줄로 만든다."""
    jumin, life = [], []
    for pg in range(1, 30):
        its = items(post("/reserve/lctrCntr/list.do?mid=0102000000", pg))
        if not its:
            break
        jumin += ["%d | %s %s | %s | %s | %s" % (pg, dong, name, li.get("운영기간", ""), li.get("시간", ""), li.get("인원", "")) for dong, name, li in its]
        time.sleep(1.0)
    for pg in range(1, 7):
        its = items(post("/reserve/lifelong/list.do?mid=0106000000", pg))
        life += ["%d | %s | %s | %s | %s" % (pg, name, li.get("교육기간", ""), li.get("강의시간", ""), li.get("신청자", "")) for _, name, li in its]
        time.sleep(1.0)
    return jumin, life


def local_lines(name, section=None):
    """옮겨 적은 파일의 자료 줄(주석과 빈 줄 제외). section 을 주면 '## [section]' 구역만."""
    out, on = [], section is None
    for ln in open(os.path.join(RAW, name), encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("## ["):
            on = section is not None and ln.startswith("## [" + section)
            continue
        if on and ln.strip() and not ln.startswith("#"):
            out.append(SP.sub(" ", ln).strip())
    return out


def library_sections():
    sec, cur = {}, None
    for ln in open(os.path.join(RAW, "seogu_library_enrollment.txt"), encoding="utf-8"):
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        if ln.startswith("@@"):
            name, cur = [x.strip() for x in ln[2:].split("|")]
            sec[cur] = {"도서관": name, "줄": []}
            continue
        sec[cur]["줄"].append(SP.sub(" ", ln.replace(" ", " ")).strip())
    return sec


def compare(local, site):
    # 빈 칸의 띄어쓰기 차이('|  |'와 '| |')는 내용 차이가 아니므로 양쪽을 같은 방식으로 정리한 뒤 견준다
    local, site = [SP.sub(" ", x).strip() for x in local], [SP.sub(" ", x).strip() for x in site]
    ls, ss = set(local), set(site)
    return {"옮겨 적은 줄": len(local), "다시 받은 줄": len(site), "같은 줄": len(ls & ss), "옮겨 적은 쪽에만 있는 줄": [x for x in local if x not in ss],
            "누리집에만 있는 줄": [x for x in site if x not in ls]}


def main():
    today = time.strftime("%Y-%m-%d")
    if "--offline" in sys.argv:
        saved = sorted(glob.glob(os.path.join(RAW, "recheck_gu_*.txt")))[-1]
        when = os.path.basename(saved)[len("recheck_gu_"):-4]
        txt = open(saved, encoding="utf-8").read().split("\n@@\n")
        jumin, life = txt[0].split("\n")[1:], txt[1].split("\n")[1:]
    else:
        when = time.strftime("%Y-%m-%d %H시 %M분")
        jumin, life = fetch_gu()
        open(os.path.join(RAW, "recheck_gu_%s.txt" % today), "w", encoding="utf-8", newline="\n").write(
            "# 주민자치센터 (다시 받은 시각 %s)\n" % when + "\n".join(jumin) + "\n@@\n# 평생학습센터 1~6쪽\n" + "\n".join(life))
        when = today + " " + when.split(" ", 1)[1] if " " in when else when
    cj = compare(local_lines("seogu_jumin_programs.txt"), jumin)
    cl = compare(local_lines("seogu_gu_programs.txt", "평생학습센터"), life)

    seen = json.load(open(os.path.join(RAW, "recheck_library_hashes.json"), encoding="utf-8"))
    lib_rows, lib_ok = [], True
    for tab, sec in library_sections().items():
        mine = hashlib.sha256("\n".join(sec["줄"]).encode("utf-8")).hexdigest()
        site = seen["탭"].get(tab, {})
        ok = mine == site.get("sha256") and len(sec["줄"]) == site.get("줄 수")
        lib_ok = lib_ok and ok
        lib_rows.append("| %s | %d | %d | %s… | %s |" % (sec["도서관"], len(sec["줄"]), site.get("줄 수", -1), mine[:12], "같음" if ok else "**다름**"))
    lib_n = sum(len(s["줄"]) for s in library_sections().values())

    en = json.load(open(os.path.join(OUT, "stats_enrollment.json"), encoding="utf-8"))
    tabs = {s["도서관"]: t for t, s in library_sections().items()}

    def sheet(rows):
        out = ["| 도서관 | 강좌 | 요일·시작 | 신청 / 정원 | 대기자 | 확인 |", "|---|---|---|---|---|---|"]
        for r in sorted(rows, key=lambda r: (r["기관"], r["요일"], r["시작"])):
            out.append("| %s | %s | %s %s | %d / %d | %d | ☐ |" % (r["기관"], r["강좌명"], r["요일"], r["시작"], r["신청"], r["정원"], r["대기자"]))
        return out

    def diff_lines(c):
        if not c["옮겨 적은 쪽에만 있는 줄"] and not c["누리집에만 있는 줄"]:
            return ["- 다른 줄 없음"]
        return (["- 옮겨 적은 쪽에만 있는 줄:"] + ["  - `%s`" % x for x in c["옮겨 적은 쪽에만 있는 줄"]] +
                ["- 누리집에만 있는 줄:"] + ["  - `%s`" % x for x in c["누리집에만 있는 줄"]])

    et, ew = en["7세 이하가 참여할 수 있는 강좌"], en["성인"]["주말"]
    L = ["# 원자료 재확인: 옮겨 적은 숫자가 누리집과 같은가\n",
         "강좌 목록과 신청 인원은 누리집 화면에서 옮겨 적은 것이다. 옮기다 틀린 곳이 없는지 누리집을 다시 열어 대조했다. 이 문서는 `scripts/recheck_sources.py`가 만든다.\n",
         "## 결과\n",
         "| 자료 | 옮겨 적은 줄 | 다시 받은 줄 | 같은 줄 | 방법 |", "|---|---|---|---|---|",
         "| 서구통합도서관 8곳의 강좌·신청 현황 | %d | %d | %s | 브라우저로 탭 8개를 다시 열어 표 전체의 SHA-256을 견줌 (%s) |" % (
             lib_n, sum(v["줄 수"] for v in seen["탭"].values()), "%d (전부)" % lib_n if lib_ok else "다른 구역 있음", seen["확인 시각"]),
         "| 주민자치센터 강좌 (구청 통합예약) | %d | %d | %d | 스크립트가 다시 받아 줄마다 대조 (%s) |" % (cj["옮겨 적은 줄"], cj["다시 받은 줄"], cj["같은 줄"], when),
         "| 평생학습센터 강좌 1~6쪽 (구청 통합예약) | %d | %d | %d | 같음 |" % (cl["옮겨 적은 줄"], cl["다시 받은 줄"], cl["같은 줄"]),
         "| 서구문화회관, 서구국민체육센터, 비원뮤직아카데미 | - | - | - | **대조하지 않음** (화면 구조가 달라 자동 대조를 만들지 않았다. 세 곳 모두 걸어서 20분 범위 밖이고 '모은 강좌 전체' 비율에만 들어간다) |\n",
         "## 도서관 (탭별)\n",
         "브라우저에서 받은 표를 옮겨 적은 파일과 같은 형식의 글로 만들고, 그 글의 SHA-256(글이 한 글자라도 다르면 달라지는 지문)을 견줬다. '작은도서관' 탭은 이번에도 '등록된 프로그램이 없습니다'였다.\n",
         "| 도서관 | 옮겨 적은 줄 | 누리집 줄 | 지문 | 결과 |", "|---|---|---|---|---|"] + lib_rows + [
         "", "## 주민자치센터\n"] + diff_lines(cj) + ["", "## 평생학습센터\n"] + diff_lines(cl) + [
         "", "## 사람이 직접 볼 확인표 (5분)\n",
         "제안서의 핵심 숫자 두 개가 아래 강좌들에서 나온다. 도서관 누리집의 해당 탭을 열어 신청 인원과 정원, 대기자를 눈으로 확인하고 ☐에 표시한다. 누리집 주소: `%s` 의 끝에 탭 번호를 붙인다(%s).\n" % (
             LIB_URL % "", ", ".join("%s %s" % (k, v) for k, v in sorted(tabs.items()))),
         "**7세 이하가 들을 수 있는 강좌 %d개: 신청 %d명 / 정원 %d명 (%.0f%%), 대기자 %d명**\n" % (et["강좌 수"], et["신청"], et["정원"], 100 * et["신청률"], et["대기자 합"])] + sheet(
             en["7세 이하가 참여할 수 있는 강좌 목록"]) + [
         "", "**주말 성인 강좌 %d개: 신청 %d명 / 정원 %d명 (%.0f%%), 대기자 %d명**\n" % (ew["강좌 수"], ew["신청"], ew["정원"], 100 * ew["신청률"], ew["대기자 합"])] + sheet(
             en["성인 주말 강좌 목록"]) + [
         "", "## 읽을 때 주의\n",
         "- 이 대조는 '옮겨 적은 글이 누리집의 글과 같은가'만 본다. 누리집에 적힌 숫자가 실제 신청 인원과 맞는지는 알 수 없다(원고개도서관은 오프라인 신청이 모두 0으로 적혀 있다).",
         "- 도서관 쪽은 누리집이 스크립트의 접속을 받지 않아 사람이 브라우저로 받아 적은 지문과 견줬다. 그래서 이 폴더만으로 확인할 수 있는 것은 '받아 적은 지문과 원자료 파일이 같다'까지다. 누리집에서 다시 받은 일 자체는 이 폴더로 따로 검증할 수 없다. 다음에 다시 대조할 때는 받은 표의 원문도 함께 보관한다.",
         "- 신청 인원은 시간이 지나면 바뀐다. 이 문서는 위에 적은 시각의 결과다.",
         "- 대상·요일·시간을 읽어 분류한 규칙(`build_programs.py`)이 맞는지는 이 대조의 범위가 아니다. 그 부분은 codex 검토에서 표본으로 확인했다."]
    open(os.path.join(ROOT, "검증", "원자료_재확인.md"), "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print("도서관: %s / 주민자치센터: %d줄 중 %d줄 같음 / 평생학습센터: %d줄 중 %d줄 같음" % ("전부 같음" if lib_ok else "다른 구역 있음", cj["옮겨 적은 줄"], cj["같은 줄"], cl["옮겨 적은 줄"], cl["같은 줄"]))
    print("저장: 검증/원자료_재확인.md")


if __name__ == "__main__":
    main()
