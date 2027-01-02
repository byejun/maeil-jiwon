"""매주 주제별 글 게시 준비 (예약 작업이 먼저 실행).

1. GitHub에서 최신 코드 받기
2. 이 PC에서 혜택 전체를 새로 받아 data 브랜치에 올리기 (검색 페이지 데이터도 함께 새로워져요)
3. 순서표(ROTATION)에서 아직 안 올린 다음 주제로 글 만들기 → site/posts/ 에 올리고 배포 기다리기
4. 마지막 줄에 결과 JSON 출력 (예약 작업이 읽어서 블로거에 게시)

    python prepare_weekly.py                 # 준비
    python prepare_weekly.py --mark SLUG URL # 게시 확인 뒤 기록
"""
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import build_topic

ROOT = Path(__file__).resolve().parent
GIT = r"C:\Program Files\Git\cmd\git.exe"
PAGES = "https://byejun.github.io/maeil-jiwon/posts/"
LOG = ROOT / "posted_topics.json"
KST = timezone(timedelta(hours=9))
os.environ["GCM_INTERACTIVE"] = "never"
os.environ["PYTHONIOENCODING"] = "utf-8"


def run(*cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(f"$ {' '.join(str(c) for c in cmd[-3:])}\n{r.stdout[-1200:]}{r.stderr[-600:]}", flush=True)
    return r.returncode


def result(**kw):
    print("RESULT " + json.dumps(kw, ensure_ascii=False))
    sys.exit(0 if kw.get("ok") else 1)


def load_log():
    return json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []


def mark(slug, url):
    log = load_log()
    log.append({"slug": slug, "url": url, "date": datetime.now(KST).strftime("%Y-%m-%d")})
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    run(GIT, "add", "posted_topics.json")
    run(GIT, "commit", "-q", "-m", f"주제 글 게시 기록: {slug}")
    run(GIT, "pull", "-q", "--rebase", "origin", "main")
    run(GIT, "push", "-q", "origin", "main")
    print("기록 완료")


def next_topics():
    """이번 회차에 아직 안 올린 주제를 순서대로. 한 바퀴 다 돌았으면 새 회차."""
    done = [e["slug"] for e in load_log()]
    rot = build_topic.ROTATION
    cycle_done = set(done[-(len(done) % len(rot)):]) if len(done) % len(rot) else set()
    return [s for s in rot if s not in cycle_done]


def main():
    run(GIT, "pull", "-q", "--rebase", "origin", "main")
    ps = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ROOT / "push_data.ps1")]
    if run(*ps) != 0 or not (ROOT / "site/data/index.json").exists():
        result(ok=False, reason="혜택 수집 실패(공공데이터포털 접속 문제)")
    updated = json.loads((ROOT / "site/data/index.json").read_text(encoding="utf-8"))["updated"]
    if not updated.startswith(datetime.now(KST).strftime("%Y-%m-%d")):
        result(ok=False, reason=f"오늘 데이터가 아니에요({updated})")

    slug = None
    for s in next_topics():
        if build_topic.main(s) >= build_topic.MIN_ITEMS:
            slug = s
            break
        print(f"{s}: 혜택이 {build_topic.MIN_ITEMS}개 미만이라 건너뛰어요", flush=True)
    if not slug:
        result(ok=True, skip=True, reason="올릴 수 있는 주제가 없어요")

    meta = json.loads((ROOT / f"out/topic_{slug}.json").read_text(encoding="utf-8"))
    body = (ROOT / f"out/topic_{slug}.html").read_text(encoding="utf-8")
    posts = ROOT / "site/posts"
    posts.mkdir(exist_ok=True)
    shutil.copy(ROOT / f"out/topic_{slug}.html", posts / f"topic_{slug}.txt")
    run(GIT, "add", "-A", "site/posts")
    run(GIT, "commit", "-q", "-m", f"주제 글 준비: {slug}")
    if run(GIT, "push", "-q", "origin", "main") != 0:
        result(ok=False, reason="GitHub 올리기 실패")

    url = f"{PAGES}topic_{urllib.parse.quote(slug)}.txt"  # 한글 주제명은 인코딩해야 urlopen이 돼요
    for _ in range(48):  # 배포 기다리기 (최대 약 12분)
        try:
            with urllib.request.urlopen(f"{url}?t={time.time()}", timeout=20) as r:
                if r.read().decode("utf-8") == body:
                    result(ok=True, skip=False, slug=slug, title=meta["title"], labels=meta["labels"],
                           count=meta["count"], body_url=url, body_len=len(body))
        except OSError:
            pass
        time.sleep(15)
    result(ok=False, reason="본문 배포가 12분 안에 끝나지 않았어요")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--mark":
        mark(sys.argv[2], sys.argv[3])
    else:
        main()
