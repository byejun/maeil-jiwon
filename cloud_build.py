"""클라우드(예약 작업)에서 이번 주 주제 글을 만들어요. PC 없이 data 브랜치 데이터로 만들어요.

    git fetch --depth=1 origin data && mkdir -p site/data && git archive FETCH_HEAD | tar -x -C site/data
    python cloud_build.py                 # 다음 주제 글 만들기 → 마지막 줄 RESULT JSON
    python cloud_build.py --mark SLUG URL # 게시 확인 뒤 posted_topics.json에 기록(커밋은 실행한 쪽에서)
    python cloud_build.py --detail        # 혜택 상세 글(주 3회) 만들기 → RESULT JSON
    python cloud_build.py --mark-detail ID URL  # 상세 글 게시 확인 뒤 posted_details.json에 기록
"""
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone

import build_detail
import build_topic
from prepare_weekly import LOG, load_log, next_topics

KST = timezone(timedelta(hours=9))
MAX_AGE_DAYS = 2   # 데이터가 이보다 오래되면 글을 만들지 않아요


def result(**kw):
    print("RESULT " + json.dumps(kw, ensure_ascii=False))
    sys.exit(0 if kw.get("ok") else 1)


def check_data():
    idx = build_topic.DATA / "index.json"
    if not idx.exists():
        result(ok=False, reason="site/data/index.json 없음(data 브랜치를 먼저 풀어 주세요)")
    updated = json.loads(idx.read_text(encoding="utf-8"))["updated"]
    age = datetime.now(KST) - datetime.strptime(updated[:16], "%Y-%m-%d %H:%M").replace(tzinfo=KST)
    if age > timedelta(days=MAX_AGE_DAYS):
        result(ok=False, reason=f"데이터가 오래됐어요({updated})")
    return updated


def main():
    updated = check_data()
    for s in next_topics():
        if build_topic.main(s) >= build_topic.MIN_ITEMS:
            meta = json.loads((build_topic.OUT / f"topic_{s}.json").read_text(encoding="utf-8"))
            path = build_topic.OUT / f"topic_{s}.html"
            raw = path.read_bytes()
            result(ok=True, skip=False, slug=s, title=meta["title"], labels=meta["labels"], count=meta["count"],
                   description=meta["description"], permalink=meta["permalink"],
                   data_updated=updated, body_path=str(path), body_bytes=len(raw), body_sha256=hashlib.sha256(raw).hexdigest())
        print(f"{s}: 혜택이 {build_topic.MIN_ITEMS}개 미만이라 건너뛰어요", flush=True)
    result(ok=True, skip=True, reason="올릴 수 있는 주제가 없어요")


def detail():
    updated = check_data()
    meta = build_detail.main()
    if not meta:
        result(ok=True, skip=True, reason="올릴 수 있는 혜택이 없어요")
    path = build_topic.OUT / f"detail_{meta['id']}.html"
    raw = path.read_bytes()
    result(ok=True, skip=False, id=meta["id"], title=meta["title"], labels=meta["labels"], sections=meta["sections"],
           description=meta["description"],
           data_updated=updated, body_path=str(path), body_bytes=len(raw), body_sha256=hashlib.sha256(raw).hexdigest())


def mark_detail(sid, url):
    log = build_detail.load_log()
    log.append({"id": sid, "url": url, "date": datetime.now(KST).strftime("%Y-%m-%d")})
    build_detail.LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print("기록 완료 (posted_details.json을 커밋해 주세요)")


def mark(slug, url):
    log = load_log()
    log.append({"slug": slug, "url": url, "date": datetime.now(KST).strftime("%Y-%m-%d")})
    LOG.write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
    print("기록 완료 (posted_topics.json을 커밋해 주세요)")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "--mark":
        mark(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 4 and sys.argv[1] == "--mark-detail":
        mark_detail(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 2 and sys.argv[1] == "--detail":
        detail()
    else:
        main()
