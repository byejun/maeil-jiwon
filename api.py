"""행정안전부 대한민국 공공서비스(혜택) 정보 API (공공데이터포털 15113968).

인증키는 jobs/.env 의 DATA_GO_KR_KEY 를 같이 써요 (같은 공공데이터포털 계정). 키는 출력하지 않아요.
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://api.odcloud.kr/api/gov24/v3"


def load_key():
    if os.environ.get("DATA_GO_KR_KEY"):
        return os.environ["DATA_GO_KR_KEY"].strip()
    for env in (ROOT / ".env", ROOT.parent / "jobs" / ".env"):
        if env.exists():
            for line in env.read_text(encoding="utf-8").splitlines():
                if line.startswith("DATA_GO_KR_KEY=") and line.split("=", 1)[1].strip():
                    return line.split("=", 1)[1].strip()
    sys.exit("인증키(DATA_GO_KR_KEY)를 찾지 못했어요.")


def call(path, key, **params):
    key = urllib.parse.unquote(key.strip())   # Encoding 키(%2B 등)를 넣어도 동작하게
    q = urllib.parse.urlencode({"serviceKey": key, "returnType": "JSON", **params})
    req = urllib.request.Request(f"{BASE}/{path}?{q}", headers={"User-Agent": "benefits-blog/0.1"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")[:300]
            if e.code in (401, 403):
                sys.exit(f"인증 오류 {e.code}: {body}  (활용신청 직후라면 1~2시간 뒤 다시)")
            if attempt == 5:
                sys.exit(f"API 오류 {e.code}: {body}")
        except OSError as e:
            if attempt == 5:
                sys.exit(f"연결 실패: {e}")
        time.sleep(5 * (attempt + 1))
