"""고향사랑e음 답례품 전체 목록 + 상품별 판매자 사업자번호·분류 수집.
개인 연락처(담당자명, 휴대폰, 이메일)는 저장하지 않는다.
사용: python3 -I crawl.py <data_dir> [--refresh <data.json>]
--refresh를 주면 그 data.json에 있는 상품만 상세를 다시 받아 details.jsonl의 해당 행을 바꾼다."""
import json, os, ssl, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = "https://ilovegohyang.go.kr"
OUT = sys.argv[1]
UA = {"User-Agent": "Mozilla/5.0"}
CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem")


def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30, context=CTX) as r:
                return json.load(r)
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


list_path = os.path.join(OUT, "items.json")
if not os.path.exists(list_path):
    items, page = [], 1
    while True:
        d = get(f"{BASE}/api/item/list/list-new?page={page}&itemsPerPage=500&sortType=&keyword=&searchGbn=")
        items += d["content"]
        print("list page", page, "/", d["totalPages"], flush=True)
        if page >= d["totalPages"]:
            break
        page += 1
        time.sleep(0.5)
    json.dump(items, open(list_path, "w"), ensure_ascii=False)
# 목록 API가 같은 상품코드를 두 번 주는 경우가 있어 코드당 한 건만 둔다(마지막 건).
items = list({it["itemUserCode"]: it for it in json.load(open(list_path))}.values())

det_path = os.path.join(OUT, "details.jsonl")
done = set()
if os.path.exists(det_path):
    done = {json.loads(l)["code"] for l in open(det_path)}


def fetch(code):
    try:
        d = get(f"{BASE}/api/item/{code}")
    except Exception as e:
        return {"code": code, "error": str(e)}
    s = d.get("seller") or {}
    bc = (d.get("breadcrumbs") or [{}])[0]
    # 몰 사이드바의 대분류(groupName) 아래 하위 분류는 breadcrumbCategories의 첫 단계다(/api/category의 categories와 같음).
    sub = (bc.get("breadcrumbCategories") or [{}])[0]
    time.sleep(0.25)
    return {
        "code": code,
        "sellerId": s.get("sellerId"),
        "companyName": s.get("companyName"),
        "representativeName": s.get("representativeName"),
        "businessNumber": s.get("businessNumber"),
        "groupName": bc.get("groupName"),
        "categoryName": sub.get("categoryName"),
    }


if len(sys.argv) > 3 and sys.argv[2] == "--refresh":
    codes = sorted({r["상품코드"] for r in json.load(open(sys.argv[3]))["rows"]})
    print("details refresh", len(codes), flush=True)
    # 일시 오류면 기존 행을 두고, 몰에서 내려간 상품(400 BAD_REQUEST_NO_ITEM)은 오류 행으로 바꿔 목록에서 빠지게 한다.
    with ThreadPoolExecutor(4) as ex:
        new = {row["code"]: row for row in ex.map(fetch, codes)
               if "error" not in row or "HTTP Error 400" in row["error"]}
    gone = [c for c, row in new.items() if "error" in row]
    print("refreshed", len(new) - len(gone), "gone", gone, "failed", len(codes) - len(new), flush=True)
    rows = [json.loads(l) for l in open(det_path)]
    with open(det_path + ".tmp", "w") as f:
        for row in rows:
            f.write(json.dumps(new.get(row["code"], row), ensure_ascii=False) + "\n")
    os.replace(det_path + ".tmp", det_path)
    sys.exit()

todo = [it["itemUserCode"] for it in items if it["itemUserCode"] not in done]
print("details todo", len(todo), flush=True)


with open(det_path, "a") as f, ThreadPoolExecutor(4) as ex:
    for n, row in enumerate(ex.map(fetch, todo), 1):
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        if n % 500 == 0:
            f.flush()
            print("details", n, "/", len(todo), flush=True)
print("DONE", flush=True)
