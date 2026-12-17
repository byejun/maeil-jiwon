"""주제별 정리 글(블로거용 HTML)을 만들어요.

- 혜택 내용은 공공데이터 원문 그대로 옮겨요. 길면 앞부분만 싣고 '원문에서 계속'으로 이어요(고쳐 쓰지 않아요).
- 결과: out/topic_<slug>.html (본문), out/topic_<slug>.json (제목·라벨)
사용: python build_topic.py senior_national
"""
import html
import json
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "site" / "data"
OUT = ROOT / "out"
SEARCH_URL = "https://byejun.github.io/maeil-jiwon/"
E = html.escape


def personal(x):
    return "개인" in x["users"] or "가구" in x["users"]


TOPICS = {
    "senior_national": {
        "title": "60세·65세 이상 어르신이 받을 수 있는 전국 공통 혜택 {n}가지 (많이 찾는 순)",
        "labels": ["어르신 혜택", "전국 공통", "주제별 정리"],
        "intro": "정부 부처와 전국 단위 공공기관이 운영하는 혜택 가운데, 공공데이터에 <b>대상 나이가 55~70세 이상부터</b>로 "
                 "등록된 개인·가구 대상 혜택을 많이 찾는 순서로 골랐어요. 사는 지역(시·군·구)에서 따로 주는 혜택은 "
                 "검색 페이지에서 지역을 고르면 함께 볼 수 있어요.",
        "pick": lambda x: x["sido"] == "전국" and x["ageFrom"] and 55 <= x["ageFrom"] <= 70 and personal(x),
        "limit": 20,
        "search": "?age=65",
    },
}

STYLE = """<style>
.bf{border:1px solid #d9dee5;border-left:6px solid #0f766e;border-radius:10px;padding:12px 16px;margin:14px 0;background:#fff;font-size:17px;line-height:1.65}
.bf h3{margin:2px 0 6px;font-size:21px;line-height:1.4}.bf .m{font-size:15px;color:#555}
.bf .t{display:inline-block;font-size:14px;font-weight:bold;padding:1px 8px;border-radius:6px;background:#e6f4f1;color:#0f766e;margin-right:4px}
.bf .t.c{background:#fff1e0;color:#b45309}.bf b.k{display:block;margin-top:8px;color:#333}
.bf .q{white-space:pre-wrap;background:#f8faf9;border-radius:8px;padding:8px 10px;margin-top:2px}
.bf a.g{display:inline-block;margin-top:10px;padding:9px 16px;border-radius:8px;background:#0f766e;color:#fff!important;text-decoration:none;font-weight:bold}
.bx{border:1px solid #d9dee5;border-radius:10px;padding:14px 16px;margin:0 0 16px;background:#f4f8f7;font-size:17px;line-height:1.7}
.wn{border:1px solid #f0e2a0;border-radius:10px;padding:10px 14px;background:#fffbe6;font-size:15px;line-height:1.6;margin:0 0 16px}
.sb{display:inline-block;padding:12px 20px;border-radius:10px;background:#0f766e;color:#fff!important;text-decoration:none;font-weight:bold;font-size:18px}
</style>"""


def cut(t, n):
    t = "\n".join(l.rstrip() for l in (t or "").strip().splitlines() if l.strip())   # 빈 줄만 줄여요
    return (t[:n].rstrip() + " … (원문에서 계속)") if len(t) > n else t


def age_text(x):
    a, b = x["ageFrom"], x["ageTo"]
    if a and (b is None or b >= 100):
        return f"{a}세 이상"
    if a and b:
        return f"{a}~{b}세"
    return ""


def main(slug):
    t = TOPICS[slug]
    idx = json.loads((DATA / "index.json").read_text(encoding="utf-8"))
    items = [dict(zip(idx["fields"], r)) for r in idx["items"]]
    picked = [x for x in items if t["pick"](x)][: t["limit"]]
    shards = {}

    def detail(sid):
        n = zlib.crc32(sid.encode()) % idx["shards"]
        if n not in shards:
            shards[n] = json.loads((DATA / "d" / f"{n:02d}.json").read_text(encoding="utf-8"))
        return shards[n][sid]

    title = t["title"].format(n=len(picked))
    search = SEARCH_URL + t["search"]
    p = [STYLE,
         f'<div class="bx">{t["intro"]}<br><br><a class="sb" href="{E(search)}" target="_blank" rel="noopener">🔎 내 나이·지역으로 맞춤 혜택 찾기</a></div>',
         f'<div class="wn">⚠️ 아래 내용은 공공데이터({E(idx["source"])}) 원문을 그대로 옮긴 거예요. '
         f'실제로 받을 수 있는지와 금액·기간은 담당 기관이 판단하니, <b>신청 전에 꼭 원문과 문의처로 확인</b>해 주세요. '
         f'({E(idx["updated"][:10])} 기준)</div>']
    for i, x in enumerate(picked, 1):
        d = detail(x["id"])
        tags = "".join(f'<span class="t{" c" if s.startswith("현금") else ""}">{E(s)}</span>' for s in (x["stype"] or "기타").split("||"))
        p.append(f'<div class="bf"><div class="m">{tags} {E(x["field"])} · {E(x["org"])}</div>'
                 f'<h3>{i}. {E(x["name"])}</h3>'
                 + (f'<div>{E(x["summary"])}</div>' if x["summary"] else "")
                 + (f'<div class="m">👤 대상 나이(데이터 기준): {E(age_text(x))}</div>' if age_text(x) else "")
                 + (f'<b class="k">지원 대상</b><div class="q">{E(cut(d["대상"], 220))}</div>' if d["대상"] else "")
                 + (f'<b class="k">지원 내용</b><div class="q">{E(cut(d["내용"], 260))}</div>' if d["내용"] else "")
                 + (f'<b class="k">신청 방법 · 문의</b><div class="q">{E(cut(d["방법"], 120))}'
                    + (f'\n문의: {E(cut(d["문의"], 80))}' if d["문의"] else "") + '</div>')
                 + (f'<a class="g" href="{E(d["url"])}" target="_blank" rel="noopener">정부 원문에서 자세히 보기</a>' if d["url"] else "")
                 + '</div>')
    p.append(f'<div class="bx">사는 지역의 시·군·구 혜택까지 보려면 → <a href="{E(search)}" target="_blank" rel="noopener">맞춤 지원금 찾기</a></div>')
    p.append(f'<p style="font-size:14px;color:#555;line-height:1.6">출처: {E(idx["source"])} · 이용허락범위 제한 없음. '
             '이 글은 개인이 운영하는 정보 모음이며 행정안전부·정부24·각 기관과 관련이 없어요. '
             '내용이 길면 앞부분만 싣고 원문 링크를 붙였어요.</p>')
    OUT.mkdir(exist_ok=True)
    body = "\n".join(p)
    (OUT / f"topic_{slug}.html").write_text(body, encoding="utf-8")
    (OUT / f"topic_{slug}.json").write_text(json.dumps({"title": title, "labels": t["labels"], "count": len(picked)}, ensure_ascii=False), encoding="utf-8")
    (OUT / f"preview_{slug}.html").write_text(
        f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{E(title)}</title></head><body style="max-width:760px;margin:0 auto;padding:12px;font-family:Malgun Gothic,sans-serif">'
        f'<h1 style="font-size:24px">{E(title)}</h1>{body}</body></html>', encoding="utf-8")
    print(title, f"({len(body)//1024}KB)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "senior_national")
