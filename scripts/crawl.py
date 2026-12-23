"""고향사랑e음 답례품 전체 목록 + 상품별 판매자 사업자번호 수집.
개인 연락처(담당자명, 휴대폰, 이메일)는 저장하지 않는다."""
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
items = json.load(open(list_path))

det_path = os.path.join(OUT, "details.jsonl")
done = set()
if os.path.exists(det_path):
    done = {json.loads(l)["code"] for l in open(det_path)}
todo = [it["itemUserCode"] for it in items if it["itemUserCode"] not in done]
print("details todo", len(todo), flush=True)


def fetch(code):
    try:
        d = get(f"{BASE}/api/item/{code}")
    except Exception as e:
        return {"code": code, "error": str(e)}
    s = d.get("seller") or {}
    bc = (d.get("breadcrumbs") or [{}])[0]
    time.sleep(0.25)
    return {
        "code": code,
        "sellerId": s.get("sellerId"),
        "companyName": s.get("companyName"),
        "representativeName": s.get("representativeName"),
        "businessNumber": s.get("businessNumber"),
        "groupName": bc.get("groupName"),
    }


with open(det_path, "a") as f, ThreadPoolExecutor(4) as ex:
    for n, row in enumerate(ex.map(fetch, todo), 1):
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        if n % 500 == 0:
            f.flush()
            print("details", n, "/", len(todo), flush=True)
print("DONE", flush=True)
