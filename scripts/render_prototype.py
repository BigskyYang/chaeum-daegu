# -*- coding: utf-8 -*-
"""「채움」 화면 시제품(React)의 자료를 만들고, 빌드하고, 화면을 그림으로 찍는다.

시제품은 시제품/app (React + Vite + TypeScript)에 있다. **실제 AI, 기관 전송, 예약 시스템은 연결하지 않았다.**
이 스크립트가 하는 일
  1) 조사 자료(분석/stats_*.json, data/processed/venues.csv)와 한 달 예시 기록(시제품/월간보고/월간보고_예시_기록.csv)에서
     화면에 쓰는 숫자를 뽑아 시제품/app/src/data.json 을 만든다. 화면의 숫자는 손으로 고치지 않는다.
  2) --build: React를 빌드해 한 파일짜리 시제품/화면_시제품.html 을 만든다 (Node.js 필요. 처음에는 시제품/app 에서 npm install).
  3) --capture: 빌드한 뒤 Edge(없으면 Chrome)로 화면을 찍어 시제품/화면/*.png 에 저장한다.
사용: python scripts/render_prototype.py [--build] [--capture]
"""
import csv
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import OUT, PROC, ROOT  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
PROTO = os.path.join(ROOT, "시제품")
MONTHLY = os.path.join(PROTO, "월간보고")  # 월간 보고서 예시(기록·집계·초안·대조)
APP = os.path.join(PROTO, "app")
HTML = os.path.join(PROTO, "화면_시제품.html")
SHOTS = os.path.join(PROTO, "화면")
BROWSERS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
# 제안서의 그림 4 (파일 이름, 화면 상태, 창 너비, 창 높이). 위는 휴대폰에서 묻고 답하는 장면(문자 → 질문 → 기록), 가운데는 사업별 집계, 아래는 서식을 골라 초안을 확인하는 장면이다.
# 파일 이름은 제안서 스크립트(render_proposal.py, render_hwpx.py)가 쓰고 있어 그대로 둔다. 여러 화면의 부품을 한 판에 늘어놓고 아래쪽 빈 여백을 잘라 낸다(너비 1200).
# 창을 너무 높게 잡으면 머리 없는 브라우저가 그림을 저장하지 못해, 판마다 넉넉한 높이를 따로 정했다. 둘을 이은 것이 '화면_주요장면.png'다.
BOARD_SHOTS = [("화면_주요장면_위(묻기·기록·집계).png", "board&rows=top", 1232, 1600), ("화면_주요장면_가운데(사업별집계).png", "board&rows=middle", 1232, 1000),
               ("화면_주요장면_아래(보고서초안).png", "board&rows=bottom", 1232, 1800)]
BOARD_ALL = "화면_주요장면.png"
# 화면 전체 (파일 이름, 화면 상태). 서류 일은 PC에서 하므로 PC 창 크기(1440×960) 그대로 찍는다.
SCREEN_SHOTS = [("화면1_오늘기록_질문.png", "ask"), ("화면2_오늘기록_확인.png", "confirm"), ("화면3_월간보고.png", "month"), ("화면4_보고서초안확인.png", "report"),
                ("화면5_빈시간활용.png", "planner"), ("화면6_협의요청.png", "request"), ("화면7_단체예약.png", "booking")]
SCREEN = (1440, 960)
# 묻고 답하는 일은 휴대폰에서 한다. 같은 화면을 휴대폰 크기(390×844)로도 찍는다.
PHONE_SHOTS = [("휴대폰1_질문.png", "ask"), ("휴대폰2_확인.png", "confirm"), ("휴대폰3_사업별집계.png", "month")]
PHONE = (390, 844)
FORMS = os.path.join(PROTO, "서식별초안")  # 서식을 고르면 나오는 초안(서식_목록.json과 초안 글)


def load(*parts):
    return json.load(open(os.path.join(*parts), encoding="utf-8"))


def build_evidence():
    d, en = load(OUT, "stats_diagnosis.json"), load(OUT, "stats_enrollment.json")
    # 기관까지 걸어서 가는 거리(m). 범위는 반올림하지 않은 거리로 판정한다(걸어서 30분 = 2,000m)
    dist = {r["기관"]: float(r["보행거리_m"]) for r in csv.DictReader(open(os.path.join(PROC, "venues.csv"), encoding="utf-8-sig")) if r["보행거리_m"]}
    minutes = lambda k: round(dist[k] / (4000 / 60.0))

    def within30(rows):
        """걸어서 30분 안에 있는 도서관들의 강좌를 합친 신청 현황"""
        near = [r for r in rows if dist[r["기관"]] <= 30 * 4000 / 60.0]
        libs = sorted({r["기관"] for r in near}, key=lambda k: dist[k])
        return {"도서관수": len(libs), "강좌수": len(near), "신청": sum(r["신청"] for r in near), "정원": sum(r["정원"] for r in near), "대기자": sum(r["대기자"] for r in near),
                "찬강좌수": sum(1 for r in near if r["신청"] >= r["정원"]),
                "목록": [{"도서관": k, "걸어서분": minutes(k), "강좌수": sum(1 for r in near if r["기관"] == k), "신청": sum(r["신청"] for r in near if r["기관"] == k),
                        "정원": sum(r["정원"] for r in near if r["기관"] == k), "대기자": sum(r["대기자"] for r in near if r["기관"] == k)} for k in libs]}
    w20, e1 = d["걸어서 20분"], d["걸어서 20분 성인 평일 저녁 수업을 여는 기관"]
    tod, wk = d["걸어서 가장 가까운 7세 이하 참여 가능 강좌"], d["걸어서 가장 가까운 성인 주말 강좌"]
    et, ew = en["7세 이하가 참여할 수 있는 강좌"], en["성인"]["주말"]
    # 걸어서 가장 가까운 곳의 신청 현황(도서관만 신청 인원이 공개돼 있다)
    kid = [r for r in en["7세 이하가 참여할 수 있는 강좌 목록"] if r["기관"] == tod["기관"]]
    k30, w30 = within30(en["7세 이하가 참여할 수 있는 강좌 목록"]), within30(en["성인 주말 강좌 목록"])
    ev = {
        "조회일": d["조회일"], "걸어서20분_기관수": w20["기관 수"],
        "유아": {"가까운곳": tod["기관"], "걸어서분": tod["걸어서_분"], "강좌수": len(kid), "신청": sum(r["신청"] for r in kid), "정원": sum(r["정원"] for r in kid),
               "대기자": sum(r["대기자"] for r in kid), "전체강좌수": et["강좌 수"], "전체신청률": et["신청률"], "삼십분": k30},
        "주말성인": {"가까운곳": wk["기관"] + (" 주민자치센터" if wk["기관"].endswith("동") else ""), "걸어서분": wk["걸어서_분"], "전체강좌수": ew["강좌 수"], "전체신청률": ew["신청률"], "삼십분": w30},
        "저녁": {"기관": e1[0]["기관"], "걸어서분": e1[0]["걸어서_분"], "칸": e1[0]["칸"]},
    }
    # 화면 문구가 성립하는 조건. 깨지면 src/model.ts 와 Planner.tsx 의 문구를 다시 써야 하므로 멈춘다.
    assert w20["성인으로 본 수업"]["주말"] == 0 and w20["7세 이하가 참여할 수 있는 칸"] == 0 and len(e1) == 1
    assert ev["유아"]["걸어서분"] > 20 and ev["유아"]["강좌수"] > 0 and ev["유아"]["신청"] == ev["유아"]["정원"], "가장 가까운 7세 이하 강좌가 '정원이 모두 찼다'는 문구의 전제"
    assert ev["주말성인"]["걸어서분"] > 20 and all(x["걸어서분"] > 20 for x in w30["목록"])
    assert w30["도서관수"] == 2 and w30["강좌수"] == 2 and w30["찬강좌수"] == 1, "걸어서 30분 안 도서관 두 곳의 주말 성인 강좌가 '한 곳은 찼고 한 곳은 자리가 남았다'는 문구의 전제"
    assert k30["도서관수"] >= 2 and k30["신청"] <= k30["정원"]
    return ev


def build_data():
    out = os.path.join(APP, "src", "data.json")
    if os.path.exists(os.path.join(PROC, "venues.csv")):
        ev = build_evidence()
    else:
        # 조사 원자료(data/processed)는 저장소에 올리지 않는다. 없으면 추천 근거는 data.json에 있던 값을 그대로 두고 기록과 초안만 다시 만든다.
        ev = load(out)["evidence"]
        print("주의: data/processed/venues.csv 가 없어 추천 근거(evidence)는 data.json의 값을 그대로 둔다")
    with open(os.path.join(MONTHLY, "월간보고_예시_기록.csv"), encoding="utf-8-sig", newline="") as f:
        records = list(csv.DictReader(f))
    assert {"날짜", "시간", "프로그램", "구분", "단체", "예약", "상태", "참석", "확인 필요", "메모", "사업"} <= set(records[0])
    assert all(r["사업"] for r in records), "기록마다 사업 구분이 있어야 한다"
    # 보고서 초안 확인 화면에 띄우는 초안: 언어모델이 집계와 지침만 보고 쓴 것(시제품/월간보고/월간보고_예시.py check로 대조함)
    draft = open(os.path.join(MONTHLY, "월간보고_초안_예시.md"), encoding="utf-8").read()
    chk = load(MONTHLY, "월간보고_예시_대조.json")
    # 대조의 모든 항목(표 숫자와 모양, 1절 숫자, 요일, 4절)이 맞아야 하고, 대조한 파일이 지금 파일과 같아야 한다(대조 뒤에 초안이나 집계가 바뀌면 멈춘다)
    sha = lambda name: hashlib.sha256(open(os.path.join(MONTHLY, name), "rb").read()).hexdigest()
    assert chk.get("모두 맞음") is True, "초안 대조가 맞지 않는다. 월간보고_예시.py check부터 볼 것"
    assert chk.get("대조한 파일") == {n: sha(n) for n in ("월간보고_초안_예시.md", "월간보고_예시_집계.json")}, "대조 뒤에 초안이나 집계가 바뀌었다. 월간보고_예시.py check를 다시 할 것"
    # 서식을 고르면 나오는 초안. 언어모델이 같은 집계로 실제 서식의 활동 칸을 채운 것이다(시제품/서식별초안/읽어보기.md).
    # 숫자는 화면이 뜰 때 코드가 집계와 대조하고, 처음 기록으로 어긋남이 없는지는 app/src/forms.test.ts가 검사한다.
    forms = []
    for f in load(FORMS, "서식_목록.json"):
        text = open(os.path.join(FORMS, f["파일"]), encoding="utf-8").read().replace("\r\n", "\n")
        assert f["대상 사업"] == "전체 사업" or any(r["사업"] == f["대상 사업"] for r in records), "서식의 대상 사업이 기록에 없다: " + f["대상 사업"]
        forms.append({"id": f["id"], "name": f["이름"], "to": f["받는 곳"], "project": f["대상 사업"], "basis": f["근거 서식"], "draft": text})
    json.dump({"evidence": ev, "records": records, "report": {"month": "2026-10", "draft": draft, "forms": forms}}, open(out, "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
    print("저장: %s (예시 기록 %d줄, 보고서 초안 %d자, 서식별 초안 %d종)" % (os.path.relpath(out, ROOT), len(records), len(draft), len(forms)))
    return ev


def npm(*args):
    subprocess.run(["npm.cmd" if os.name == "nt" else "npm", *args], cwd=APP, check=True)


def build():
    assert os.path.isdir(os.path.join(APP, "node_modules")), "먼저 시제품/app 에서 npm install 을 실행할 것"
    npm("run", "build:single")
    print("저장: %s (%d KB, 한 파일)" % (os.path.relpath(HTML, ROOT), os.path.getsize(HTML) // 1024))


def screenshot(browser, url, out_png, width, height):
    """머리 없는 브라우저로 한 장 찍는다.
    Edge가 새 버전으로 업데이트된 뒤 재시작 전이면 아무 오류 없이 그림을 저장하지 않고 끝난다. 그러면 다음 브라우저(Chrome)로 찍는다."""
    if os.path.exists(out_png):
        os.remove(out_png)
    for browser in [browser] + [b for b in BROWSERS if b != browser and os.path.exists(b)]:
        prof = tempfile.mkdtemp(prefix="chaeum_shot_")
        try:
            subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--user-data-dir=" + prof,
                            "--force-device-scale-factor=2", "--window-size=%d,%d" % (width, height), "--virtual-time-budget=4000",
                            "--screenshot=" + out_png, url],
                           check=True, timeout=180, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        finally:
            shutil.rmtree(prof, ignore_errors=True)
        if os.path.exists(out_png):
            return
    raise RuntimeError("그림을 저장하지 못했다: " + out_png)


def shoot(browser, query, out_png, width, height=4600):
    """머리 없는 브라우저로 화면을 찍고 아래쪽 빈 여백을 잘라 낸다."""
    from PIL import Image, ImageChops
    screenshot(browser, pathlib.Path(HTML).as_uri() + "?" + query, out_png, width, height)
    im = Image.open(out_png).convert("RGB")
    bg = im.getpixel((2, im.size[1] - 2))
    box = ImageChops.difference(im, Image.new("RGB", im.size, bg)).getbbox()
    assert box and box[3] < im.size[1] - 4, "화면이 창 높이를 넘었다. 창 높이를 키울 것"
    im.crop((0, 0, min(im.size[0], box[2] + 28), min(im.size[1], box[3] + 28))).save(out_png)
    print("저장: %s %s" % (os.path.relpath(out_png, ROOT), Image.open(out_png).size))


def capture():
    from PIL import Image
    browser = next((p for p in BROWSERS if os.path.exists(p)), None)
    assert browser, "Edge나 Chrome을 찾지 못했다"
    os.makedirs(SHOTS, exist_ok=True)
    for name, shot, width, height in BOARD_SHOTS:
        out = os.path.join(SHOTS, name)
        shoot(browser, "shot=" + shot, out, width, height)
    # 위아래 두 판을 이어 한 장으로
    parts = [Image.open(os.path.join(SHOTS, b[0])).convert("RGB") for b in BOARD_SHOTS]
    allim = Image.new("RGB", (max(p.size[0] for p in parts), sum(p.size[1] for p in parts) - 32 * (len(parts) - 1)), "white")
    y = 0
    for p in parts:
        allim.paste(p, (0, y))
        y += p.size[1] - 32
    allim.save(os.path.join(SHOTS, BOARD_ALL))
    print("저장: %s %s" % (os.path.relpath(os.path.join(SHOTS, BOARD_ALL), ROOT), allim.size))
    for name, shot in SCREEN_SHOTS:
        out = os.path.join(SHOTS, name)
        screenshot(browser, pathlib.Path(HTML).as_uri() + "?shot=" + shot, out, *SCREEN)
        print("저장: %s %s" % (os.path.relpath(out, ROOT), Image.open(out).size))
    # 머리 없는 브라우저는 창을 500px보다 좁히지 못한다. 휴대폰 너비의 틀(iframe) 안에 화면을 띄워 찍고 그 부분만 잘라 낸다(배율 2)
    wrap = os.path.join(tempfile.mkdtemp(prefix="chaeum_phone_"), "phone.html")
    for name, shot in PHONE_SHOTS:
        out = os.path.join(SHOTS, name)
        with open(wrap, "w", encoding="utf-8") as f:
            f.write('<!doctype html><meta charset="utf-8"><body style="margin:0;background:#fff"><iframe src="%s?shot=%s" style="border:0;display:block;width:%dpx;height:%dpx"></iframe>'
                    % (pathlib.Path(HTML).as_uri(), shot, PHONE[0], PHONE[1]))
        screenshot(browser, pathlib.Path(wrap).as_uri(), out, 600, PHONE[1])
        Image.open(out).convert("RGB").crop((0, 0, PHONE[0] * 2, PHONE[1] * 2)).save(out)
        print("저장: %s %s" % (os.path.relpath(out, ROOT), Image.open(out).size))
    shutil.rmtree(os.path.dirname(wrap), ignore_errors=True)


if __name__ == "__main__":
    print(json.dumps(build_data(), ensure_ascii=False))
    if "--build" in sys.argv or "--capture" in sys.argv:
        build()
    if "--capture" in sys.argv:
        capture()
