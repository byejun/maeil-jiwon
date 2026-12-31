"""주제별 정리 글(블로거용 HTML)을 만들어요.

- 혜택 이름·한 줄 설명·신청 기간만 먼저 보이고, 누르면 원문이 펼쳐져요. 내용은 공공데이터 원문 그대로예요(고쳐 쓰지 않아요).
- 결과: out/topic_<slug>.html (본문), out/topic_<slug>.json (제목·라벨)
사용: python build_topic.py senior_national
"""
import html
import json
import re
import sys
import zlib
from datetime import date, datetime, timedelta, timezone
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

# content 안에는 한글·영문·+- 만 써요. 블로거가 ·▲▼ 같은 기호를 &#183; 같은 코드로 바꿔 화면에 그대로 보여요.
STYLE = """<style>.jw *{box-sizing:border-box}.jw{font-size:17px;line-height:1.6;color:#222;word-break:keep-all;overflow-wrap:anywhere}
.jw h2{font-size:21px;line-height:1.4;margin:28px 0 8px}.jw .sum{background:#eef7f5;border-radius:12px;padding:14px 16px;font-size:19px;line-height:1.5;font-weight:bold}
.jw .nt{font-size:15px;color:#555;margin:10px 2px}.jw .tb{border-top:2px solid #0f766e;margin-top:14px}
.jw .r{display:flex;gap:10px;padding:10px 2px;border-bottom:1px solid #e3e7ec}.jw .r b.k{flex:0 0 78px;color:#0f766e}.jw .r div{flex:1;min-width:0;white-space:pre-line}
.jw .q{white-space:pre-line}.jw .q b{color:#b3400a;white-space:nowrap}.jw a.tel{color:#0f5fbf;font-weight:bold;white-space:nowrap}.jw .end{display:block;color:#c62828;font-weight:bold;font-size:15.5px}
.jw details.mo{margin-top:6px}.jw details.mo summary{color:#0f766e;font-weight:bold;cursor:pointer;padding:8px 0}
.jw .it{border:1px solid #d9dee5;border-left:6px solid #0f766e;border-radius:10px;margin:10px 0;padding:0 14px;background:#fff}
.jw .it>summary{cursor:pointer;padding:12px 0;list-style:none}.jw .it>summary::-webkit-details-marker{display:none}
.jw .it h3{margin:0;color:#222;font-size:19px;line-height:1.4}.jw .it .d{display:block;font-size:16px;color:#333;margin-top:2px}.jw .it .w{display:block;font-size:15.5px;color:#0f766e;font-weight:bold;margin-top:4px}
.jw .it>summary:after{content:"+ 조건과 금액 보기";display:block;font-size:15px;color:#555;margin-top:4px}.jw .it[open]>summary:after{content:"- 접기"}
.jw .it .k2{display:block;margin-top:12px;color:#0f766e}.jw .it .btn{margin-bottom:14px}
.jw .btn{display:block;width:100%;text-align:center;background:#0f766e;color:#fff!important;text-decoration:none!important;font-weight:bold;font-size:17px;border:2px solid #0f766e;border-radius:10px;padding:12px;margin:12px 0;cursor:pointer}
.jw .btn.s{background:#fff;color:#0f766e!important}.jw .ft{font-size:14px;color:#555;background:#f7f7f7;border-radius:10px;padding:12px 14px;margin-top:24px}</style>"""

# 블로그 첫 화면 미리보기는 여기까지만 보여요 (태그가 사라져 한 줄로 이어지니 핵심 한 줄만 앞에 둬요)
MORE = '</div>\n<!--more-->\n<div class="jw">'

# 휴대폰은 공유 창(카톡 등)을 열고, 안 되는 곳은 주소를 복사해요 (공공일자리 글과 같은 버튼)
SHARE = """<button class="btn s" type="button" onclick="var b=this,u=location.href.split('#')[0].split('?')[0];if(navigator.share){navigator.share({title:document.title,url:u}).catch(function(){})}else if(navigator.clipboard){navigator.clipboard.writeText(u).then(function(){b.textContent='주소를 복사했어요. 카톡에 붙여 넣어 주세요'})}">필요한 분께 이 글 보내기</button>"""

KST = timezone(timedelta(hours=9))
WAY = {"기타 온라인신청": "온라인", "정부24온라인신청": "온라인(정부24)", "방문신청": "방문",
       "직접입력": "그 밖의 방법(원문 확인)", "신청불필요": "신청 불필요"}
_N = r"\d[\d,.]*"
MONEY = re.compile(rf"(?:{_N}\s?[천백만억]*\s?[~∼-]\s?)?{_N}\s?(?:억\s?(?:{_N}\s?)?)?[천백만]*\s?원|{_N}\s?%p?(?:\s?[~∼-]\s?{_N}\s?%p?)?")
PHONE = re.compile(r"(?<![\d-])(?:0\d{1,2}-\d{3,4}-\d{4}|1\d{3}-\d{4}|1\d{2,3})(?![\d-])")
RANGE = re.compile(r"\s*(20\d\d)\s*[.-]\s*(\d{1,2})\s*[.-]\s*(\d{1,2})\.?\s*[~∼]\s*(20\d\d)\s*[.-]\s*(\d{1,2})\s*[.-]\s*(\d{1,2})\.?\s*")


def tidy(t):
    """빈 줄과 줄 끝 공백만 없애요. 글자는 그대로예요."""
    return "\n".join(l.rstrip() for l in (t or "").strip().splitlines() if l.strip())


def mark(t):
    """원문은 그대로 두고 금액·비율만 굵게 보여요."""
    return MONEY.sub(lambda m: f"<b>{m[0]}</b>", E(t))


def lead(x):
    """한 줄 설명(원문). '상동'처럼 뜻이 없는 값은 쓰지 않아요."""
    t = re.sub(r"^[\s\-○ㅇ∙·*]+", "", x["summary"] or "")
    return t if len(t) >= 8 else ""


def way(d):
    return ", ".join(dict.fromkeys(WAY.get(v, v) for v in d["방법"].split("||") if v))


def expired(due, today=None):
    """기간이 날짜 하나로 적혀 있고 이미 지났을 때만 True."""
    m = RANGE.fullmatch(due or "")
    if not m:
        return False
    try:
        return date(*map(int, m.groups()[3:])) < (today or datetime.now(KST).date())
    except ValueError:
        return False


def due_html(d):
    t = E(re.sub(r"(?<=\S)[ \t]*○", "\n○", tidy(d["기한"])))
    return t + ('<span class="end">데이터에 적힌 신청 기간은 지났어요. 다음 기간은 문의처에 확인하세요.</span>' if expired(d["기한"]) else "")


def contact(d, limit=0):
    """'기관/전화번호||…' → 줄마다 기관과 누르면 걸리는 전화번호"""
    out = []
    for v in dict.fromkeys(tidy(d["문의"]).split("||")):
        name, _, num = v.rpartition("/")
        if name and PHONE.fullmatch(num.strip()):
            n = num.strip()
            out.append(f'{E(name)} <a class="tel" href="tel:{n.replace("-", "")}">{n}</a>')
        elif v.strip():
            out.append(E(v))
    if limit and len(out) > limit + 1:
        return ("\n".join(out[:limit]) + f'<details class="mo"><summary>문의처 {len(out) - limit}곳 더 보기</summary>'
                + "\n".join(out[limit:]) + "</details>")
    return "\n".join(out)


def footer(idx, extra=""):
    return (f'<div class="ft">출처: {E(idx["source"])} · 이용허락범위 제한 없음<br>{extra}'
            '이 글은 개인이 운영하는 정보 모음이며 행정안전부·정부24·각 기관과 관련이 없어요. '
            '실제로 받을 수 있는지와 금액·기간은 담당 기관이 판단해요.</div></div>')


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
    first = ", ".join(x["name"] for x in picked[:3])
    p = [STYLE + f'''<div class="jw"><div class="sum">{E(first)} 등 {len(picked)}가지</div>{MORE}<div class="nt">혜택을 누르면 조건과 금액이 펼쳐져요. {E(idx["updated"][:10])} 공공데이터 원문이니 신청 전에 문의처로 꼭 확인하세요.</div>''']
    for i, x in enumerate(picked, 1):
        d = detail(x["id"])
        due = tidy(d["기한"])
        when = ("언제든 신청" if due == "상시신청" else "신청 기간 지남" if expired(due)
                else due if 2 <= len(due) <= 24 and "\n" not in due else "신청 기간은 눌러서 확인")
        def block(name, body):
            return f'<b class="k2">{name}</b><div class="q">{body}</div>' if body else ""
        p.append(f'<details class="it"><summary><h3>{i}. {E(x["name"])}</h3>'
                 + (f'<span class="d">{E(lead(x))}</span>' if lead(x) else "")
                 + f'<span class="w">{E(when)} · {E(way(d))}</span></summary>'
                 + block("누가 받나요", mark(tidy(d["대상"])))
                 + block("무엇을 받나요", mark(tidy(d["내용"])))
                 + block("신청 기간", due_html(d))
                 + block("문의", contact(d))
                 + (f'<a class="btn" href="{E(d["url"])}" target="_blank" rel="noopener">정부 원문에서 확인하기</a>' if d["url"] else "")
                 + '</details>')
    p.append(f'<h2>내 조건에 맞는 혜택 찾기</h2><a class="btn" href="{E(search)}" target="_blank" rel="noopener">내 나이·지역으로 찾아보기</a>{SHARE}')
    p.append(footer(idx, f'고른 기준: {t["intro"]}<br>'))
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
