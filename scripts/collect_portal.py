# -*- coding: utf-8 -*-
"""대구 평생학습포털의 강좌와 기관 목록을 모두 받는다.

출처: 공공데이터포털 「대구광역시_평생학습포털_강좌조회서비스」, 「대구광역시_평생학습포털_기관조회서비스」
출력: data/raw/portal_lectures.json, data/raw/portal_organs.json  (받은 그대로. 강사 이름·전화번호가 들어 있으므로 밖으로 내보내지 않는다)
      data/processed/lectures.csv, organs.csv  (분석용. 강사 이름과 전화번호는 뺀다)
"""
import csv
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from html import unescape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from util import PROC, RAW, data_go_kr, ensure_dirs  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
LEC = "https://apis.data.go.kr/6270000/lectureServiceV3/lectureListV3"
ORG = "https://apis.data.go.kr/6270000/organServiceV3/organListV3"
DROP = {"tch_name", "impl_info_tel", "ins_tel", "ins_fax", "ins_head_officer", "ins_officer", "ins_email"}     # 개인정보 성격의 항목은 분석용 파일에서 뺀다


def fetch_all(url, label):
    rows, page, total = [], 1, None
    while True:
        raw = data_go_kr(url, {"pageNo": str(page), "numOfRows": "100"})
        root = ET.fromstring(raw)
        code = root.findtext("header/resultCode")
        if code != "00":
            raise RuntimeError("%s 응답 코드 %s %s" % (label, code, root.findtext("header/resultMsg")))
        total = int(root.findtext("body/totalCount") or 0)
        items = root.findall("body/items/item")
        rows += [{c.tag: (c.text or "") for c in it} for it in items]
        print("%s %d쪽: 누적 %d / %d" % (label, page, len(rows), total))
        if not items or len(rows) >= total:
            break
        page += 1
    return rows


def clean_text(s):
    """HTML 태그와 개체를 지우고 공백을 정리한다(강좌 소개글)."""
    s = unescape(unescape(s or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def save_csv(path, rows):
    cols = []
    for r in rows:
        for k in r:
            if k not in cols and k not in DROP:
                cols.append(k)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    ensure_dirs()
    lec = fetch_all(LEC, "강좌")
    org = fetch_all(ORG, "기관")
    json.dump(lec, open(os.path.join(RAW, "portal_lectures.json"), "w", encoding="utf-8"), ensure_ascii=False)
    json.dump(org, open(os.path.join(RAW, "portal_organs.json"), "w", encoding="utf-8"), ensure_ascii=False)
    for r in lec:
        r["lec_abstract"] = clean_text(r.get("lec_abstract"))[:600]
    save_csv(os.path.join(PROC, "lectures.csv"), lec)
    save_csv(os.path.join(PROC, "organs.csv"), org)
    print("저장: 강좌 %d건, 기관 %d곳" % (len(lec), len(org)))
    print("강좌 항목:", sorted(lec[0].keys()))
    print("기관 항목:", sorted(org[0].keys()))


if __name__ == "__main__":
    main()
