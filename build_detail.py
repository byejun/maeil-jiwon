"""혜택 하나를 자세히 정리한 글(블로거용 HTML)을 만들어요. 주 3회(월·수·금) 게시용.

- 전국 공통·개인/가구 대상 혜택을 많이 찾는 순서로 하나씩 골라요(posted_details.json에 있는 것은 건너뛰어요).
- 맨 위에 신청 기간·방법·문의를 표로 보이고, 긴 원문은 뒷부분을 접어요. 공공데이터 원문은 빼지도 고치지도 않아요.
- 결과: out/detail_<id>.html (본문), out/detail_<id>.json (제목·라벨)
사용: python build_detail.py            # 다음 혜택
      python build_detail.py <서비스ID>  # 특정 혜택
"""
import json
import sys
import zlib
from pathlib import Path

from build_topic import (DATA, OUT, MORE, SEARCH_URL, SHARE, STYLE, E, contact, due_html, footer, lead, mark, personal,
                         search_desc, tidy, way)

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "posted_details.json"
PREVIEW = 220   # 처음에 보이는 글자 수(줄 단위로 끊어요)


def fold(text):
    """앞부분만 보이고 나머지는 접어요. 줄 중간에서 끊거나 빼는 내용은 없어요."""
    lines, n, size = tidy(text).split("\n"), 0, 0
    while n < len(lines) and (n == 0 or size + len(lines[n]) <= PREVIEW):
        size += len(lines[n])
        n += 1
    if 1 < n < len(lines) and lines[n - 1][0] in "○ㅇ" and lines[n].lstrip()[0] in "-ㆍ·*":
        n -= 1   # 제목 줄만 앞에 남지 않게 내용과 함께 접어요
    rest = "\n".join(lines[n:])
    if len(rest) <= 80:
        return f'<div class="q">{mark(tidy(text))}</div>'
    label = "제외되는 경우 등 나머지 보기" if "제외" in rest else "나머지 내용 보기"
    return (f'<div class="q">{mark(chr(10).join(lines[:n]))}</div>'
            f'<details class="mo"><summary>{label}</summary><div class="q">{mark(rest)}</div></details>')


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
    head = f"{name} 대상" if name.endswith("지원") else f"{name} 지원 대상"   # '지원 지원 대상'이 되지 않게
    title = f"{head}·내용·신청 방법 정리"
    labels = ["혜택 상세", x["field"] or "기타", "전국 공통"]
    p = [STYLE + f'<div class="jw"><div class="sum">{E(lead(x) or name)}</div>{MORE}<div class="tb">']
    for label, v in [("신청 기간", due_html(d)), ("신청 방법", E(way(d))), ("접수", E(tidy(d["접수"]))), ("문의", contact(d, 2))]:
        if v:
            p.append(f'<div class="r"><b class="k">{label}</b><div>{v}</div></div>')
    p.append(f'</div><div class="nt">{E(idx["updated"][:10])} 공공데이터 원문이에요. 신청 전에 문의처로 꼭 확인하세요.</div>')
    p.append(f'<h2>무엇을 받나요</h2>{fold(d["내용"])}<h2>누가 받나요</h2>{fold(d["대상"])}')
    rule = tidy(d["기준"])
    if rule and rule != tidy(d["대상"]) and rule.replace(" ", "") not in ("지원대상과동일", "상동"):
        p.append(f'<h2>자세한 선정 기준</h2><details class="mo"><summary>선정 기준 펼치기</summary><div class="q">{mark(rule)}</div></details>')
    p.append(f'<div style="margin-top:24px"><a class="btn" href="{E(d["url"])}" target="_blank" rel="noopener">정부 원문에서 확인하기</a>'
             f'<a class="btn s" href="{E(SEARCH_URL)}" target="_blank" rel="noopener">내 나이·지역으로 다른 혜택 찾기</a>{SHARE}</div>')
    p.append(footer(idx, f'운영 기관: {E(x["org"])} · 원문 수정일 {E(x["mod"][:4])}-{E(x["mod"][4:6])}-{E(x["mod"][6:8])}<br>'))
    body = "\n".join(p)
    OUT.mkdir(exist_ok=True)
    (OUT / f"detail_{x['id']}.html").write_text(body, encoding="utf-8")
    meta = {"id": x["id"], "name": name, "title": title, "labels": labels,
            "description": search_desc(f"{head}, 선정 기준, 지원 내용, 신청 방법 정리. {x['org']} 운영."), "sections": body.count("<h2>")}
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
