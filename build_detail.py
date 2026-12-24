"""혜택 하나를 자세히 정리한 글(블로거용 HTML)을 만들어요. 주 3회(월·수·금) 게시용.

- 전국 공통·개인/가구 대상 혜택을 많이 찾는 순서로 하나씩 골라요(posted_details.json에 있는 것은 건너뛰어요).
- 공공데이터 원문을 자르지도 고치지도 않고 그대로 옮겨요.
- 결과: out/detail_<id>.html (본문), out/detail_<id>.json (제목·라벨)
사용: python build_detail.py            # 다음 혜택
      python build_detail.py <서비스ID>  # 특정 혜택
"""
import json
import sys
import zlib
from pathlib import Path

from build_topic import DATA, OUT, SEARCH_URL, STYLE, E, age_text, personal, search_desc

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "posted_details.json"
SECTIONS = [("대상", "지원 대상"), ("기준", "선정 기준"), ("내용", "지원 내용"), ("기한", "신청 기한"),
            ("방법", "신청 방법"), ("접수", "접수 기관"), ("문의", "문의처")]


def load_log():
    return json.loads(LOG.read_text(encoding="utf-8")) if LOG.exists() else []


def load():
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    return idx, [dict(zip(idx["fields"], r)) for r in idx["items"]]


def detail(idx, sid):
    n = zlib.crc32(sid.encode()) % idx["shards"]
    return json.loads((DATA / "d" / f"{n:02d}.json").read_text(encoding="utf-8"))[sid]


def next_item(idx, items):
    done = {e["id"] for e in load_log()}
    cands = sorted((x for x in items if x["sido"] == "전국" and personal(x) and x["id"] not in done),
                   key=lambda x: -(x["views"] or 0))
    for x in cands:
        d = detail(idx, x["id"])
        if d.get("대상") and d.get("내용") and d.get("url"):   # 원문이 비어 있는 혜택은 건너뛰어요
            return x, d
    return None, None


def build(idx, x, d):
    name = x["name"]
    title = f"{name} 지원 대상·내용·신청 방법 정리"
    labels = ["혜택 상세", x["field"] or "기타", "전국 공통"]
    tags = "".join(f'<span class="t{" c" if s.startswith("현금") else ""}">{E(s)}</span>' for s in (x["stype"] or "기타").split("||"))
    p = [STYLE,
         f'<div class="bx"><b>{E(name)}</b> · 운영 기관: {E(x["org"])}'
         + (f'<br>{E(x["summary"])}' if x["summary"] else "")
         + (f'<br>👤 대상 나이(데이터 기준): {E(age_text(x))}' if age_text(x) else "")
         + '</div>',
         f'<div class="wn">⚠️ 아래 내용은 공공데이터({E(idx["source"])}) 원문을 그대로 옮긴 거예요. '
         f'실제로 받을 수 있는지와 금액·기간은 담당 기관이 판단하니, <b>신청 전에 꼭 원문과 문의처로 확인</b>해 주세요. '
         f'({E(idx["updated"][:10])} 기준, 원문 수정일 {E(x["mod"][:4])}-{E(x["mod"][4:6])}-{E(x["mod"][6:8])})</div>',
         f'<div class="bf"><div class="m">{tags} {E(x["field"])} · {E(x["org"])}</div><h3>{E(name)}</h3>']
    for key, label in SECTIONS:
        v = "\n".join(l.rstrip() for l in (d.get(key) or "").strip().splitlines() if l.strip())
        if v:
            p.append(f'<b class="k">{label}</b><div class="q">{E(v)}</div>')
    p.append(f'<a class="g" href="{E(d["url"])}" target="_blank" rel="noopener">정부 원문에서 자세히 보기</a></div>')
    p.append(f'<div class="bx">나이·지역으로 받을 수 있는 다른 혜택도 찾아보세요 → '
             f'<a href="{E(SEARCH_URL)}" target="_blank" rel="noopener">맞춤 지원금 찾기</a></div>')
    p.append(f'<p style="font-size:14px;color:#555;line-height:1.6">출처: {E(idx["source"])} · 이용허락범위 제한 없음. '
             '이 글은 개인이 운영하는 정보 모음이며 행정안전부·정부24·각 기관과 관련이 없어요.</p>')
    body = "\n".join(p)
    OUT.mkdir(exist_ok=True)
    (OUT / f"detail_{x['id']}.html").write_text(body, encoding="utf-8")
    meta = {"id": x["id"], "name": name, "title": title, "labels": labels,
            "description": search_desc(f"{name} 지원 대상, 선정 기준, 지원 내용, 신청 방법 정리. {x['org']} 운영."), "sections": sum(1 for k, _ in SECTIONS if (d.get(k) or "").strip())}
    (OUT / f"detail_{x['id']}.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    return meta


def main(sid=None):
    idx, items = load()
    if sid:
        x = next(i for i in items if i["id"] == sid)
        d = detail(idx, sid)
    else:
        x, d = next_item(idx, items)
        if not x:
            return None
    return build(idx, x, d)


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1] if len(sys.argv) > 1 else None), ensure_ascii=False))
