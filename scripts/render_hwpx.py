"""제안서 md(서식 2)를 팀이 쓰던 한글 파일(hwpx)에 옮겨 넣는다.

- 서식 1, 그리고 서식 2의 제목 상자·1절 앞부분(제안명·적용 대상지 표·대상지 여건)은 팀이 쓴 그대로 둔다.
  (대상지 여건 첫 줄의 겹친 글머리표와 표의 오타 '재생지원센트'만 고친다.)
- 1절 사업목적부터 8절까지는 제안서/아이디어_제안서_서식2.md 내용으로 채운다.
  양식의 (예시) 줄과 ※ 작성 안내 줄은 지운다.
- 7절은 양식의 선택 표에 ☑를 표시하고, 아래 칸에 시기별 표를 넣는다.
- 8절에는 그림 3과 그림 4(보고서 초안 화면 한 장)를 넣는다. 그림 1·2는 팀 노션에 있어 넣을 자리만 빨간 글씨로 표시한다.
- 서식 3~6(서약서·동의서)은 손대지 않는다.
- 글꼴·문단 모양은 팀이 1절에 쓴 것(나눔바른고딕, ○ 문단, '- ' 문단, 표)을 따르고, 본문 크기는 11pt로 맞춘다.

사용: python render_hwpx.py <원본.hwpx> <출력.hwpx>
"""
import copy
import os
import re
import sys
import time
import zipfile

from lxml import etree
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MD = os.path.join(ROOT, "제안서", "아이디어_제안서_서식2.md")
FIGS = {
    3: [os.path.join(ROOT, "분석", "fig_timetable.png")],
    4: [os.path.join(ROOT, "시제품", "화면", "화면_주요장면_아래(보고서초안).png")],
}
CM = 2835  # 1cm (HWPUNIT, 7200 = 1inch)
FIG_WIDTH = {3: 16 * CM, 4: 13 * CM}
IMG_WIDTH = {"화면_주요장면_아래(보고서초안).png": 12 * CM, "fig_timetable_20min.png": 10.5 * CM}  # 본문 안 그림의 너비(없으면 16cm)
BODY_HEIGHT = int(os.environ.get("BODY_PT", "11")) * 100  # 본문 글자 크기. 10쪽 제한 때문에 11pt(팀이 1절에 쓴 12pt도 함께 11pt가 됨). BODY_PT=12 로 되돌릴 수 있다
SEP_HEIGHT = 500  # ○ 문단 사이 빈 줄은 5pt로 낮게

NS_HP = "http://www.hancom.co.kr/hwpml/2011/paragraph"
NS_HC = "http://www.hancom.co.kr/hwpml/2011/core"
NS_HH = "http://www.hancom.co.kr/hwpml/2011/head"
HP = "{%s}" % NS_HP
HC = "{%s}" % NS_HC
HH = "{%s}" % NS_HH

# 팀이 1절에 쓴 모양 (header.xml 의 id)
P_HEAD, C_HEAD = "66", "151"      # 절 제목: 나눔바른고딕 12pt 굵게
P_CIRCLE, C_BODY = "67", "156"    # ○ 문단 (내어쓰기), 본문 12pt
C_CIRCLE = "152"                  # '○ 제목: ' 부분 12pt
P_DASH, C_DASH = "73", "157"      # '- ' 문단 (왼쪽 여백 3000)
P_CELL_HEAD, P_CELL, P_CENTER = "54", "69", "68"
C_CELL = "153"                    # 표 안 10pt
C_TBL_RUN = "118"
BF_CELL, BF_TBL = "6", "2"

# 표마다 칸 너비 (합 47610, 1절 대상지 표와 같은 너비). 첫 행 머리글로 찾는다.
WIDTHS = {
    ("지표", "목표", "재는 방법"): [13000, 9600, 25010],
    ("시설(사업)", "드러난 문제"): [15000, 32610],
    ("기능", "하는 일", "화면 문구 예시"): [9000, 22110, 16500],
    ("단계", "맡는 쪽"): [15000, 32610],
    ("기존 방식·서비스", "한계", "똑똑의 차이"): [13000, 19610, 15000],
    ("단계", "맡는 쪽", "하는 일"): [6500, 9500, 31610],
    ("데이터", "출처", "쓰임"): [17000, 17610, 13000],
    ("범위", "대상"): [10000, 37610],
    ("시기", "팀이 만드는 것", "도움받고 싶은 내용"): [7600, 19400, 18600],
    ("위험", "대응"): [15000, 32610],
    ("지표", "목표", "측정 방법"): [13000, 9800, 24810],
    ("구분", "현황(출처)"): [9000, 38610],
    ("이용자", "겪는 어려움", "똑똑이 주는 것"): [11000, 19000, 17610],
    ("대구·평리들마을 여건", "해결방안에 반영한 점"): [21000, 26610],
    ("현장에서 들은 것", "제안에 반영한 것"): [24000, 23610],
    ("단계(시기)", "내용"): [11500, 36110],
    ("AI 기능·도구", "쓰임"): [15500, 32110],
    ("시점", "데이터", "출처", "활용 방법"): [6200, 16500, 14000, 10910],
}

# 팀이 서식 1·2에 적은 옛 이름을 새 이름으로 바꾼다(11/23 밤 사용자 결정). 제목은 md 첫 줄에서 읽는다.
RENAME = [("채움: 도시재생 거점시설의 AI 마을사무장", None), ("채움: 도시재생 거점시설의 AI사무장", None), ("AI 마을사무장", "AI 운영비서")]

# 팀이 한글 파일에 직접 쓴 1절 앞부분을 같은 공공 보고서식 문체로 바꾼다(문장이 그대로일 때만. 팀이 고쳤으면 손대지 않고 알린다).
USER_1 = {
    "○ 적용 대상지: 대구 서구 평리1동 평리들마을 커뮤니티센터를 1차 실증 대상지로 제안한다. 이후 대구 다른 도시재생 거점시설로 넓힌다.":
        "○ 적용 대상지: 대구 서구 평리1동 평리들마을 커뮤니티센터에서 1차 실증 후 대구 도시재생 거점시설로 단계적 확대",
    "2025년 12월 설립된 들마을 협동조합이 1층 무인카페를 맡았다. 2층 생활체육실과 문화강좌실은 올해 시범 운영 뒤 2027년부터 정식 운영할 계획이다 (대구신문 2026.11.11).":
        "평리들마을 도시재생사업은 올해 종료됨. 1층 무인카페를 맡은 들마을 협동조합은 2025. 12. 설립된 신생 조직임. 2층 생활체육실·문화강좌실은 올해 시범 운영 후 2027년 정식 운영 예정(대구신문, 2026. 11. 11.)",
    "정식 프로그램을 짜는 시기에 맞춰 적용할 수 있다": "→ 운영 체계를 갖추는 시기에 맞춰 적용 가능",
    "운영난이 확인된 시설에서 우선적으로 효과를 확인한다.": "운영난을 겪는 시설에서 효과 검증",
    "(창의도시 재생지원센트 누리집 등록 수, 2026.11.19)": "(창의도시재생지원센터 누리집 등록 수, 2026. 11. 19.)",
    "시설별 운영 기록을 사후관리 자료로 활용한다.": "시설별 운영 기록을 사후관리 자료로 활용",
    "- 평리들마을의 2022년부터 161억 원을 들인 도시재생사업이 올해 끝난다. 센터 3층에는 서구 안전체험관이 들어섰다 (경북매일 2026.11.11).":
        "- 평리들마을 도시재생사업(2022년부터 161억 원 투입)이 올해 종료되며, 센터 3층에는 서구 안전체험관이 들어섬(경북매일, 2026. 11. 11.)",
    "- 서구는 2022~2025년에 30대 인구가 20.1%, 유소년 인구가 8.4% 늘어 2026년 10월 인구감소지역에서 '인구활력+지역'으로 바뀌었다 (경북매일 2026.10.13).":
        "- 서구는 2022~2025년 30대 인구 20.1%, 유소년 인구 8.4% 증가로 2026. 10. 인구감소지역에서 '인구활력+지역'으로 전환(경북매일, 2026. 10. 13.)",
    "- 센터에서 직선 1km 안에 약 5만 3천 명이 산다. 20~59세가 약 50%, 60~99세가 약 40%이고, 가구의 약 40%가 1인 가구다 (SGIS 집계구 통계 2024년, 연령 비율은 0~99세 연령대 합 기준).":
        "- 센터 반경 1km 안 인구 약 5만 3천 명(20~59세 약 50%, 60세 이상 약 40%), 1인 가구 비율 약 40%(SGIS 집계구 통계, 2024년)",
}

def auto_widths(rows, total=47610):
    """너비를 정하지 않은 표: 칸마다 가장 긴 글의 제곱근에 비례(최소 5000)."""
    import math
    w = [max(math.sqrt(max(len(r[c]) for r in rows)), 1) for c in range(len(rows[0]))]
    w = [max(5000, total * x / sum(w)) for x in w]
    k = total / sum(w)
    w = [int(x * k) for x in w]
    w[-1] += total - sum(w)
    return w


_uid = [1900000000]


def uid():
    _uid[0] += 1
    return str(_uid[0])


# ---------------------------------------------------------------- md 읽기
def parse_md(path):
    """절 번호 → 블록 목록. 블록: ('label', 제목, 본문) / ('para', 글) / ('dash', 글) / ('num', 번호, 글) / ('table', 행들)"""
    secs, cur = {}, None
    lines = open(path, encoding="utf-8").read().splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i].rstrip()
        m = re.match(r"^## (\d)\. ", ln)
        if m:
            cur = int(m.group(1))
            secs[cur] = []
        elif cur is None or not ln.strip():
            pass
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c) for c in cells):
                    rows.append(cells)
                i += 1
            secs[cur].append(("table", rows))
            continue
        elif re.match(r"^!\[(.+?)\]\((.+?)\)$", ln):
            m = re.match(r"^!\[(.+?)\]\((.+?)\)$", ln)
            secs[cur].append(("image", m.group(1), m.group(2)))
        elif ln.startswith("  - "):
            secs[cur].append(("dash2", ln[4:]))
        elif ln.startswith("- "):
            secs[cur].append(("dash", ln[2:]))
        elif re.match(r"^\d+\. ", ln):
            n, t = ln.split(" ", 1)
            secs[cur].append(("num", n, t))
        else:
            m = re.match(r"^\*\*(.+?)\*\*:?\s*(.*)$", ln)
            if m:
                secs[cur].append(("label", m.group(1), m.group(2)))
            else:
                secs[cur].append(("para", ln))
        i += 1
    return secs


# ---------------------------------------------------------------- 문단 만들기
def el(tag, attrib=None, parent=None):
    e = etree.SubElement(parent, tag, attrib or {}) if parent is not None else etree.Element(tag, attrib or {})
    return e


def para(ppr, runs=None):
    p = el(HP + "p", {"id": "0", "paraPrIDRef": ppr, "styleIDRef": "0",
                      "pageBreak": "0", "columnBreak": "0", "merged": "0"})
    for cpr, text in (runs if runs is not None else [(C_BODY, "")]):
        r = el(HP + "run", {"charPrIDRef": cpr}, p)
        t = el(HP + "t", None, r)
        if text:
            t.text = text
    return p


def inline(text, normal, bold):
    """**굵게** 를 run 으로 나눈다."""
    out = []
    for k, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if part:
            out.append((bold if k % 2 else normal, part))
    return out


class Builder:
    def __init__(self, b12, b10, r10, sep, p_dot, pics):
        self.B12, self.B10, self.R10, self.SEP, self.P_DOT, self.pics = b12, b10, r10, sep, p_dot, pics

    def heading(self, text):
        return [para(P_HEAD, [(C_HEAD, text)]), para(P_CIRCLE, [(self.SEP, "")])]

    def blank(self):
        return para(P_CIRCLE, [(self.SEP, "")])

    def label(self, title, rest, small=False):
        head = "○ " + title + (("" if title.endswith(":") else ": ") if rest else "")
        if small:
            return para(P_CIRCLE, [(C_CIRCLE, head)] + inline(rest, C_CELL, self.B10))
        return para(P_CIRCLE, [(C_CIRCLE, head)] + inline(rest, C_BODY, self.B12))

    def dash(self, text, mark="- "):
        return para(P_DASH, [(C_DASH, mark)] + inline(text, C_BODY, self.B12))

    def dot(self, text):
        return para(self.P_DOT, [(C_DASH, "· ")] + inline(text, C_BODY, self.B12))

    def image(self, caption, path):
        full = os.path.normpath(os.path.join(os.path.dirname(MD), path))
        width = IMG_WIDTH.get(os.path.basename(full), 16 * CM)
        return [self.pics.make(full, width), para(P_CELL_HEAD, inline(caption, C_CELL, self.B10))]

    def plain(self, text):
        return para(P_DASH, inline(text, C_BODY, self.B12))

    def cell(self, col, row, width, text, head):
        tc = el(HP + "tc", {"name": "", "header": "1" if head else "0", "hasMargin": "0", "protect": "0",
                            "editable": "0", "dirty": "0", "borderFillIDRef": BF_CELL})
        sub = el(HP + "subList", {"id": "", "textDirection": "HORIZONTAL", "lineWrap": "BREAK", "vertAlign": "CENTER",
                                  "linkListIDRef": "0", "linkListNextIDRef": "0", "textWidth": "0", "textHeight": "0",
                                  "hasTextRef": "0", "hasNumRef": "0"}, tc)
        if head:
            sub.append(para(P_CELL_HEAD, [(self.B10, text)]))
        else:
            sub.append(para(P_CELL, inline(text, C_CELL, self.B10) or [(C_CELL, "")]))
        el(HP + "cellAddr", {"colAddr": str(col), "rowAddr": str(row)}, tc)
        el(HP + "cellSpan", {"colSpan": "1", "rowSpan": "1"}, tc)
        el(HP + "cellSz", {"width": str(width), "height": "1800"}, tc)
        el(HP + "cellMargin", {"left": "510", "right": "510", "top": "140", "bottom": "140"}, tc)
        return tc

    def table(self, rows, widths=None):
        key = tuple(rows[0])
        widths = widths or WIDTHS.get(key) or auto_widths(rows)
        assert len(widths) == len(key), "칸 너비가 맞지 않는 표: %s" % (key,)
        tbl = el(HP + "tbl", {"id": uid(), "zOrder": "0", "numberingType": "TABLE", "textWrap": "TOP_AND_BOTTOM",
                              "textFlow": "BOTH_SIDES", "lock": "0", "dropcapstyle": "None", "pageBreak": "CELL",
                              "repeatHeader": "1", "rowCnt": str(len(rows)), "colCnt": str(len(key)),
                              "cellSpacing": "0", "borderFillIDRef": BF_TBL, "noAdjust": "0"})
        el(HP + "sz", {"width": str(sum(widths)), "widthRelTo": "ABSOLUTE", "height": str(1800 * len(rows)),
                       "heightRelTo": "ABSOLUTE", "protect": "0"}, tbl)
        el(HP + "pos", {"treatAsChar": "0", "affectLSpacing": "0", "flowWithText": "1", "allowOverlap": "0",
                        "holdAnchorAndSO": "0", "vertRelTo": "PARA", "horzRelTo": "PARA", "vertAlign": "TOP",
                        "horzAlign": "LEFT", "vertOffset": "0", "horzOffset": "0"}, tbl)
        el(HP + "outMargin", {"left": "285", "right": "285", "top": "285", "bottom": "285"}, tbl)
        el(HP + "inMargin", {"left": "510", "right": "510", "top": "140", "bottom": "140"}, tbl)
        for r, row in enumerate(rows):
            assert len(row) == len(key), row
            tr = el(HP + "tr", None, tbl)
            for c, text in enumerate(row):
                tr.append(self.cell(c, r, widths[c], text, r == 0))
        return tbl

    def table_para(self, rows, widths=None):
        p = para(P_CIRCLE, [])
        r = el(HP + "run", {"charPrIDRef": C_TBL_RUN}, p)
        r.append(self.table(rows, widths))
        r2 = el(HP + "run", {"charPrIDRef": C_CIRCLE}, p)
        el(HP + "t", None, r2)
        return p

    def blocks(self, blocks, small_labels=()):
        out = []
        for b in blocks:
            if b[0] == "label":
                out.append(self.blank())
                out.append(self.label(b[1], b[2], small=b[1] in small_labels))
            elif b[0] == "para":
                out.append(self.plain(b[1]))
            elif b[0] == "dash":
                out.append(self.dash(b[1]))
            elif b[0] == "dash2":
                out.append(self.dot(b[1]))
            elif b[0] == "image":
                out += self.image(b[1], b[2])
            elif b[0] == "num":
                out.append(self.dash(b[2], mark=b[1] + " "))
            elif b[0] == "table":
                out.append(self.table_para(b[1]))
        return out


# ---------------------------------------------------------------- 그림
class Pictures:
    def __init__(self, template_pic, first_index):
        self.tpl = template_pic
        self.n = first_index
        self.files = []  # (zip 경로, 원본 경로, id)

    def make(self, path, width):
        self.n += 1
        item = "image%d" % self.n
        zpath = "BinData/%s.png" % item
        self.files.append((zpath, path, item))
        w_px, h_px = Image.open(path).size
        W = width
        H = round(W * h_px / w_px)
        dw, dh = w_px * 75, h_px * 75
        pic = copy.deepcopy(self.tpl)
        pid = uid()
        pic.set("id", pid)
        pic.set("instid", pid)
        pic.set("zOrder", "0")
        pic.set("textWrap", "TOP_AND_BOTTOM")
        for tag in ("sz",):
            e = pic.find(HP + tag)
            e.set("width", str(W)); e.set("height", str(H))
        pos = pic.find(HP + "pos")
        pos.attrib.update({"treatAsChar": "1", "affectLSpacing": "0", "flowWithText": "1", "allowOverlap": "0",
                           "holdAnchorAndSO": "0", "vertRelTo": "PARA", "horzRelTo": "PARA", "vertAlign": "TOP",
                           "horzAlign": "LEFT", "vertOffset": "0", "horzOffset": "0"})
        for tag in ("orgSz", "curSz"):
            e = pic.find(HP + tag)
            e.set("width", str(W)); e.set("height", str(H))
        rot = pic.find(HP + "rotationInfo")
        rot.set("centerX", str(W // 2)); rot.set("centerY", str(H // 2))
        rect = pic.find(HP + "imgRect")
        pts = [(0, 0), (W, 0), (W, H), (0, H)]
        for k, (x, y) in enumerate(pts):
            e = rect.find(HC + "pt%d" % k)
            e.set("x", str(x)); e.set("y", str(y))
        clip = pic.find(HP + "imgClip")
        clip.attrib.update({"left": "0", "right": str(dw), "top": "0", "bottom": str(dh)})
        dim = pic.find(HP + "imgDim")
        dim.set("dimwidth", str(dw)); dim.set("dimheight", str(dh))
        pic.find(HC + "img").set("binaryItemIDRef", item)
        p = para(P_CELL_HEAD, [])
        r = el(HP + "run", {"charPrIDRef": C_CELL}, p)
        r.append(pic)
        el(HP + "t", None, r)
        return p


# ---------------------------------------------------------------- 머리(header.xml): 굵은 글씨·빨간 글씨 추가
def add_paraprs(header_root):
    """'- ' 문단은 둘째 줄부터 글머리 뒤에 맞추고(내어쓰기), '· ' 셋째 단계 문단을 새로 만든다. 두 모양 모두 서식 2에서만 쓴다."""
    props = header_root.find(".//" + HH + "paraProperties")
    by_id = {c.get("id"): c for c in props.findall(HH + "paraPr")}
    def setm(pp, tag, value):
        # <hp:switch> 안에 새 단위(case)와 옛 단위(default, 값이 두 배) 두 벌이 있다. 원래 left 비율로 맞춘다.
        lefts = [int(e.get("value")) for e in pp.iter(HC + "left")]
        base = min(lefts) or 1
        for e, l in zip(pp.iter(HC + tag), lefts):
            e.set("value", str(int(value * (l / base))))

    setm(by_id[P_DASH], "intent", -720)
    # 표 안 글(10pt)의 줄 간격을 160% → 140%로(공공 문서 표에서 흔한 값). 10쪽 제한 안에 그림 네 장을 넣으려고.
    for pid in (P_CELL, P_CENTER):
        for e in by_id[pid].iter(HH + "lineSpacing"):
            e.set("value", "140")
    dot = copy.deepcopy(by_id[P_DASH])
    dot.set("id", str(max(int(k) for k in by_id) + 1))
    setm(dot, "intent", -650)
    for e in dot.iter(HC + "left"):
        e.set("value", str(int(int(e.get("value")) * 4400 / 3000)))
    props.append(dot)
    props.set("itemCnt", str(len(props.findall(HH + "paraPr"))))
    return dot.get("id")


def add_charprs(header_root):
    props = header_root.find(".//" + HH + "charProperties")
    by_id = {c.get("id"): c for c in props.findall(HH + "charPr")}
    nxt = max(int(k) for k in by_id) + 1

    def clone(src, bold=False, color=None, height=None):
        nonlocal nxt
        c = copy.deepcopy(by_id[src])
        c.set("id", str(nxt))
        if bold and c.find(HH + "bold") is None:
            c.find(HH + "underline").addprevious(etree.Element(HH + "bold"))
        if color:
            c.set("textColor", color)
        if height:
            c.set("height", str(height))
        props.append(c)
        nxt += 1
        return c.get("id")

    b12 = clone(C_BODY, bold=True)
    b10 = clone(C_CELL, bold=True)
    r10 = clone(C_CELL, color="#FF0000")
    sep = clone(C_CIRCLE, height=SEP_HEIGHT)
    if BODY_HEIGHT != 1200:  # 본문 크기를 바꾸면 팀이 1절에 쓴 본문도 같이 바뀐다
        for cid in (C_CIRCLE, C_BODY, C_DASH, b12):
            by_id.get(cid, next((c for c in props.findall(HH + "charPr") if c.get("id") == cid), None)).set("height", str(BODY_HEIGHT))
    props.set("itemCnt", str(len(props.findall(HH + "charPr"))))
    return b12, b10, r10, sep


# ---------------------------------------------------------------- 본문
def ptext(p):
    return "".join(t.text or "" for t in p.iter(HP + "t"))


def build_section(sec_root, md, bld, pics):
    body = sec_root.findall(HP + "p")
    texts = [ptext(p) for p in body]

    def find(pred, start=0):
        for k in range(start, len(body)):
            if pred(texts[k], body[k]):
                return k
        raise SystemExit("양식에서 찾지 못함")

    i2 = find(lambda t, p: "【서식 2】" in t)
    i_purpose = find(lambda t, p: t.startswith("○ 사업목적:"), i2)
    i3 = find(lambda t, p: "【서식 3】" in t, i_purpose)
    heads = {}
    for n in range(2, 9):
        k = find(lambda t, p, n=n: re.match(r"^\s*%d\. " % n, t) is not None, i_purpose)
        heads[n] = texts[k].strip()
    i_pick = find(lambda t, p: "아이디어 구체화 및 서비스 설계" in t, i_purpose)
    i_box = find(lambda t, p: p.find(".//" + HP + "tbl") is not None, i_pick + 1)
    i_pick_q = find(lambda t, p: "본선진출 시 가장 도움받고 싶은 분야" in t, i_purpose)
    i_box_q = find(lambda t, p: "구체적으로 도움받고 싶은 내용" in t, i_purpose)

    # 서식 1·2에 팀이 적은 옛 이름 바꾸기(서식 3 앞까지)
    title = open(MD, encoding="utf-8").readline().lstrip("# ").strip()
    renamed = 0
    for top in body[:i3]:
        for t in top.iter(HP + "t"):
            for old, new in RENAME:
                if t.text and old in t.text:
                    t.text = t.text.replace(old, new or title)
                    renamed += 1
                    p = t.getparent().getparent()
                    for ls in p.findall(HP + "linesegarray"):
                        p.remove(ls)
    print("  서식 1·2의 옛 이름 바꿈: %d곳" % renamed)

    # 1절 앞부분 (팀이 쓴 것) 고치기
    done = set()
    for top in body[i2:i_purpose]:
        for p in top.iter(HP + "p"):
            full = ptext(p)
            if full in USER_1:
                ts = list(p.iter(HP + "t"))
                ts[0].text = USER_1[full]
                for t in ts[1:]:
                    t.text = ""
                for ls in p.findall(HP + "linesegarray"):
                    p.remove(ls)
                done.add(full)
    for k in USER_1:
        if k not in done:
            print("  1절 문장이 팀 파일과 달라 그대로 둠:", k[:30])
    for p in body[i2:i_purpose]:
        if p.get("paraPrIDRef") == "72" and ptext(p).startswith("- "):
            p.set("paraPrIDRef", P_DASH)  # 글머리표와 '- '가 겹쳐 보이던 줄
            for ls in p.findall(HP + "linesegarray"):
                p.remove(ls)
        for t in p.iter(HP + "t"):
            if t.text and "재생지원센트" in t.text:
                t.text = t.text.replace("창의도시 재생지원센트", "창의도시재생지원센터").replace("재생지원센트", "재생지원센터")

    new = []
    # 1절 나머지: 사업목적부터
    s1 = md[1]
    k = next(j for j, b in enumerate(s1) if b[0] == "label" and b[1] == "사업목적")
    rest = bld.blocks(s1[k:])
    new += rest[1:]  # 앞의 빈 줄은 팀이 둔 빈 줄로 대신한다
    new.append(bld.blank())

    for n in range(2, 7):
        new += bld.heading(heads[n])
        bl = bld.blocks(md[n])
        new += bl[1:] if bl and ptext(bl[0]) == "" else bl
        new.append(bld.blank())

    # 7절
    new += bld.heading(heads[7])
    s7 = md[7]
    picks = next(b for b in s7 if b[0] == "label" and b[1].startswith("도움받고 싶은 분야"))[2]
    chosen = re.findall(r"☑\s*([^☑]+?)(?=\s*☑|$)", picks)
    chosen = [c.strip() for c in chosen]
    new.append(para(P_CIRCLE, [(C_CIRCLE, ptext(body[i_pick_q]).strip())]))
    pick = copy.deepcopy(body[i_pick])
    for tc in pick.iter(HP + "tc"):
        ts = list(tc.iter(HP + "t"))
        full = "".join(t.text or "" for t in ts)
        name = full.replace("□", "").strip()
        hit = None
        for c in chosen:
            if c == name or (name.startswith("기타") and c.startswith("기타")):
                hit = c
        if hit:
            print("  7절 선택:", hit)
            for t in ts[1:]:
                t.text = ""
            ts[0].text = "☑ " + (hit if not hit.startswith("기타") else "기타 " + hit[2:].strip())
    new.append(pick)
    new.append(para(P_CIRCLE, [(C_CIRCLE, ptext(body[i_box_q]).strip())]))
    box = copy.deepcopy(body[i_box])
    tc = next(box.iter(HP + "tc"))
    sub = tc.find(HP + "subList")
    for p in sub.findall(HP + "p"):
        sub.remove(p)
    sched = next(b for b in s7 if b[0] == "table")
    inner = para(P_CELL, [])
    r = el(HP + "run", {"charPrIDRef": C_CELL}, inner)
    r.append(bld.table(sched[1], [7600, 19400, 18600]))
    el(HP + "t", None, el(HP + "run", {"charPrIDRef": C_CELL}, inner))
    sub.append(inner)
    sub.set("vertAlign", "TOP")
    new.append(box)
    new.append(bld.blank())

    # 8절
    new += bld.heading(heads[8])
    s8 = md[8]
    j = 0
    while j < len(s8):
        b = s8[j]
        if b[0] == "label" and b[1] == "그림":
            new.append(bld.label("그림", ""))
            j += 1
            while j < len(s8) and s8[j][0] == "dash":
                cap = s8[j][1]
                num = int(re.match(r"그림 (\d)", cap).group(1))
                if num in FIGS:
                    for f in FIGS[num]:
                        new.append(pics.make(f, FIG_WIDTH[num]))
                else:
                    new.append(para(P_CELL_HEAD, [(bld.R10, "[그림 %d 넣을 자리: 팀 노션 「채움」 v2 페이지의 그림을 넣는다]" % num)]))
                new.append(para(P_CELL, inline(cap, C_CELL, bld.B10)))
                new.append(para(P_CELL, [(C_CELL, "")]))
                j += 1
            continue
        if b[0] == "label" and b[1] == "자료 기준과 출처":
            new.append(bld.blank())
            new.append(bld.label(b[1], b[2], small=True))
        else:
            new += bld.blocks([b])
        j += 1

    # 갈아 끼우기: [i_purpose, i3) 를 new 로
    for p in body[i_purpose:i3]:
        sec_root.remove(p)
    anchor = body[i3]
    for p in new:
        anchor.addprevious(p)
    return len(new)


def main(src, dst):
    zin = zipfile.ZipFile(src)
    names = [i.filename for i in zin.infolist()]
    data = {n: zin.read(n) for n in names}
    ctype = {i.filename: i.compress_type for i in zin.infolist()}

    hdr = etree.fromstring(data["Contents/header.xml"])
    b12, b10, r10, sep = add_charprs(hdr)
    p_dot = add_paraprs(hdr)
    sec = etree.fromstring(data["Contents/section0.xml"])
    tpl_pic = next(sec.iter(HP + "pic"))
    hpf = etree.fromstring(data["Contents/content.hpf"])
    OPF = "{http://www.idpf.org/2007/opf/}"
    manifest = hpf.find(OPF + "manifest")
    used = [int(m.group(1)) for it in manifest for m in [re.match(r"image(\d+)$", it.get("id") or "")] if m]
    pics = Pictures(tpl_pic, max(used or [0]))

    md = parse_md(MD)
    bld = Builder(b12, b10, r10, sep, p_dot, pics)
    n = build_section(sec, md, bld, pics)

    for zpath, path, item in pics.files:
        it = etree.SubElement(manifest, OPF + "item", {"id": item, "href": zpath, "media-type": "image/png",
                                                       "isEmbeded": "1"})
        data[zpath] = open(path, "rb").read()
        names.append(zpath)
        ctype[zpath] = zipfile.ZIP_STORED

    def ser(root):
        return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    data["Contents/header.xml"] = ser(hdr)
    data["Contents/section0.xml"] = ser(sec)
    data["Contents/content.hpf"] = ser(hpf)

    tmp = dst + ".tmp"
    with zipfile.ZipFile(tmp, "w") as zout:
        order = ["mimetype"] + [x for x in names if x != "mimetype"]
        for name in order:
            ct = zipfile.ZIP_STORED if name == "mimetype" else ctype.get(name, zipfile.ZIP_DEFLATED)
            zi = zipfile.ZipInfo(name, date_time=time.localtime()[:6])
            zout.writestr(zi, data[name], compress_type=ct)
    os.replace(tmp, dst)
    print("저장: %s (서식 2에 문단·표 %d개, 그림 %d장)" % (dst, n, len(pics.files)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
