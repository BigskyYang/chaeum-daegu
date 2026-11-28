"""제안서 md(서식 2)를 팀이 쓰던 한글 파일(hwpx)에 옮겨 넣는다.

- 서식 2의 제목 상자와 '○ 제안명' 줄은 팀 파일의 것을 두고 이름만 md 첫 줄의 제목으로 바꾼다.
- 1절의 제안명 다음부터 8절까지는 제안서/아이디어_제안서_서식2.md 내용으로 채운다(11/27: 1절 앞부분이 바뀌어 팀이 쓴 대상지 표도 md 것으로 바꾼다).
  양식의 (예시) 줄과 ※ 작성 안내 줄은 지운다.
- 7절은 양식의 선택 표에 ☑를 표시하고, 아래 칸에 시기별 표를 넣는다.
- 그림은 md의 그림 줄이 있는 자리에 넣는다.
- 서식 1은 프로젝트명, 내용 요약, 활용 예정 AI 칸만 제안서/참가신청서_서식1_문구.md 의 글로 바꾼다. 이름·연락처 칸과 서식 3~6(서약서·동의서)은 손대지 않는다.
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
# 본문 안 그림의 너비. 11/27 사용자 지시: 그림은 가로를 꽉 채워 크게 보이게 한다 → 세 장 모두 본문 폭(48190 = 17cm)
FULL_W = 48190
IMG_WIDTH = {"fig_phone_screens.png": int(os.environ.get("FIG2_W", FULL_W)), "fig_draft_screen.png": int(os.environ.get("FIG3_W", FULL_W)),
             "fig_structure.png": int(os.environ.get("FIG1_W", FULL_W))}
MD1 = os.path.join(ROOT, "제안서", "참가신청서_서식1_문구.md")
BODY_HEIGHT = int(float(os.environ.get("BODY_PT", "12")) * 100)  # 본문 글자 크기. 양식의 기본인 12pt(11/27 오후에 11pt에서 되돌림: 심사 반영으로 분량이 줄어 쪽수에 여유가 생김)
SEP_HEIGHT = 500  # ○ 문단 사이 빈 줄은 5pt로 낮게
# 빽빽함을 조절하는 값(11/27 사용자 지적: 내용이 좁고 빡빡함). 환경 변수로 바꿔 가며 쪽수를 어림할 수 있다.
#   양식의 기본은 본문 12pt·줄 간격 150~160%다. 10쪽 제한 때문에 본문 11pt, 표 10pt로 낮췄으므로 남는 쪽수만큼 간격을 넓힌다.
CELL_HEIGHT = int(float(os.environ.get("CELL_PT", "10")) * 100)  # 표 안 글자 크기
CELL_LS = os.environ.get("CELL_LS", "140")                        # 표 안 줄 간격(%)
DASH_LEFT = int(os.environ.get("DASH_LEFT", "2000"))              # '- ' 문단의 왼쪽 여백(팀 파일은 3000 = 약 10.6mm. 글줄이 좁아 보여 2000으로 줄임)
DOT_LEFT = int(os.environ.get("DOT_LEFT", "3400"))                # '· ' 문단의 왼쪽 여백(4400에서 줄임)
SHORT_CELL = 17   # 한 줄이 이 글자 수 이하인 칸만 있는 열은 가운데 정렬
HEAD_FILL = "#F2F2F2"  # 표 머리글 줄의 바탕색(옅은 회색)
DASH_GAP = int(os.environ.get("DASH_GAP", "150"))                 # '- '·'· ' 문단 위 간격(100 = 1pt). 항목 사이를 조금 띄움
# 11/27 오후 사용자 지적(줄바꿈이 어색함, 표와 글의 좌우가 맞지 않음, 자간·줄 간격): 공공 한글에서 열어 보고 고친 값.
#   - 한글 줄 나눔: header.xml의 breakNonLatinWord="BREAK_WORD"가 낱말(어절) 단위, "KEEP_WORD"가 글자 단위다(화면에서 확인).
#     '- ' 문단과 표 안 글이 글자 단위여서 '주민조/직인', '3분/의 2'처럼 낱말 가운데서 줄이 바뀌었다 → 모두 낱말 단위로.
#   - ○ 문단만 왼쪽 정렬·150%이고 '- ' 문단은 양쪽 정렬·160%였다 → 본문은 한 가지로 맞춘다.
#   - 표 안 글은 양쪽 정렬이라 좁은 칸에서 낱말 사이가 벌어졌다 → 왼쪽 정렬.
#   - 표가 본문보다 좌우로 1mm씩 좁았다 → 본문 폭에 꼭 맞춘다.
#   - 이 컴퓨터에는 팀 양식의 글꼴(나눔바른고딕)이 없어 다른 글꼴로 보인다. 글꼴이 달라도 어색하지 않게 칸 너비에 여유를 둔다.
#   - 본문 정렬은 세 가지를 화면에서 견줘 정함: ① 양쪽 정렬+글자 단위(공고문 방식. 오른쪽 끝이 맞지만 '거/점시설'처럼 낱말 가운데서 줄이 바뀜)
#     ② 양쪽 정렬+낱말 단위(낱말 사이가 크게 벌어지는 줄이 생김) ③ 왼쪽 정렬+낱말 단위(양식의 예시 문단과 같은 설정. 간격이 고르고 오른쪽 끝은 줄마다 다름) → ③
BODY_ALIGN = os.environ.get("BODY_ALIGN", "LEFT")                 # 본문(○, '- ', '· ') 정렬: LEFT 또는 JUSTIFY
BODY_LS = os.environ.get("BODY_LS", "150")                        # 본문 줄 간격(%). 양식의 예시 문단이 150%다(팀의 '- ' 문단은 160%였음).
#   낱말 단위로 바꾸면 줄 수가 늘어 화면에서 11쪽이 되었으므로 양식의 기본값으로 맞춰 10쪽 안에 넣는다
HOST_SMALL = os.environ.get("HOST_SMALL", "1") == "1"             # 표를 담는 문단의 글자를 5pt로(표 아래의 빈 줄을 없앰)
WORD_WRAP = "BREAK_WORD"                                          # 한글 줄 나눔: 낱말(어절) 단위
BODY_WRAP = os.environ.get("BODY_WRAP", WORD_WRAP)                # 본문의 한글 줄 나눔(KEEP_WORD로 주면 글자 단위)
TABLE_W = 48190                                                   # 본문 폭(쪽 59528 - 좌우 여백 5669×2). 본문 표의 너비
TBL_BREAK = os.environ.get("TBL_BREAK", "TABLE")                  # 표가 쪽 경계에 걸릴 때: TABLE은 줄(행) 사이에서만 나눔, CELL은 칸 안의 글 가운데서도 나눔(화면에서 확인).
#   칸마다 글이 여러 줄이라 한 행이 두 쪽으로 갈라지면 읽기 어렵다 → 행 사이에서만 나눈다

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
    ("구분", "현황"): [9000, 38610],
    ("이용자", "겪는 어려움", "똑똑이 주는 것"): [11000, 19000, 17610],
    ("대구·평리들마을 여건", "해결방안에 반영한 점"): [21000, 26610],
    ("현장에서 들은 것", "제안에 반영한 것"): [24000, 23610],
    ("단계(시기)", "내용"): [11500, 36110],
    ("시점", "데이터", "출처", "활용 방법"): [6200, 16500, 14000, 10910],
    ("구분", "지금", "채움을 쓰면"): [7000, 18610, 22000],
    ("단계", "대상", "선정 이유"): [8000, 16000, 23610],
    ("대구 여건", "해결방안에 반영한 점"): [21000, 26610],
    ("보고", "근거", "기한", "서식"): [10300, 10800, 16310, 10200],
    ("이용자", "겪는 어려움", "채움이 주는 것"): [11000, 19000, 17610],
    ("분류", "뜻", "시연에서의 비율"): [10500, 28110, 9000],
    ("기존 방식·서비스", "한계", "채움의 차이"): [12500, 19610, 15500],
    ("시험", "한 일", "결과", "한계와 다음 할 일"): [5600, 11500, 17010, 13500],
    ("구분", "채움에서 받는 것", "비용"): [13500, 20110, 14000],
    # 11/27 오후: 머리글을 문어체로 바꿈(너비는 앞의 것과 같음)
    # 칸 너비 정하는 법: 표 글자 10pt 한 자가 1000, 칸 안 여백이 좌우 1020. 가운데 정렬하는 짧은 칸은 가장 긴 줄이 한 줄에 들어가게 잡는다
    #   (글꼴이 달라도 접히지 않게 7%쯤 여유). 합이 47610이 아니어도 table()이 본문 폭에 맞춰 늘린다.
    ("구분", "현재", "채움 도입 시"): [8200, 15443, 24547],  # 11/27 15:44 사용자가 한글에서 직접 맞춘 너비(셋째 칸을 넓힘)
    ("보고", "근거", "기한", "서식"): [12300, 10800, 15090, 10000],
    ("대구 여건", "해결방안에 반영한 점"): [22500, 25110],
    ("현장 의견", "제안 반영 사항"): [24000, 23610],
    ("분류", "내용", "시연에서의 비율"): [10500, 28110, 9000],
    ("분류", "내용", "분석 결과 비율"): [10500, 27110, 10000],
    ("단계", "담당", "역할"): [8600, 8200, 31390],
    ("시험", "수행 내용", "결과", "한계와 보완 계획"): [6900, 11500, 17200, 12010],
    ("시점", "데이터", "출처", "활용 방법"): [6200, 14500, 12500, 14410],
    ("구분", "제공 내용", "비용"): [12300, 19000, 16310],
    ("시기", "팀 수행 과제", "도움받고 싶은 내용"): [7600, 19400, 18600],
}

# 팀이 서식 1·2에 적은 옛 제목을 md 첫 줄의 제목으로 바꾼다(제목 상자, '○ 제안명' 줄, 서식 1의 프로젝트명 칸).
RENAME = ["채움: 도시재생 거점시설의 AI 마을사무장", "채움: 도시재생 거점시설의 AI사무장", "채움: 마을 협동조합의 활동 기록을 보고서로 바꿔 주는 AI 서류비서"]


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


NBSP = " "
GLUE = [re.compile(r"(?<=\d{4}\.) (?=\d{1,2}\.)"),            # 2026. 11.
        re.compile(r"(?<=\d{4}\. \d\.) (?=\d{1,2}\.)"),   # 2026. 1. 15.
        re.compile(r"(?<=\d{4}\. \d\d\.) (?=\d{1,2}\.)"),  # 2026. 11. 27.
        re.compile(r"(?<=\d{4}\.) (?=[상하]반기)"),             # 2027. 상반기
        re.compile(r"(?<=\d분의) (?=\d)")]                      # 3분의 2


def glue(text):
    """날짜와 분수가 줄 끝에서 갈라지지 않게 그 안의 빈칸을 묶음 빈칸으로 바꾼다."""
    for rx in GLUE:
        text = rx.sub(NBSP, text)
    return text


def para(ppr, runs=None):
    p = el(HP + "p", {"id": "0", "paraPrIDRef": ppr, "styleIDRef": "0",
                      "pageBreak": "0", "columnBreak": "0", "merged": "0"})
    runs = runs if runs is not None else [(C_BODY, "")]
    # 묶음 빈칸은 글자 모양이 바뀌는 자리를 넘어서도 찾아야 하므로 문단 전체 글에서 자리를 정한 뒤 run 별로 나눈다
    whole = glue("".join(text for _, text in runs))
    pos = 0
    for cpr, text in runs:
        text = whole[pos:pos + len(text)]
        pos += len(text)
        r = el(HP + "run", {"charPrIDRef": cpr}, p)
        t = el(HP + "t", None, r)
        if text:
            parts = text.split(NBSP)
            t.text = parts[0]
            for part in parts[1:]:
                el(HP + "nbSpace", None, t).tail = part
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
        return [para(self.P_HEAD_KEEP, [(C_HEAD, text)]), para(self.P_SEP_KEEP, [(self.SEP, "")])]

    def blank(self):
        return para(P_CIRCLE, [(self.SEP, "")])

    def label(self, title, rest, small=False):
        head = "○ " + title + (("" if title.endswith(":") else ": ") if rest else "")
        if small:
            return para(self.P_LABEL, [(C_CIRCLE, head)] + inline(rest, C_CELL, self.B10))
        if not rest:  # 제목만 있는 줄은 아래의 글·표와 같은 쪽에 둔다
            return para(self.P_LABEL_KEEP, [(C_CIRCLE, head)])
        return para(self.P_LABEL, [(C_CIRCLE, head)] + inline(rest, C_BODY, self.B12))

    def dash(self, text, mark="- "):
        return para(P_DASH, [(C_DASH, mark)] + inline(text, C_BODY, self.B12))

    def dot(self, text):
        return para(self.P_DOT, [(C_DASH, "· ")] + inline(text, C_BODY, self.B12))

    def image(self, caption, path):
        full = os.path.normpath(os.path.join(os.path.dirname(MD), path))
        width = IMG_WIDTH.get(os.path.basename(full), 16 * CM)
        pic = self.pics.make(full, width)
        pic.set("paraPrIDRef", self.P_PIC)  # 그림과 그림 설명이 다른 쪽으로 갈라지지 않게 다음 문단과 함께 둔다
        return [pic, para(self.P_CAPTION, inline(caption, C_CELL, self.B10))]

    def plain(self, text):
        return para(P_DASH, inline(text, C_BODY, self.B12))

    def cell(self, col, row, width, text, head, center=False):
        tc = el(HP + "tc", {"name": "", "header": "1" if head else "0", "hasMargin": "0", "protect": "0",
                            "editable": "0", "dirty": "0", "borderFillIDRef": self.BF_HEAD if head else BF_CELL})
        sub = el(HP + "subList", {"id": "", "textDirection": "HORIZONTAL", "lineWrap": "BREAK", "vertAlign": "CENTER",
                                  "linkListIDRef": "0", "linkListNextIDRef": "0", "textWidth": "0", "textHeight": "0",
                                  "hasTextRef": "0", "hasNumRef": "0"}, tc)
        if head:
            sub.append(para(self.P_MYCENTER, [(self.B10, text)]))
        else:
            # 칸 안의 <br>은 문단을 나눈다. '· '로 시작하는 줄은 둘째 줄부터 글머리 뒤에 맞춘다
            for line in text.split("<br>"):
                line = line.strip()
                ppr = self.P_MYCENTER if center else (self.P_CELL_DOT if line.startswith("· ") else self.P_MYCELL)
                sub.append(para(ppr, inline(line, C_CELL, self.B10) or [(C_CELL, "")]))
        el(HP + "cellAddr", {"colAddr": str(col), "rowAddr": str(row)}, tc)
        el(HP + "cellSpan", {"colSpan": "1", "rowSpan": "1"}, tc)
        el(HP + "cellSz", {"width": str(width), "height": "1800"}, tc)
        el(HP + "cellMargin", {"left": "510", "right": "510", "top": "140", "bottom": "140"}, tc)
        return tc

    def table(self, rows, widths=None, fit=True):
        key = tuple(rows[0])
        widths = list(widths or WIDTHS.get(key) or auto_widths(rows))
        assert len(widths) == len(key), "칸 너비가 맞지 않는 표: %s" % (key,)
        if fit:  # 본문 폭에 꼭 맞춘다(칸 너비의 비율은 그대로)
            k = TABLE_W / float(sum(widths))
            widths = [int(w * k) for w in widths]
            widths[-1] += TABLE_W - sum(widths)
        side = "0" if fit else "285"
        tbl = el(HP + "tbl", {"id": uid(), "zOrder": "0", "numberingType": "TABLE", "textWrap": "TOP_AND_BOTTOM",
                              "textFlow": "BOTH_SIDES", "lock": "0", "dropcapstyle": "None", "pageBreak": TBL_BREAK,
                              "repeatHeader": "1", "rowCnt": str(len(rows)), "colCnt": str(len(key)),
                              "cellSpacing": "0", "borderFillIDRef": BF_TBL, "noAdjust": "0"})
        el(HP + "sz", {"width": str(sum(widths)), "widthRelTo": "ABSOLUTE", "height": str(1800 * len(rows)),
                       "heightRelTo": "ABSOLUTE", "protect": "0"}, tbl)
        el(HP + "pos", {"treatAsChar": "0", "affectLSpacing": "0", "flowWithText": "1", "allowOverlap": "0",
                        "holdAnchorAndSO": "0", "vertRelTo": "PARA", "horzRelTo": "PARA", "vertAlign": "TOP",
                        "horzAlign": "LEFT", "vertOffset": "0", "horzOffset": "0"}, tbl)
        el(HP + "outMargin", {"left": side, "right": side, "top": "285", "bottom": "285"}, tbl)
        el(HP + "inMargin", {"left": "510", "right": "510", "top": "140", "bottom": "140"}, tbl)
        # 짧은 글만 있는 열(구분, 목표값, 비율 등)은 가운데로 맞춘다
        def short(c):
            return all(len(x.strip()) <= SHORT_CELL and not x.strip().startswith("· ") for row in rows[1:] for x in row[c].split("<br>"))
        center = [short(c) for c in range(len(key))]
        for r, row in enumerate(rows):
            assert len(row) == len(key), row
            tr = el(HP + "tr", None, tbl)
            for c, text in enumerate(row):
                tr.append(self.cell(c, r, widths[c], text, r == 0, center[c]))
        return tbl

    def table_para(self, rows, widths=None):
        # 표를 담는 문단의 글자를 작게(5pt) 해서 표 아래에 빈 줄 하나만큼의 자리가 생기지 않게 한다
        p = para(P_CIRCLE, [])
        r = el(HP + "run", {"charPrIDRef": self.SEP if HOST_SMALL else C_TBL_RUN}, p)
        r.append(self.table(rows, widths))
        r2 = el(HP + "run", {"charPrIDRef": self.SEP if HOST_SMALL else C_CIRCLE}, p)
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

    def setpair(pp, tag, value):
        # 새 단위(case) 값과 옛 단위(default, 두 배) 값을 함께 적는다
        for k, e in enumerate(pp.iter(HC + tag)):
            e.set("value", str(value * (2 if k else 1)))

    nxt = [max(int(k) for k in by_id) + 1]

    def clone(src):
        c = copy.deepcopy(by_id[src])
        c.set("id", str(nxt[0]))
        nxt[0] += 1
        props.append(c)
        return c

    def shape(pp, align=None, ls=None, wrap=WORD_WRAP):
        """정렬, 줄 간격, 한글 줄 나눔 단위를 정한다."""
        if align:
            for e in pp.iter(HH + "align"):
                e.set("horizontal", align)
        for e in pp.iter(HH + "breakSetting"):
            e.set("breakNonLatinWord", wrap)
        if ls:
            for e in pp.iter(HH + "lineSpacing"):
                e.set("value", ls)

    # '- ' 문단(팀이 1절에 쓴 모양. 서식 2에서만 쓰인다)
    dash = by_id[P_DASH]
    setm(dash, "intent", -720)
    setpair(dash, "left", DASH_LEFT)
    setpair(dash, "prev", DASH_GAP)
    shape(dash, BODY_ALIGN, BODY_LS, BODY_WRAP)
    # '· ' 셋째 단계 문단
    dot = clone(P_DASH)
    setm(dot, "intent", -650)
    setpair(dot, "left", DOT_LEFT)
    setpair(dot, "prev", DASH_GAP)
    # ○ 문단: 양식의 모양(67. 빈 줄과 표를 담는 문단에도 쓰인다)은 그대로 두고 복사해서 본문과 같은 정렬·줄 간격으로
    label = clone(P_CIRCLE)
    shape(label, BODY_ALIGN, BODY_LS, BODY_WRAP)
    # 표 안 글: 양식의 칸 모양(54·68·69)은 다른 서식의 표에도 쓰이므로 고치지 않고 복사해서 쓴다. 줄 간격은 140%(10쪽 제한)
    cell = clone(P_CELL)
    shape(cell, "LEFT", CELL_LS)
    center = clone(P_CENTER)
    shape(center, "CENTER", CELL_LS)
    cdot = clone(P_CELL)       # 표 안의 '· ' 문단: 둘째 줄부터 글머리 뒤에 맞춘다(왼쪽 여백 620, 첫 줄 -620)
    shape(cdot, "LEFT", CELL_LS)
    setpair(cdot, "left", 620)
    setpair(cdot, "intent", -620)
    caption = clone(P_CELL_HEAD)  # 그림 설명
    shape(caption, "CENTER", CELL_LS)
    def keep(pp):
        """다음 문단과 같은 쪽에 둔다(제목 줄이나 그림이 쪽 끝에 혼자 남지 않게)."""
        for e in pp.iter(HH + "breakSetting"):
            e.set("keepWithNext", "1")
        return pp

    picp = keep(clone(P_CELL_HEAD))   # 그림을 담는 문단: 그림 설명과 같은 쪽에
    label_keep = keep(clone(P_CIRCLE))  # 제목만 있는 ○ 줄: 아래의 글이나 표와 같은 쪽에
    shape(label_keep, BODY_ALIGN, BODY_LS, BODY_WRAP)
    head_keep = keep(clone(P_HEAD))   # 절 제목
    sep_keep = keep(clone(P_CIRCLE))  # 절 제목 바로 아래의 빈 줄
    props.set("itemCnt", str(len(props.findall(HH + "paraPr"))))
    return {"dot": dot.get("id"), "label": label.get("id"), "cell": cell.get("id"), "center": center.get("id"),
            "cdot": cdot.get("id"), "caption": caption.get("id"), "pic": picp.get("id"),
            "label_keep": label_keep.get("id"), "head_keep": head_keep.get("id"), "sep_keep": sep_keep.get("id")}


def add_head_fill(header_root):
    """표 머리글 칸에 쓸 테두리·바탕: 보통 칸(BF_CELL)과 테두리는 같고 바탕만 옅은 회색."""
    fills = header_root.find(".//" + HH + "borderFills")
    by_id = {b.get("id"): b for b in fills.findall(HH + "borderFill")}
    new = copy.deepcopy(by_id[BF_CELL])
    new.set("id", str(max(int(k) for k in by_id) + 1))
    for old in new.findall(HC + "fillBrush"):
        new.remove(old)
    brush = etree.SubElement(new, HC + "fillBrush")
    etree.SubElement(brush, HC + "winBrush", {"faceColor": HEAD_FILL, "hatchColor": "#FF000000", "alpha": "0"})
    fills.append(new)
    fills.set("itemCnt", str(len(fills.findall(HH + "borderFill"))))
    return new.get("id")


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
    if CELL_HEIGHT != 1000:  # 표 안 글자(굵은 글자, 빨간 글자 포함)
        for c in props.findall(HH + "charPr"):
            if c.get("id") in (C_CELL, b10, r10):
                c.set("height", str(CELL_HEIGHT))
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
    i_name = find(lambda t, p: t.startswith("○ 제안명"), i2)
    i_purpose = find(lambda t, p: t.strip() != "", i_name + 1)   # 제안명 다음의 첫 글 줄. 여기서부터 서식 3 앞까지를 md 로 갈아 끼운다
    i3 = find(lambda t, p: "【서식 3】" in t, i_purpose)
    heads = {}
    for n in range(2, 9):
        k = find(lambda t, p, n=n: re.match(r"^\s*%d\. " % n, t) is not None, i_purpose)
        heads[n] = texts[k].strip()
    i_pick = find(lambda t, p: "아이디어 구체화 및 서비스 설계" in t, i_purpose)
    i_box = find(lambda t, p: p.find(".//" + HP + "tbl") is not None, i_pick + 1)
    i_pick_q = find(lambda t, p: "본선진출 시 가장 도움받고 싶은 분야" in t, i_purpose)
    i_box_q = find(lambda t, p: "구체적으로 도움받고 싶은 내용" in t, i_purpose)

    # 서식 1·2에 팀이 적은 옛 제목 바꾸기(서식 3 앞까지)
    title = open(MD, encoding="utf-8").readline().lstrip("# ").strip()
    renamed = 0
    for top in body[:i3]:
        for t in top.iter(HP + "t"):
            for old in RENAME:
                if t.text and old in t.text:
                    t.text = t.text.replace(old, title)
                    renamed += 1
                    p = t.getparent().getparent()
                    for ls in p.findall(HP + "linesegarray"):
                        p.remove(ls)
    print("  서식 1·2의 옛 제목 바꿈: %d곳" % renamed)

    # 서식 1의 '프로젝트 내용 요약'과 '활용 예정 AI' 칸: ∘ 로 시작하는 문단 수가 서식 1 문구의 줄 수와 같은 칸만 바꾼다(이름·연락처 칸은 읽지도 고치지도 않는다)
    s1_lines, key = {}, None
    for ln in open(MD1, encoding="utf-8").read().splitlines():
        if ln.startswith("## "):
            key = ln[3:].strip()
        elif ln.startswith("- ") and key:
            s1_lines.setdefault(key, []).append(ln[2:].strip())
    wanted = [s1_lines["프로젝트 내용 요약"], s1_lines["활용 예정 AI"]]
    filled = 0
    for top in body[:i2]:
        for tc in top.iter(HP + "tc"):
            ps = tc.find(HP + "subList").findall(HP + "p")
            if not ps or not all(ptext(p).startswith("∘") for p in ps):
                continue
            lines = next((w for w in wanted if len(w) == len(ps)), None)
            if lines is None:
                print("  서식 1의 ∘ 칸 하나는 문단 수가 달라 그대로 둠(문단 %d개)" % len(ps))
                continue
            wanted.remove(lines)
            for p, line in zip(ps, lines):
                ts = list(p.iter(HP + "t"))
                ts[0].text = "∘ " + line
                for t in ts[1:]:
                    t.text = ""
                for ls in p.findall(HP + "linesegarray"):
                    p.remove(ls)
            filled += 1
    print("  서식 1의 요약·활용 예정 AI 칸 바꿈: %d칸" % filled)

    new = []
    # 1절 나머지: 제안명 다음 줄부터
    s1 = md[1]
    k = next(j for j, b in enumerate(s1) if b[0] == "label" and b[1] == "제안명") + 1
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
    new.append(para(bld.P_LABEL_KEEP, [(C_CIRCLE, ptext(body[i_pick_q]).strip())]))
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
            # 양식의 '기타(        )' 칸은 탭 뒤 꼬리 글에 ')'가 남는다(11/28 팀 검토: '연결))') → 탭과 꼬리 글까지 지움
            for t in ts:
                for ch in list(t):
                    t.remove(ch)
            ts[0].text = "☑ " + (hit if not hit.startswith("기타") else "기타 " + hit[2:].strip())
    new.append(pick)
    new.append(para(bld.P_LABEL_KEEP, [(C_CIRCLE, ptext(body[i_box_q]).strip())]))
    box = copy.deepcopy(body[i_box])
    tc = next(box.iter(HP + "tc"))
    sub = tc.find(HP + "subList")
    for p in sub.findall(HP + "p"):
        sub.remove(p)
    sched = next(b for b in s7 if b[0] == "table")
    inner = para(P_CELL, [])
    r = el(HP + "run", {"charPrIDRef": C_CELL}, inner)
    r.append(bld.table(sched[1], [7600, 19400, 18600], fit=False))  # 양식의 상자 안에 넣는 표라 상자 안쪽 폭에 맞춘다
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
    pp = add_paraprs(hdr)
    p_dot, p_cell_dot = pp["dot"], pp["cdot"]
    bf_head = add_head_fill(hdr)
    # 11/28 팀 검토: 절 제목 글자 모양(양식의 장평 98·자간 -10)이 글꼴 없는 PC에서 PDF로 만들면 글자가 겹친다 → 장평 100·자간 0
    for cp in hdr.iter(HH + "charPr"):
        if cp.get("id") == C_HEAD:
            for tag, val in (("ratio", "100"), ("spacing", "0")):
                e = cp.find(HH + tag)
                for k in list(e.attrib):
                    e.set(k, val)
    sec = etree.fromstring(data["Contents/section0.xml"])
    tpl_pic = next(sec.iter(HP + "pic"))
    hpf = etree.fromstring(data["Contents/content.hpf"])
    OPF = "{http://www.idpf.org/2007/opf/}"
    manifest = hpf.find(OPF + "manifest")
    used = [int(m.group(1)) for it in manifest for m in [re.match(r"image(\d+)$", it.get("id") or "")] if m]
    pics = Pictures(tpl_pic, max(used or [0]))

    md = parse_md(MD)
    bld = Builder(b12, b10, r10, sep, p_dot, pics)
    bld.P_CELL_DOT, bld.BF_HEAD = p_cell_dot, bf_head
    bld.P_LABEL, bld.P_MYCELL, bld.P_MYCENTER, bld.P_CAPTION = pp["label"], pp["cell"], pp["center"], pp["caption"]
    bld.P_PIC, bld.P_LABEL_KEEP, bld.P_HEAD_KEEP, bld.P_SEP_KEEP = pp["pic"], pp["label_keep"], pp["head_keep"], pp["sep_keep"]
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
