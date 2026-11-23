# -*- coding: utf-8 -*-
"""제안서 후보 그림: 센터에서 걷는 시간별로 열리는 수업(분석/fig_walk_strip.png).

입력: data/processed/program_slots.csv, 분석/stats_diagnosis.json
본문 2절 숫자(걸어서 20분 안 성인 48회 중 평일 낮 42회, 저녁 6회, 주말 0회, 7세 이하 0회)와 같은지 검사한 뒤 그린다.
(11/24 정리: 옛 make_easy_charts.py에서 이 그림만 남김. 요약본용 그림 두 장은 _보관/으로 옮김)
"""
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import OUT  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False
SURFACE, INK, INK2, BLUE, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#2a78d6", "#e4e3df"


def walk_strip(out_path):
    """가로 = 센터에서 걷는 시간(분), 세로 = 수업 종류. 기관 하나가 점 하나이고 점 크기는 주간 수업 수.
    본문 2절 숫자(20분 안 성인 48회 중 평일 낮 42회, 저녁 6회, 주말 0회, 7세 이하 0회)와 같은지 검사한다."""
    import pandas as pd
    from util import ROOT
    s = pd.read_csv(os.path.join(ROOT, "data", "processed", "program_slots.csv"), encoding="utf-8-sig")
    s = s[(s["종류"] == "강좌") & s["걸어서_분"].notna() & (s["걸어서_분"] <= 30)]
    adult = s["대상군"].isin(["성인(대상 명시)", "대상 미기재(성인으로 가정)"])
    kid = s["대상군"].isin(["유아만(7세 이하)", "유아·초등 함께"])
    weekend = s["시간대"].isin(["토요일", "일요일"])
    evening = s["시간대"] == "평일 저녁(18시 이후)"
    rows = [("평일 낮 성인", adult & ~weekend & ~evening), ("평일 저녁 성인", adult & evening),
            ("주말 성인", adult & weekend), ("7세 이하 참여", kid)]
    d = json.load(open(os.path.join(OUT, "stats_diagnosis.json"), encoding="utf-8"))
    a = d["걸어서 20분"]["성인으로 본 수업"]
    in20 = s["걸어서_분"] <= 20
    assert int((adult & in20).sum()) == a["칸 수"] and int((adult & ~weekend & ~evening & in20).sum()) == a["평일 18시 전"]
    assert int((adult & evening & in20).sum()) == a["평일 저녁"] and int((adult & weekend & in20).sum()) == 0 and int((kid & in20).sum()) == 0
    fig, ax = plt.subplots(figsize=(8.0, 3.3), facecolor=SURFACE)
    ax.set_facecolor(SURFACE)
    ax.axvspan(0, 20, color="#eef3fc", zorder=0)
    ax.axvline(20, color=BLUE, lw=1.2, ls="--", zorder=1)
    ax.text(10, 3.62, "걸어서 20분 안", ha="center", va="center", fontsize=11, color=BLUE, fontweight="bold")
    for k, (name, mask) in enumerate(rows):
        y = len(rows) - 1 - k
        g = s[mask].groupby("기관").agg(n=("강좌명", "size"), m=("걸어서_분", "first"))
        ax.scatter(g["m"], [y] * len(g), s=g["n"] * 28 + 20, color=BLUE, alpha=0.75, edgecolor="white", lw=0.8, zorder=3)
        tot20 = int((mask & in20).sum())
        ax.text(30.6, y, "20분 안 %d회" % tot20, va="center", ha="left", fontsize=10.5, color=INK if tot20 else "#c0504d", fontweight="bold")
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=11.5, color=INK)
    ax.set_xlim(0, 30)
    ax.set_ylim(-0.6, 3.9)
    ax.set_xticks([0, 5, 10, 15, 20, 25, 30])
    ax.set_xticklabels(["0", "5", "10", "15", "20", "25", "30분"], fontsize=10, color=INK2)
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="y", color=GRID, lw=0.6, zorder=0)
    fig.text(0.01, 0.01, "점 하나 = 기관 하나, 점 크기 = 주간 수업 수. 걷는 시간은 카카오맵 도보 경로(최단), 시속 4km. 자료: 대구 서구청 통합예약, 서구통합도서관(2026년 4분기)",
             fontsize=7.8, color=INK2)
    fig.subplots_adjust(left=0.17, right=0.86, top=0.97, bottom=0.2)
    fig.savefig(out_path, dpi=250, facecolor=SURFACE)
    plt.close(fig)
    print("저장:", os.path.relpath(out_path, os.path.dirname(OUT)))


if __name__ == "__main__":
    walk_strip(os.path.join(OUT, "fig_walk_strip.png"))
