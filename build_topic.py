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


def senior(x):
    return bool(x["ageFrom"]) and 55 <= x["ageFrom"] <= 70 and personal(x)


NAT_NOTE = ("사는 지역(시·군·구)에서 따로 주는 혜택은 검색 페이지에서 지역을 고르면 함께 볼 수 있어요.")
TOPICS = {
    "senior_national": {
        "title": "60세·65세 이상 어르신이 받을 수 있는 전국 공통 혜택 {n}가지 (많이 찾는 순)",
        "labels": ["어르신 혜택", "전국 공통", "주제별 정리"],
        "intro": "정부 부처와 전국 단위 공공기관이 운영하는 혜택 가운데, 공공데이터에 <b>대상 나이가 55~70세 이상부터</b>로 "
                 "등록된 개인·가구 대상 혜택을 많이 찾는 순서로 골랐어요. " + NAT_NOTE,
        "pick": lambda x: x["sido"] == "전국" and senior(x),
        "search": "?age=65",
    },
}

# 전국 공통 분야별 주제 (공공데이터의 '서비스분야'·'사용자구분' 값 그대로 골라요)
for slug, name, label, pick, search in [
    ("smallbiz_national", "소상공인이 받을 수 있는 전국 공통 지원", "소상공인",
     lambda x: "소상공인" in x["users"], "?users=s"),
    ("jobs_national", "일자리·창업 관련 전국 공통 지원", "일자리·창업",
     lambda x: x["field"] == "고용·창업" and personal(x), "?field=고용·창업"),
    ("housing_national", "주거·자립 관련 전국 공통 지원", "주거",
     lambda x: x["field"] == "주거·자립" and personal(x), "?field=주거·자립"),
    ("health_national", "보건·의료 관련 전국 공통 지원", "보건·의료",
     lambda x: x["field"] == "보건·의료" and personal(x), "?field=보건·의료"),
    ("farm_national", "농업·어업·축산업인을 위한 전국 공통 지원", "농림축산어업",
     lambda x: x["field"] == "농림축산어업" and personal(x), "?field=농림축산어업"),
    ("birth_national", "임신·출산 관련 전국 공통 지원", "임신·출산",
     lambda x: x["field"] == "임신·출산" and personal(x), "?field=임신·출산"),
]:
    TOPICS[slug] = {
        "title": name + " {n}가지 (많이 찾는 순)",
        "labels": [label, "전국 공통", "주제별 정리"],
        "intro": f"정부 부처와 전국 단위 공공기관이 운영하는 혜택 가운데 공공데이터에서 <b>{E(label)}</b>에 해당하는 것을 "
                 "많이 찾는 순서로 골랐어요. " + NAT_NOTE,
        "pick": (lambda p: lambda x: x["sido"] == "전국" and p(x))(pick),
        "search": search,
    }

# 시·도별 어르신 혜택 (담당 기관이 그 시·도와 시·군·구인 혜택)
SIDO_NAME = {"서울": "서울", "경기": "경기", "인천": "인천", "강원": "강원", "충북": "충북", "충남": "충남",
             "대전": "대전", "세종": "세종", "전북": "전북", "전남광주": "전남·광주", "경북": "경북", "대구": "대구",
             "경남": "경남", "부산": "부산", "울산": "울산", "제주": "제주"}
for sido, nm in SIDO_NAME.items():
    TOPICS[f"senior_{sido}"] = {
        "title": nm + " 어르신(60·65세 이상)이 받을 수 있는 지역 혜택 {n}가지 (많이 찾는 순)",
        "labels": ["어르신 혜택", nm, "지역별 정리"],
        "intro": f"<b>{E(nm)}</b>와 그 안의 시·군·구, 지역 공공기관이 운영하는 혜택 가운데 공공데이터에 "
                 "<b>대상 나이가 55~70세 이상부터</b>로 등록된 개인·가구 대상 혜택을 많이 찾는 순서로 골랐어요. "
                 "시·군·구 혜택은 그 지역에 사는 분만 받을 수 있는 경우가 많으니 담당 기관을 꼭 확인해 주세요. "
                 "전국 공통 혜택은 따로 정리한 글과 검색 페이지에서 볼 수 있어요.",
        "pick": (lambda s: lambda x: x["sido"] == s and senior(x))(sido),
        "search": f"?sido={sido}&age=65",
    }

# 매주 올릴 순서 (전국 분야별 ↔ 지역별 번갈아). 다 돌면 처음부터 (그때는 데이터가 바뀌어 있어요).
ROTATION = ["smallbiz_national", "senior_충북", "jobs_national", "senior_충남", "housing_national",
            "senior_경기", "health_national", "senior_서울", "farm_national", "senior_전북",
            "birth_national", "senior_경북", "senior_전남광주", "senior_경남", "senior_강원",
            "senior_부산", "senior_인천", "senior_대구", "senior_대전", "senior_울산", "senior_세종",
            "senior_제주", "senior_national"]
MIN_ITEMS = 5

# 글 주소(퍼머링크)에 쓸 시·도 영문 이름
SIDO_EN = {"서울": "seoul", "경기": "gyeonggi", "인천": "incheon", "강원": "gangwon", "충북": "chungbuk", "충남": "chungnam",
           "대전": "daejeon", "세종": "sejong", "전북": "jeonbuk", "전남광주": "jeonnam-gwangju", "경북": "gyeongbuk",
           "대구": "daegu", "경남": "gyeongnam", "부산": "busan", "울산": "ulsan", "제주": "jeju"}


def permalink(slug):
    kind, area = slug.split("_", 1)
    return f"{kind}-benefits-{SIDO_EN.get(area, area)}"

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


def search_desc(text, limit=150):
    """블로거 '검색 설명'에 넣을 문장. 블로거가 150바이트(한글 약 50자)까지만 저장해서 길면 단어 단위로 줄여요."""
    text = " ".join(text.split())
    while len(text.encode("utf-8")) > limit:
        text = text.rsplit(" ", 1)[0] if " " in text else text[:-1]
    return text.rstrip(" ,·")


def topic_desc(title, names, limit=150):
    """주제 글 검색 설명. 혜택 이름은 잘리지 않게 통째로 들어가는 것만 3개까지 붙여요."""
    head = title.rsplit(" (", 1)[0]   # 끝의 "(많이 찾는 순)"만 떼요
    used = []
    for n in names:
        if len(used) < 3 and len(f"{head}: {', '.join(used + [n])} 등".encode("utf-8")) <= limit:
            used.append(n)
    return f"{head}: {', '.join(used)} 등" if used else search_desc(head, limit)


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
    picked = [x for x in items if t["pick"](x)][: t.get("limit", 20)]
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
    (OUT / f"topic_{slug}.json").write_text(json.dumps(
        {"title": title, "labels": t["labels"], "count": len(picked), "permalink": permalink(slug),
         "description": topic_desc(title, [x["name"] for x in picked])},
        ensure_ascii=False), encoding="utf-8")
    (OUT / f"preview_{slug}.html").write_text(
        f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<title>{E(title)}</title></head><body style="max-width:760px;margin:0 auto;padding:12px;font-family:Malgun Gothic,sans-serif">'
        f'<h1 style="font-size:24px">{E(title)}</h1>{body}</body></html>', encoding="utf-8")
    print(title, f"({len(body)//1024}KB)")
    return len(picked)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "senior_national")
