"""공공서비스(혜택) 전체를 받아 검색 페이지용 데이터로 정리해요.

출처: 행정안전부_대한민국 공공서비스(혜택) 정보 (공공데이터포털 15113968, 이용허락범위 제한 없음)
- 내용(지원대상·지원내용·금액·기한 등)은 API 원문 그대로 둬요. 요약하거나 고쳐 쓰지 않아요.
- 결과: site/data/index.json (목록·조건), site/data/d/NN.json (상세 원문, 100개 묶음)
"""
import datetime as dt
import json
import re
import zlib
from collections import Counter
from pathlib import Path

import api
from regions import SIGUNGU

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "site" / "data"
SHARDS = 100

# 지원조건 코드 (API 명세 순서). 검색 페이지와 같은 순서를 써야 해요.
CODES = ["JA0101", "JA0102",                                   # 0-1 남, 여
         "JA0201", "JA0202", "JA0203", "JA0204", "JA0205",     # 2-6 중위소득 구간
         "JA0301", "JA0302", "JA0303",                         # 7-9 예비부모, 임산부, 출산·입양
         "JA0313", "JA0314", "JA0315", "JA0316",               # 10-13 농·어·축산·임업인
         "JA0317", "JA0318", "JA0319", "JA0320",               # 14-17 학생
         "JA0322", "JA0326", "JA0327",                         # 18 해당없음(직업), 19 근로자, 20 구직자
         "JA0328", "JA0329", "JA0330",                         # 21 장애인, 22 보훈, 23 질병
         "JA0401", "JA0402", "JA0403", "JA0404", "JA0410",     # 24-28 다문화, 북한이탈, 한부모, 1인가구, 해당없음(가구)
         "JA0411", "JA0412", "JA0413", "JA0414",               # 29-32 다자녀, 무주택, 신규전입, 확대가족
         "JA1101", "JA1102", "JA1103",                         # 33-35 예비창업, 영업중, 폐업예정
         "JA1201", "JA1202", "JA1299",                         # 36-38 소상공인 업종
         "JA2101", "JA2102", "JA2103",                         # 39-41 법인 유형
         "JA2201", "JA2202", "JA2203", "JA2299"]               # 42-45 법인 업종

SIDO_FULL = {
    "서울특별시": "서울", "부산광역시": "부산", "대구광역시": "대구", "인천광역시": "인천",
    "전남광주통합특별시": "전남광주", "광주광역시": "전남광주", "전라남도": "전남광주",
    "대전광역시": "대전", "울산광역시": "울산", "세종특별자치시": "세종", "경기도": "경기",
    "강원특별자치도": "강원", "강원도": "강원", "충청북도": "충북", "충청남도": "충남",
    "전북특별자치도": "전북", "전라북도": "전북", "경상북도": "경북", "경상남도": "경남",
    "제주특별자치도": "제주",
}
SIDO_SHORT = {"서울": "서울", "부산": "부산", "대구": "대구", "인천": "인천", "광주": "전남광주",
              "전남": "전남광주", "대전": "대전", "울산": "울산", "세종": "세종", "경기": "경기",
              "강원": "강원", "충북": "충북", "충남": "충남", "전북": "전북", "경북": "경북",
              "경남": "경남", "제주": "제주"}
CODE_SIDO = {"11": "서울", "12": "전남광주", "26": "부산", "27": "대구", "28": "인천", "30": "대전",
             "31": "울산", "36": "세종", "41": "경기", "51": "강원", "43": "충북", "44": "충남",
             "52": "전북", "47": "경북", "48": "경남", "50": "제주"}


def _city_index():
    """시군구 이름 → 시·도. 여러 시·도에 같은 이름이 있으면(중구, 고성군 등) 쓰지 않아요."""
    seen = {}
    for code, name in SIGUNGU.items():
        city = name.split(" ")[0] if not name.startswith("광주 ") else name
        seen.setdefault(city, set()).add(CODE_SIDO.get(code[:2]))
    return {c: s.pop() for c, s in seen.items() if len(s) == 1 and len(c) >= 2}


CITY_SIDO = _city_index()


def region_of(org, org_type):
    """소관기관명으로 지역을 정해요. 중앙부처·전국 공공기관은 '전국'."""
    if org_type in ("중앙행정기관", "공공기관"):
        return "전국", ""
    parts = org.split()
    if parts and parts[0] in SIDO_FULL:
        sido = SIDO_FULL[parts[0]]
        rest = parts[1:]
        if not rest:
            return sido, ""
        city = " ".join(rest[:2]) if rest[0] == "광주" else rest[0]
        return sido, city
    for full, short in SIDO_FULL.items():          # 예: 충청북도교육청, 경기도의료원
        if org.startswith(full) or full in org:
            rest = org.split(full, 1)[1]                 # 예: 서울특별시금천구시설관리공단 → 금천구
            for code, name in SIGUNGU.items():
                if CODE_SIDO.get(code[:2]) != short:
                    continue
                n = name.replace("광주 ", "") if name.startswith("광주 ") else name.split(" ")[0]
                if rest.startswith(n):
                    return short, (name if name.startswith("광주 ") else n)
            return short, ""
    for city, sido in sorted(CITY_SIDO.items(), key=lambda x: -len(x[0])):   # 예: 시흥도시공사
        base = re.sub(r"(시|군|구)$", "", city)
        if org.startswith(city) or (len(base) >= 2 and org.replace("(재)", "").replace("재단법인", "").startswith(base)):
            return sido, city
    m = re.match(r"\(?재?\)?(서울|부산|대구|인천|광주|전남|대전|울산|세종|경기|강원|충북|충남|전북|경북|경남|제주)", org.replace("재단법인", ""))
    if m:
        return SIDO_SHORT[m.group(1)], ""
    return "기타", ""


def fetch_all(path, key):
    rows, page = [], 1
    while True:
        r = api.call(path, key, page=page, perPage=1000)
        rows += r.get("data") or []
        print(f"  {path} {len(rows)}/{r.get('totalCount')}", flush=True)
        if not r.get("data") or len(rows) >= r.get("totalCount", 0):
            return rows
        page += 1


def clean(t):
    if not t:
        return ""
    t = str(t).replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def shard_of(sid):
    return zlib.crc32(sid.encode()) % SHARDS


def main():
    key = api.load_key()
    svc = fetch_all("serviceList", key)
    conds = {c["서비스ID"]: c for c in fetch_all("supportConditions", key)}
    if len(svc) < 5000:
        raise SystemExit(f"받은 건수가 너무 적어요({len(svc)}). 오류로 보고 저장하지 않아요.")

    items, shards, unknown = [], [dict() for _ in range(SHARDS)], Counter()
    for s in svc:
        sid = s["서비스ID"]
        c = conds.get(sid, {})
        sido, city = region_of(s.get("소관기관명") or "", s.get("소관기관유형") or "")
        if sido == "기타":
            unknown[s.get("소관기관명")] += 1

        def age(v):
            return int(v) if v not in (None, "") and str(v).strip().lstrip("-").isdigit() else None

        bits = "".join("1" if c.get(k) == "Y" else "0" for k in CODES)
        has = "1" if any(c.get(k) is not None for k in CODES) else "0"   # 조건 정보가 있는지
        items.append([
            sid, s.get("서비스명") or "", clean(s.get("서비스목적요약")), s.get("서비스분야") or "",
            s.get("지원유형") or "", s.get("소관기관명") or "", s.get("소관기관유형") or "",
            s.get("사용자구분") or "", sido, city, s.get("신청기한유형") or "",
            age(c.get("JA0110")), age(c.get("JA0111")), has + bits,
            (s.get("수정일시") or "")[:8], (s.get("등록일시") or "")[:8], s.get("조회수") or 0,
        ])
        shards[shard_of(sid)][sid] = {
            "대상": clean(s.get("지원대상")), "기준": clean(s.get("선정기준")),
            "내용": clean(s.get("지원내용")), "방법": clean(s.get("신청방법")),
            "기한": clean(s.get("신청기한")), "접수": clean(s.get("접수기관")),
            "문의": clean(s.get("전화문의")), "부서": clean(s.get("부서명")),
            "url": s.get("상세조회URL") or "",
        }

    items.sort(key=lambda x: -x[16])   # 조회 많은 순 (많이 찾는 혜택부터)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "d").mkdir(exist_ok=True)
    meta = {
        "updated": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "source": "행정안전부_대한민국 공공서비스(혜택) 정보 (공공데이터포털)",
        "count": len(items), "shards": SHARDS, "codes": CODES,
        "fields": ["id", "name", "summary", "field", "stype", "org", "orgType", "users", "sido",
                   "city", "dueType", "ageFrom", "ageTo", "cond", "mod", "reg", "views"],
        "items": items,
    }
    (OUT / "index.json").write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for i, sh in enumerate(shards):
        (OUT / "d" / f"{i:02d}.json").write_text(json.dumps(sh, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"저장: {len(items)}건, 지역 미상 {sum(unknown.values())}건")
    print("지역 분포:", Counter(x[8] for x in items).most_common())
    print("지역 미상 상위:", unknown.most_common(15))


if __name__ == "__main__":
    main()
