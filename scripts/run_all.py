# -*- coding: utf-8 -*-
"""이미 모은 자료(data/)로 분석 → 시험 채점 → 시제품 자료 → 그림 → 제안서를 차례로 다시 만든다.
인증키와 인터넷은 필요 없다. 한 단계라도 실패하면 거기서 멈춘다.

사용:
  python scripts/run_all.py                 # 기본
  python scripts/run_all.py --capture       # 화면 시제품 빌드와 화면 그림까지(Node.js와 Edge 또는 Chrome 필요, 먼저 시제품/app 에서 npm install)
  python scripts/run_all.py --hwpx <팀 hwpx> <출력 hwpx>   # 마지막에 제안서를 한글 파일 서식 2에 채우고 쪽수를 어림

원자료를 새로 모으는 단계(collect_*.py, geocode_orgs.py, build_programs.py, recheck_sources.py)는
인증키나 인터넷이 필요해 여기서 돌리지 않는다. 순서는 README의 '원자료를 새로 모을 때'를 따른다.
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.stdout.reconfigure(encoding="utf-8")


def steps(argv):
    capture = ["--capture"] if "--capture" in argv else []
    out = [
        ("동네 진단 집계·그림", ["scripts/analyze_diagnosis.py"]),
        ("도서관 신청 현황", ["scripts/analyze_enrollment.py"]),
        ("AI 일지 기록 시험 채점", ["시제품/일지기록_시험/채점.py"]),
        ("월간 보고서 초안 숫자 대조", ["시제품/월간보고/월간보고_예시.py", "check"]),
        ("동네 진단 보고서", ["scripts/render_diagnosis.py"]),
        ("화면 시제품 자료" + (" + 빌드·화면 그림" if capture else ""), ["scripts/render_prototype.py"] + capture),
        ("제안서 그림 1~3", ["scripts/make_diagrams.py"]),
        ("걷는 시간별 수업 그림(후보)", ["scripts/make_walk_strip.py"]),
        ("제안서(서식 1·2) md·붙여넣기용 html", ["scripts/render_proposal.py"]),
    ]
    if "--hwpx" in argv:
        i = argv.index("--hwpx")
        src, dst = argv[i + 1], argv[i + 2]
        out += [("한글 파일 서식 2 채우기", ["scripts/render_hwpx.py", src, dst]),
                ("서식 2 쪽수 어림", ["scripts/estimate_pages.py", dst, "--pages"])]
    return out


def main():
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    plan = steps(sys.argv[1:])
    for k, (name, cmd) in enumerate(plan, 1):
        print("\n[%d/%d] %s: python %s" % (k, len(plan), name, " ".join(cmd)), flush=True)
        t = time.time()
        r = subprocess.run([sys.executable] + cmd, cwd=ROOT, env=env)
        if r.returncode != 0:
            sys.exit("실패: %s (종료 코드 %d)" % (cmd[0], r.returncode))
        print("  완료 (%.1f초)" % (time.time() - t))
    print("\n모든 단계 완료")


if __name__ == "__main__":
    main()
