"""고향사랑e음 상품 목록(items.json)에서 지역·가격대를 섞어 36개를 골라 예시 data.json과 CSV를 만든다.
상품 정보는 실제지만 여성기업 여부는 확인되지 않았으므로 업체·확인서 정보는 명백한 가짜로 넣고 meta.sample을 true로 둔다.
사용: python3 -I sample/make_sample.py <items.json>
결과는 저장소 루트의 data.json, women_business_items.csv에 쓴다(실제 조회 결과가 나오면 check_women.py가 덮어씀)."""
import csv, json, os, random, shutil, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
COUNT = 36
GROUPS = [  # 상품명에 든 낱말로 분류를 붙인다. 앞에서부터 처음 맞는 것. 짧아서 헷갈리는 낱말(김, 차, 청 등)은 쓰지 않는다.
    ("지역상품권", ["상품권", "이용권", "체험권", "숙박권", "객실", "투어"]),
    ("가공식품", ["김치", "한과", "유과", "강정", "된장", "고추장", "간장", "고춧가루", "조청", "생강청", "매실청", "꽃차", "녹차",
              "전통차", "콩차", "막걸리", "약주", "전통주", "참기름", "들기름", "누룽지", "떡", "쿠키", "식혜", "곰탕", "육포", "잼"]),
    ("수산물", ["굴비", "전복", "멸치", "조미김", "돌김", "미역", "새우", "오징어", "고등어", "갈치", "꽃게", "액젓", "젓갈", "다시마", "수산"]),
    ("농축산물", ["한우", "한돈", "흑돼지", "삼겹살", "갈비", "쌀", "사과", "감귤", "고구마", "감자", "버섯", "딸기", "포도", "복숭아",
              "토마토", "잡곡", "계란", "달걀", "옥수수", "블루베리", "참외", "샤인머스캣", "꿀"]),
]

# 예시의 하위 분류는 낱말로 정확히 가를 수 없어 고향사랑e음 몰의 각 대분류 "기타" 하위 분류로 둔다.
SUB = {"지역상품권": "기타 상품권", "가공식품": "기타 가공식품", "수산물": "기타 수산물", "농축산물": "기타 농축산물"}


def group(name):
    for g, words in GROUPS:
        if any(w in name for w in words):
            return g
    return None


def band(price):
    return 0 if price <= 10000 else 1 if price <= 30000 else 2 if price <= 70000 else 3


items = [it for it in json.load(open(sys.argv[1])) if it.get("itemImage")]
random.Random(10).shuffle(items)
picked, per_sido, per_band, per_group = [], {}, {}, {}
for it in items:
    sido, b, g = it["locgovNm"].split(" ")[0], band(it["salePrice"]), group(it["itemName"])
    if not g or per_sido.get(sido, 0) >= 3 or per_band.get(b, 0) >= COUNT // 4 or per_group.get(g, 0) >= COUNT // 3:
        continue
    picked.append((it, g))
    per_sido[sido] = per_sido.get(sido, 0) + 1
    per_band[b] = per_band.get(b, 0) + 1
    per_group[g] = per_group.get(g, 0) + 1
    if len(picked) == COUNT:
        break

rows = []
for n, (it, g) in enumerate(picked, 1):
    seller = (n - 1) % 30 + 1  # 몇 업체는 상품을 둘 낸 것처럼
    rows.append({
        "상품코드": it["itemUserCode"], "상품명": it["itemName"], "지자체": it["locgovNm"],
        "분류": g, "하위분류": SUB[g], "기부금액": it["salePrice"],
        "업체명": f"예시 업체 {seller}", "사업자등록번호": f"000-00-{seller:05d}",
        "인증기관": "예시 인증기관", "확인서유효시작": "20260101", "확인서유효만료": "20281231",
        "상품링크": f"https://ilovegohyang.go.kr/items/details.html?code={it['itemUserCode']}",
        "이미지": f"https://ilovegohyang.go.kr{it['itemImage']}",
    })

json.dump({
    "meta": {"stdrDate": "20261223", "totalItems": len(json.load(open(sys.argv[1]))),
             "totalSellers": 2400, "checkedSellers": 1650,
             "womenSellers": len({r["사업자등록번호"] for r in rows}), "sample": True},
    "rows": rows,
}, open(os.path.join(ROOT, "data.json"), "w"), ensure_ascii=False)
# 테스트가 비교할 예시 사본. 루트 data.json은 실제 조회 결과로 덮어써진다.
shutil.copy(os.path.join(ROOT, "data.json"), os.path.join(ROOT, "sample", "data.json"))
with open(os.path.join(ROOT, "women_business_items.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader(); w.writerows(rows)
print(f"예시 상품 {len(rows)}개 → data.json, women_business_items.csv", per_sido, per_band, per_group)
