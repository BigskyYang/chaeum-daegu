"""제안서 그림 1(채움의 네 단계)과 그림 3(서식별 초안 화면의 윗부분)을 만든다.

2026-11-27: 팀원의 고도화안에 맞춰 그림 1을 새로 그렸다(서식 읽기 → 먼저 묻기 → 서식별 초안 → 확인·제출).
  - 11/23의 '악순환과 선순환' 그림(fig_cycle.png)은 제안서에서 뺐다.
  - 그림 2(휴대폰 세 장)는 화면 시제품에서 찍은 시제품/화면/화면_주요장면_위(묻기·기록·집계).png 를 그대로 쓴다.
  - 그림 3은 시제품/화면/화면_주요장면_아래(보고서초안).png 가 세로로 길어(폭 16cm에 약 16cm) 윗부분만 잘라 쓴다.
HTML을 만들어 머리 없는 Edge로 찍는다(render_prototype.py 의 screenshot 재사용).
한글 문서에 16cm 폭으로 넣었을 때 본문 글자가 약 9pt가 되도록 캔버스 폭을 1000px로 둔다.

출력: 분석/fig_structure.png (그림 1), 분석/fig_draft_screen.png (그림 3), 분석/fig_timetable_20min.png (동네 진단 보고서용)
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
.row { display: flex; align-items: stretch; gap: 0; }
.box { flex: 1; min-width: 0; border: 1.5px solid #bbb; border-radius: 9px; padding: 9px 6px; text-align: center; background: #fff; font-size: 17px; line-height: 1.35; letter-spacing: -0.6px; }
.box b { display: block; font-size: 18.5px; color: #111; }
.box i { display: block; font-style: normal; font-size: 15px; color: #1f3f8f; margin-bottom: 2px; }
.box span { color: #555; }
.hl { border: 2.5px solid #4a6fc7; background: #eef3fc; }
.hl b { color: #1f3f8f; }
.arr { width: 26px; display: flex; align-items: center; justify-content: center; color: #888; font-size: 20px; font-weight: 700; }
.loop { font-size: 15.5px; color: #555; text-align: center; margin-top: 8px; letter-spacing: -0.4px; }
.tag { display: inline-block; font-size: 13.5px; font-weight: 700; border-radius: 5px; padding: 1px 6px; margin: 4px 1px 0; color: #fff; }
.ai { background: #4a6fc7; } .code { background: #7f7f7f; } .man { background: #d07a1a; }
.lane { display: flex; gap: 0; align-items: stretch; }
.lane .cell { flex: 1; border: 1.5px dashed #bbb; border-radius: 9px; padding: 8px 12px; font-size: 16px; line-height: 1.45; letter-spacing: -0.5px; }
.lane .cell.wide { flex: 1.5; }
.lane .cell h4 { font-size: 16.5px; margin-bottom: 3px; }
.chip { display: inline-block; border: 1.5px solid #4a6fc7; color: #1f3f8f; border-radius: 12px; padding: 0 8px; margin: 2px 2px 0 0; font-size: 15px; background: #eef3fc; }
.legend { font-size: 14px; color: #555; margin-top: 8px; }
""" % W


def page(body):
    return "<!doctype html><html><head><meta charset='utf-8'><style>%s</style></head><body>%s</body></html>" % (CSS, body)


# (제목, 언제, 하는 일, 맡는 쪽)
STEPS = [("① 서식 읽기", "사업 시작 시 1회", "제출 서식의 칸을 추출해<br>4가지로 분류", ["ai", "man"]),
         ("② 먼저 묻기", "활동 전후, 제출 기한 전", "준비 사항을 안내하고<br>필요한 내용을 먼저 질문", ["code", "ai"]),
         ("③ 서식별 초안", "보고 시", "사업별 집계를<br>서식 형식에 맞춰 작성", ["code", "ai"]),
         ("④ 확인·제출", "보고 시", "'확인 필요' 칸만 보완해<br>파일로 제출", ["man"])]
TAGNAME = {"ai": "AI", "code": "프로그램", "man": "사람"}


def step_row():
    out = []
    for k, (head, when, sub, tags) in enumerate(STEPS):
        if k:
            out.append("<div class='arr'>→</div>")
        t = "".join("<span class='tag %s'>%s</span>" % (x, TAGNAME[x]) for x in tags)
        out.append("<div class='box%s'><b>%s</b><i>%s</i><span>%s</span><div>%s</div></div>" % (" hl" if tags != ["man"] else "", head, when, sub, t))
    return "<div class='row'>%s</div>" % "".join(out)


FIG_STRUCTURE = page(
    "<div class='panel' style='border-color:#4a6fc7'><h3 style='color:#1f3f8f'>채움의 네 단계</h3>"
    + step_row()
    + "<div class='loop'>↺ 축적된 기록은 총회 사업보고, 경영공시, 다음 공모 신청서의 실적 칸에 재활용</div></div>"
    "<div class='lane'>"
    "<div class='cell'><h4>평소: 활동별 기록 1건</h4>날짜 · 활동 · 방문 단체 · 진행 여부 · 참석 인원<br>"
    "<span class='chip'>자체사업</span><span class='chip'>구청 지원사업</span><span class='chip'>문화재단 지원사업</span></div>"
    "<div class='arr'>→</div>"
    "<div class='cell wide'><h4>보고 시: 기관마다 다른 서식</h4>"
    "구청 지원사업 기록 → 지방보조금 실적보고서(구청)<br>"
    "문화재단 지원사업 기록 → 성과보고서(문화재단)<br>"
    "전체 사업 기록 → 사업결과 보고서(협동조합 누리집 경영공시)</div>"
    "</div>"
    "<div class='legend'><span class='tag ai'>AI</span> 서식 분석, 예약 문장과 응답 해석, 초안 작성 &nbsp; <span class='tag code'>프로그램</span> 알림 발송, 집계, 수치 검사 &nbsp; <span class='tag man'>사람</span> 불명확한 칸 확인, 제출 결정</div>")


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
    """동네 진단 보고서용: 분석/fig_timetable.png 의 왼쪽(걸어서 20분 안) 판만 잘라 쓴다. 제목('칸 수')과 아래 주석은 빼고 캡션으로 설명한다."""
    from PIL import Image
    src = os.path.join(ROOT, "분석", "fig_timetable.png")
    out = os.path.join(ROOT, "분석", "fig_timetable_20min.png")
    im = Image.open(src)
    assert im.size == (1955, 680), "fig_timetable.png 크기가 바뀌었으니 자를 자리를 다시 볼 것"
    im.crop((0, 52, 978, 634)).save(out)
    print("저장: %s %s" % (os.path.relpath(out, ROOT), Image.open(out).size))


# 11/27 사용자 지시: 그림은 본문 폭(17cm)을 꽉 채워 크게 넣는다. 폭을 키우면 높이도 커져 10쪽을 넘으므로 화면 그림은 빈 아랫부분을 잘라 쓴다.
DRAFT_KEEP = 1400   # 그림 3에 남길 높이(px). 서식 고르기, 숫자 대조 결과, '확인 필요' 두 곳, 초안의 첫 표와 '확인 필요' 표시 줄까지 들어간다
DRAFT_FADE = 70     # 잘린 자리가 끊겨 보이지 않게 아래쪽을 흰색으로 흐리게 하는 높이(px)
DRAFT_TOP = 134     # 그림 3에서 잘라 낼 윗부분(장면 머리띠)의 높이(px)
PHONE_KEEP = 1200   # 그림 2에 남길 높이(px). 세 화면의 내용(마지막은 인원을 고르는 단추)까지. 그 아래는 빈 화면과 휴대폰 테두리
PHONE_FADE = 30


def crop_top(src, out, keep, fade, width=2396, top=0):
    """화면 그림의 윗부분(top~keep)만 남기고 아래 잘린 자리를 흰색으로 흐리게 한다."""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    assert im.size[0] == width and im.size[1] > keep, "화면 그림의 크기가 바뀌었으니 자를 자리를 다시 볼 것: %s %s" % (src, im.size)
    im = im.crop((0, top, im.size[0], keep))
    h = keep - top
    white = Image.new("RGB", im.size, (255, 255, 255))
    mask = Image.new("L", im.size, 0)
    for k in range(fade):
        mask.paste(int(255 * (k + 1) / fade), (0, h - fade + k, im.size[0], h - fade + k + 1))
    Image.composite(white, im, mask).save(out)
    print("저장: %s %s" % (os.path.relpath(out, ROOT), Image.open(out).size))


def crop_draft_screen():
    """그림 3: 서식별 초안 화면(시제품/화면/화면_주요장면_아래(보고서초안).png)의 윗부분만 잘라 쓴다."""
    # 11/27: 맨 위의 장면 머리띠('⑤ 서식을 고르면 …')는 그림 설명과 같은 말이고 시연 장면 번호라서 잘라 낸다(머리띠 아래 구분선이 134px에 있다)
    src = os.path.join(ROOT, "시제품", "화면", "화면_주요장면_아래(보고서초안).png")
    from PIL import Image
    line = Image.open(src).convert("RGB").getpixel((1200, DRAFT_TOP))
    assert line == (240, 240, 240), "초안 화면 그림의 머리띠 구분선 자리가 바뀌었다: %s" % (line,)
    crop_top(src, os.path.join(ROOT, "분석", "fig_draft_screen.png"), DRAFT_KEEP, DRAFT_FADE, top=DRAFT_TOP)


def crop_phone_screens():
    """그림 2: 모바일 화면 세 장(시제품/화면/화면_주요장면_위(묻기·기록·집계).png)에서 내용이 있는 윗부분만 잘라 쓴다."""
    crop_top(os.path.join(ROOT, "시제품", "화면", "화면_주요장면_위(묻기·기록·집계).png"), os.path.join(ROOT, "분석", "fig_phone_screens.png"), PHONE_KEEP, PHONE_FADE)


if __name__ == "__main__":
    crop_timetable()
    crop_draft_screen()
    crop_phone_screens()
    shoot(FIG_STRUCTURE, os.path.join(ROOT, "분석", "fig_structure.png"), 900)
