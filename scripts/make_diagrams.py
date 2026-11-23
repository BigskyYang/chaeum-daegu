"""제안서 그림 1(악순환과 선순환)·그림 2(서비스 구조)를 그린다.

노션 v2(11/19)의 그림 1·2는 지금 본문과 어긋나는 곳(폭염 정보, 카카오톡 24시간 응대, 동네 진단 중심의 선순환)이 있어
11/23 본문(서류를 덜어 시설이 오래 이어짐, AI 마을사무장 중심)에 맞춰 새로 그린다.
HTML을 만들어 머리 없는 Edge로 찍는다(render_prototype.py 의 screenshot 재사용).
한글 문서에 16cm 폭으로 넣었을 때 본문 글자가 약 9pt가 되도록 캔버스 폭을 1000px로 둔다.

출력: 분석/fig_cycle.png (그림 1), 분석/fig_structure.png (그림 2)
"""
import os
import pathlib
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from render_prototype import BROWSERS, screenshot  # noqa: E402

W = 1000

CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body { width: %dpx; background: #fff; font-family: 'Malgun Gothic', sans-serif; color: #222; padding: 14px 16px 16px; word-break: keep-all; }
.title { font-size: 22px; font-weight: 700; margin-bottom: 12px; letter-spacing: -0.5px; }
.panel { border: 2px solid; border-radius: 12px; padding: 12px 14px 14px; margin-bottom: 12px; position: relative; }
.panel h3 { font-size: 19px; margin-bottom: 10px; letter-spacing: -0.5px; }
.bad { border-color: #c0504d; } .bad h3 { color: #a33; }
.good { border-color: #4f8a3a; } .good h3 { color: #3d6e2c; }
.row { display: flex; align-items: stretch; gap: 0; }
.box { flex: 1; min-width: 0; border: 1.5px solid #bbb; border-radius: 9px; padding: 9px 6px; text-align: center; background: #fff; font-size: 17px; line-height: 1.35; letter-spacing: -0.6px; }
.box b { display: block; font-size: 18px; color: #111; }
.box span { color: #555; }
.hl { border: 2.5px solid #4a6fc7; background: #eef3fc; }
.hl b { color: #1f3f8f; }
.arr { width: 26px; display: flex; align-items: center; justify-content: center; color: #888; font-size: 20px; font-weight: 700; }
.loop { font-size: 15.5px; color: #555; text-align: center; margin-top: 8px; letter-spacing: -0.4px; }
.loop.bad { color: #a33; } .loop.good { color: #3d6e2c; }
.tag { display: inline-block; font-size: 13.5px; font-weight: 700; border-radius: 5px; padding: 1px 6px; margin: 4px 1px 0; color: #fff; }
.ai { background: #4a6fc7; } .code { background: #7f7f7f; } .man { background: #d07a1a; }
.lane { display: flex; gap: 10px; margin-top: 10px; }
.lane .cell { flex: 1; border: 1.5px dashed #bbb; border-radius: 9px; padding: 8px 10px; font-size: 16px; line-height: 1.4; letter-spacing: -0.5px; }
.lane .cell h4 { font-size: 16.5px; margin-bottom: 3px; }
.legend { font-size: 14px; color: #555; margin-top: 8px; }
""" % W


def page(body):
    return "<!doctype html><html><head><meta charset='utf-8'><style>%s</style></head><body>%s</body></html>" % (CSS, body)


def boxes(items):
    out = []
    for k, (head, sub, hl) in enumerate(items):
        if k:
            out.append("<div class='arr'>→</div>")
        out.append("<div class='box%s'><b>%s</b><span>%s</span></div>" % (" hl" if hl else "", head, sub))
    return "<div class='row'>%s</div>" % "".join(out)


FIG1 = page(
    "<div class='title'>서류에 묶이면 시설이 비고, 서류를 덜면 시설이 이어진다</div>"
    "<div class='panel bad'><h3>지금: 운영 공백의 악순환</h3>"
    + boxes([("사업 기간 종료", "현장지원센터 철수", False),
             ("주민 몇 명이", "서류·운영을 떠안음", False),
             ("기획할 여력 없음", "프로그램이 수요와 어긋남", False),
             ("이용자·수입 감소", "운영 부담은 그대로", False),
             ("구청 예산 증가", "문 닫는 시설", False)])
    + "<div class='loop bad'>↺ 사람은 그대로인데 일만 쌓여 같은 일이 되풀이됨</div></div>"
    "<div class='panel good'><h3>똑똑 이후: 오래 이어지는 선순환</h3>"
    + boxes([("AI 운영비서", "일정·서류·규정 점검", True),
             ("운영자", "서류 대신 프로그램에 집중", False),
             ("동네 진단·빈 시간 활용", "수요에 맞는 프로그램", True),
             ("이용자·대관 증가", "운영 기록이 쌓임", False),
             ("시설이 이어짐", "사업 기간이 끝나도 운영", False)])
    + "<div class='loop good'>↺ 쌓인 기록이 다음 보고서와 다음 프로그램 제안에 다시 쓰임</div></div>")

STEPS = [("1. 묻기", "때맞춰 먼저 묻고<br>부탁받으면 되물음", ["code", "ai"]),
         ("2. 답 읽기", "누른 답·말·사진<br>(영수증·출석부)", ["ai"]),
         ("3. 기록", "일지·장부에 저장<br>합계 계산", ["code"]),
         ("4. 작성", "한글·워드 서식 초안<br>숫자 대조", ["ai", "code"]),
         ("5. 점검", "규정·보조금 기준<br>어긋남 표시", ["ai"]),
         ("6. 확인·제출", "표시된 곳만<br>보고 제출", ["man"])]
TAGNAME = {"ai": "AI", "code": "코드", "man": "사람"}


def step_row():
    out = []
    for k, (head, sub, tags) in enumerate(STEPS):
        if k:
            out.append("<div class='arr'>→</div>")
        t = "".join("<span class='tag %s'>%s</span>" % (x, TAGNAME[x]) for x in tags)
        out.append("<div class='box%s'><b>%s</b><span>%s</span><div>%s</div></div>" % (" hl" if "man" not in tags else "", head, sub, t))
    return "<div class='row'>%s</div>" % "".join(out)


FIG2 = page(
    "<div class='title'>똑똑의 핵심은 서류 한 건이 만들어지는 과정을 AI가 함께 하는 것</div>"
    "<div class='panel' style='border-color:#4a6fc7'><h3 style='color:#1f3f8f'>① AI 운영비서 (핵심)</h3>"
    + step_row()
    + "<div class='loop'>대상 서류: 활동일지·출석부, 장부·정산서, 성과보고서, 공문·안내문, 회의록 → 결과는 한글(hwpx)·워드(docx) 파일</div></div>"
    "<div class='lane'>"
    "<div class='cell'><h4>② 동네 진단 · ③ 빈 시간 활용 (보조)</h4>주변 강좌의 대상·시간대·신청 현황과 걸어서 가는 거리로 빈 시간에 맞는 프로그램 후보를 찾고, 협의 요청서를 채움</div>"
    "<div class='cell'><h4>④ 운영 대시보드 · 카카오톡 · 예약·문의 응대 (실증 확장)</h4>운영비서가 일하며 남긴 기록으로 시설별 운영 추이를 보여 주고, 카카오톡으로 문의·알림을 받음</div>"
    "</div>"
    "<div class='legend'><span class='tag ai'>AI</span> 생성형 AI·음성인식·문자 인식·문서 검색 &nbsp; <span class='tag code'>코드</span> 계산·저장·대조 &nbsp; <span class='tag man'>사람</span> 책임이 따르는 결정</div>")


def shoot(html, out_png, height):
    from PIL import Image, ImageChops
    tmp = tempfile.mkdtemp(prefix="chaeum_fig_")
    path = os.path.join(tmp, "fig.html")
    open(path, "w", encoding="utf-8").write(html)
    browser = next(b for b in BROWSERS if os.path.exists(b))
    screenshot(browser, pathlib.Path(path).as_uri(), out_png, W, height)
    im = Image.open(out_png).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    box = ImageChops.difference(im, bg).getbbox()
    im.crop((0, 0, im.size[0], min(im.size[1], box[3] + 24))).save(out_png)
    print("저장: %s %s" % (os.path.relpath(out_png, ROOT), Image.open(out_png).size))


def crop_timetable():
    """그림 3: 분석/fig_timetable.png 의 왼쪽(걸어서 20분 안) 판만 잘라 쓴다. 제목('칸 수')과 아래 주석은 빼고 캡션으로 설명한다."""
    from PIL import Image
    src = os.path.join(ROOT, "분석", "fig_timetable.png")
    out = os.path.join(ROOT, "분석", "fig_timetable_20min.png")
    im = Image.open(src)
    assert im.size == (1955, 680), "fig_timetable.png 크기가 바뀌었으니 자를 자리를 다시 볼 것"
    im.crop((0, 52, 978, 634)).save(out)
    print("저장: %s %s" % (os.path.relpath(out, ROOT), Image.open(out).size))


if __name__ == "__main__":
    crop_timetable()
    shoot(FIG1, os.path.join(ROOT, "분석", "fig_cycle.png"), 900)
    shoot(FIG2, os.path.join(ROOT, "분석", "fig_structure.png"), 900)
