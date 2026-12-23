"""판매자 사업자번호를 공공구매종합정보망 여성기업확인 API(getFnrssList)로 조회하고
여성기업 판매자의 답례품만 CSV로 출력한다.
사용: DATA_GO_KR_KEY=<디코딩 인증키> python3 -I check_women.py <data_dir> [최대조회건수]
조회 결과는 <data_dir>/women_cache.json에 캐시되어, 일일 한도에 걸리면 다음 날 이어서 실행하면 된다."""
import csv, html, json, os, re, ssl, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

DATA = sys.argv[1]
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
KEY = os.environ["DATA_GO_KR_KEY"]
CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
URL = "https://apis.data.go.kr/B550598/smppCertInfo/getFnrssList"
TODAY = time.strftime("%Y%m%d")

items = {it["itemUserCode"]: it for it in json.load(open(os.path.join(DATA, "items.json")))}
details = [json.loads(l) for l in open(os.path.join(DATA, "details.jsonl"))]
cache_path = os.path.join(DATA, "women_cache.json")
cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}

# 10자리 숫자가 아닌 사업자번호는 API가 거부하므로 조회 대상에서 뺀다.
all_biznos = {d["businessNumber"].replace("-", "").strip() for d in details if d.get("businessNumber")}
invalid = {b for b in all_biznos if not re.fullmatch(r"\d{10}", b)}
biznos = sorted(all_biznos - invalid - set(cache))
print("형식 오류 사업자번호(조회 제외)", len(invalid), flush=True)
print("미조회 사업자번호", len(biznos), flush=True)


def query(bizno):
    q = urllib.parse.urlencode({"ServiceKey": KEY, "stdrDate": TODAY, "bsnmNo": bizno,
                                "numOfRows": 10, "pageNo": 1})
    # 네트워크 시간 초과 같은 일시 오류는 몇 번 다시 시도한다.
    for i in range(3):
        try:
            with urllib.request.urlopen(f"{URL}?{q}", timeout=30, context=CTX) as r:
                root = ET.fromstring(r.read())
            break
        except OSError:
            if i == 2:
                raise
            time.sleep(5 * (i + 1))
    code = root.findtext(".//resultCode")
    # 확인서가 없는 업체는 코드 90 "매칭데이터가 존재하지 않습니다"로 온다(여성기업 아님).
    if code == "90" and "매칭데이터가 존재하지 않습니다" in (root.findtext(".//resultMsg") or ""):
        return []
    if code not in ("00", "0", None) or root.find(".//returnReasonCode") is not None:
        raise RuntimeError(ET.tostring(root, encoding="unicode")[:300])
    certs = [{c.tag: c.text for c in it} for it in root.iter("item")]
    return certs


for n, b in enumerate(biznos[:LIMIT], 1):
    try:
        cache[b] = query(b)
    except Exception as e:
        print("중단:", b, e, flush=True)
        break
    if n % 50 == 0:
        json.dump(cache, open(cache_path, "w"), ensure_ascii=False)
        print("조회", n, flush=True)
    time.sleep(0.1)
json.dump(cache, open(cache_path, "w"), ensure_ascii=False)

remaining = len(all_biznos - invalid - set(cache))
rows = {}  # 같은 상품코드가 details에 여러 줄이면 마지막 줄 하나만 싣는다.
for d in details:
    b = (d.get("businessNumber") or "").replace("-", "").strip()
    certs = cache.get(b) or []
    if not certs:
        continue
    it = items[d["code"]]
    c = certs[0]
    rows[d["code"]] = {
        # 고향사랑e음 상품명 일부는 &lt; 같은 HTML 기호로 와서 원래 문자로 바꿔 둔다.
        "상품코드": d["code"], "상품명": html.unescape(it["itemName"]), "지자체": it["locgovNm"],
        "분류": d.get("groupName"), "하위분류": d.get("categoryName"), "기부금액": it["salePrice"],
        "업체명": d.get("companyName"), "사업자등록번호": d.get("businessNumber"),
        "인증기관": c.get("issuInstt"), "확인서유효시작": c.get("validPdBeginDe"),
        "확인서유효만료": c.get("validPdEndDe"),
        "상품링크": f"https://ilovegohyang.go.kr/items/details.html?code={d['code']}",
        "이미지": f"https://ilovegohyang.go.kr{it['itemImage']}" if it.get("itemImage") else "",
    }
rows = list(rows.values())
out = os.path.join(DATA, "women_business_items.csv")
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["상품코드"])
    w.writeheader(); w.writerows(rows)
total_sellers = len(cache) + remaining
site = os.path.join(DATA, "..")
os.makedirs(site, exist_ok=True)
json.dump({
    "meta": {"stdrDate": TODAY, "totalItems": len(items), "totalSellers": total_sellers,
             "checkedSellers": len(cache),
             "womenSellers": sum(1 for v in cache.values() if v)},
    "rows": rows,
}, open(os.path.join(site, "data.json"), "w"), ensure_ascii=False)
with open(os.path.join(site, "women_business_items.csv"), "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["상품코드"])
    w.writeheader(); w.writerows(rows)
print(f"여성기업 상품 {len(rows)}개 → {out} / 남은 미조회 사업자번호 {remaining}", flush=True)
