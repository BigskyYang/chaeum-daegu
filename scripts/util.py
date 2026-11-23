# -*- coding: utf-8 -*-
"""공통 도구: 폴더 위치, 인증키 읽기, API 호출.

인증키는 .env 파일에서만 읽고 화면이나 파일에 적지 않는다.
키 이름은 .env.example 에 있다. 원자료를 새로 모을 때만 필요하다(이미 모은 자료로 다시 만들 때는 필요 없음).
- 공공데이터포털 키: DATA_GO_KR_SERVICE_KEY (평생학습포털 강좌·기관)
- SGIS 키: SGIS_CONSUMER_KEY, SGIS_CONSUMER_SECRET (인구, 주소 → 좌표)
- 카카오 REST API 키: KAKAO_REST_API_KEY (카카오맵 장소 검색과 도보 경로)
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
PROC = os.path.join(ROOT, "data", "processed")
OUT = os.path.join(ROOT, "분석")
UA = {"User-Agent": "research-script/0.1"}
ENV_FILES = [os.path.join(ROOT, ".env")]

# 평리들마을 커뮤니티센터 (대구 서구 통학로40길 8)
CENTER_ADDR = "대구광역시 서구 통학로40길 8"


def env():
    out = {}
    for p in ENV_FILES:
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8"):
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                v = v.strip().strip('"').strip("'")
                if v and k.strip() not in out:
                    out[k.strip()] = v
    return out


def _scrub(text, secrets):
    for s in secrets:
        if s:
            text = text.replace(s, "<키>").replace(urllib.parse.quote(s, safe=""), "<키>")
    return text


def get(url, params, secrets=(), timeout=40, tries=3):
    """GET 요청. 실패하면 잠깐 쉬고 다시 시도한다. 오류 문구에서 인증키는 지운다."""
    q = urllib.parse.urlencode(params)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url + "?" + q, headers=UA)
            return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            last = "HTTP %d %s" % (e.code, _scrub(e.read().decode("utf-8", "replace")[:200], secrets))
        except Exception as e:
            last = "%s %s" % (type(e).__name__, _scrub(str(e)[:200], secrets))
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(last)


def data_go_kr(url, params):
    """공공데이터포털 API. 키가 인코딩된 형태로 저장돼 있을 수 있어 두 형태를 차례로 시도한다."""
    key = env()["DATA_GO_KR_SERVICE_KEY"]
    last = None
    for k in (key, urllib.parse.unquote(key)):
        try:
            raw = get(url, dict(params, serviceKey=k), secrets=(key, k))
            if "SERVICE_KEY_IS_NOT_REGISTERED" not in raw:
                return raw
            last = "등록되지 않은 서비스키"
        except RuntimeError as e:
            last = str(e)
    raise RuntimeError(last)


_token = {"v": None, "t": 0}


def sgis_token():
    if _token["v"] and time.time() - _token["t"] < 3 * 3600:
        return _token["v"]
    e = env()
    raw = get("https://sgisapi.kostat.go.kr/OpenAPI3/auth/authentication.json",
              {"consumer_key": e["SGIS_CONSUMER_KEY"], "consumer_secret": e["SGIS_CONSUMER_SECRET"]},
              secrets=(e["SGIS_CONSUMER_KEY"], e["SGIS_CONSUMER_SECRET"]))
    _token["v"] = json.loads(raw)["result"]["accessToken"]
    _token["t"] = time.time()
    return _token["v"]


def sgis(path, params):
    """SGIS OpenAPI 호출. 결과 JSON을 돌려준다."""
    tok = sgis_token()
    raw = get("https://sgisapi.kostat.go.kr/OpenAPI3/" + path, dict(params, accessToken=tok), secrets=(tok,))
    return json.loads(raw)


def kakao(url, params):
    """카카오 REST API(카카오맵 장소 검색·도보 경로) 호출. 결과 JSON을 돌려준다. 오류 문구에서 키는 지운다."""
    key = env().get("KAKAO_REST_API_KEY")
    if not key:
        raise RuntimeError(".env 에 KAKAO_REST_API_KEY 가 없다")
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers=dict(UA, Authorization="KakaoAK " + key))
    last = None
    for i in range(3):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = "HTTP %d %s" % (e.code, _scrub(e.read().decode("utf-8", "replace")[:300], (key,)))
            if e.code in (400, 401, 403):
                break
        except Exception as e:
            last = "%s %s" % (type(e).__name__, _scrub(str(e)[:200], (key,)))
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(last)


def ensure_dirs():
    for d in (RAW, PROC, OUT):
        os.makedirs(d, exist_ok=True)
