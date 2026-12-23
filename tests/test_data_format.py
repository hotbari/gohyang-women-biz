"""check_women.py가 만드는 data.json·CSV가 저장소의 예시 data.json·CSV와 같은 형식인지 확인한다.
API는 부르지 않는다: 모든 사업자번호를 캐시에 미리 넣어 조회할 것이 없게 한다.
사용: python3 -I -m unittest discover -s tests"""
import csv, json, os, subprocess, sys, tempfile, unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


class DataFormat(unittest.TestCase):
    def test_check_women_output_matches_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = os.path.join(tmp, "data")
            os.makedirs(data)
            items = [
                {"itemUserCode": "G1", "itemName": "가짜 상품 &lt;한정&gt; &amp; 세트", "itemImage": "/upload/item/G1/a_S.jpg", "locgovNm": "경상남도 산청군", "salePrice": 10000},
                {"itemUserCode": "G2", "itemName": "이미지 없는 상품", "itemImage": "", "locgovNm": "서울특별시 강동구", "salePrice": 5000},
                {"itemUserCode": "G3", "itemName": "확인서 없는 상품", "itemImage": "/upload/item/G3/c_S.jpg", "locgovNm": "부산광역시 북구", "salePrice": 3000},
            ]
            details = [{"code": "G1", "businessNumber": "111-11-11111", "companyName": "가", "groupName": "지역상품권", "categoryName": "지역사랑상품권"},
                       {"code": "G2", "businessNumber": "222-22-22222", "companyName": "나", "groupName": "가공식품", "categoryName": "김치"},
                       {"code": "G3", "businessNumber": "333-33-33333", "companyName": "다", "groupName": "수산물", "categoryName": "생선"}]
            cert = {"issuInstt": "기관", "validPdBeginDe": "20260101", "validPdEndDe": "20271231"}
            json.dump(items, open(os.path.join(data, "items.json"), "w"), ensure_ascii=False)
            open(os.path.join(data, "details.jsonl"), "w").write("\n".join(json.dumps(d, ensure_ascii=False) for d in details))
            json.dump({"1111111111": [cert], "2222222222": [cert], "3333333333": []}, open(os.path.join(data, "women_cache.json"), "w"))
            subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "check_women.py"), data],
                           env={**os.environ, "DATA_GO_KR_KEY": "unused"}, check=True, capture_output=True)

            # 결과는 data 폴더의 한 단계 위(저장소에서는 index.html과 같은 폴더)에 생긴다.
            real = json.load(open(os.path.join(tmp, "data.json")))
            sample = json.load(open(os.path.join(ROOT, "sample", "data.json")))
            self.assertEqual([r["상품코드"] for r in real["rows"]], ["G1", "G2"])
            self.assertEqual(list(real["rows"][0]), list(sample["rows"][0]))
            # 몰 사이드바처럼 대분류와 그 아래 하위 분류를 함께 싣는다.
            self.assertEqual([(r["분류"], r["하위분류"]) for r in real["rows"]], [("지역상품권", "지역사랑상품권"), ("가공식품", "김치")])
            self.assertTrue(all(r["분류"] and r["하위분류"] for r in sample["rows"]))
            # 상품명의 HTML 기호는 원래 문자로 바꿔 싣는다.
            self.assertEqual(real["rows"][0]["상품명"], "가짜 상품 <한정> & 세트")
            self.assertEqual(set(sample["meta"]) - set(real["meta"]), {"sample"})
            self.assertNotIn("sample", real["meta"])
            self.assertTrue(sample["meta"]["sample"])
            self.assertEqual(real["rows"][0]["이미지"], "https://ilovegohyang.go.kr/upload/item/G1/a_S.jpg")
            self.assertEqual(real["rows"][1]["이미지"], "")
            self.assertEqual(real["rows"][0]["상품링크"], "https://ilovegohyang.go.kr/items/details.html?code=G1")

            header = lambda p: next(csv.reader(open(p, encoding="utf-8-sig")))
            self.assertEqual(header(os.path.join(tmp, "women_business_items.csv")),
                             header(os.path.join(ROOT, "women_business_items.csv")))
            self.assertIn("하위분류", header(os.path.join(tmp, "women_business_items.csv")))

    def test_check_women_writes_each_item_code_once(self):
        # 목록 API가 같은 상품코드를 두 번 주면 details.jsonl에도 그 코드 줄이 두 번 들어간다.
        with tempfile.TemporaryDirectory() as tmp:
            data = os.path.join(tmp, "data")
            os.makedirs(data)
            items = [{"itemUserCode": c, "itemName": "상품 " + c, "itemImage": "", "locgovNm": "경상남도 산청군", "salePrice": 10000, "rnd": r}
                     for c, r in [("G1", 1), ("G2", 2), ("G1", 3)]]
            detail = lambda c: {"code": c, "businessNumber": "111-11-11111", "companyName": "가", "groupName": "지역상품권", "categoryName": "지역사랑상품권"}
            details = [detail("G1"), detail("G2"), detail("G1")]
            cert = {"issuInstt": "기관", "validPdBeginDe": "20260101", "validPdEndDe": "20271231"}
            json.dump(items, open(os.path.join(data, "items.json"), "w"), ensure_ascii=False)
            open(os.path.join(data, "details.jsonl"), "w").write("\n".join(json.dumps(d, ensure_ascii=False) for d in details))
            json.dump({"1111111111": [cert]}, open(os.path.join(data, "women_cache.json"), "w"))
            for _ in range(2):  # 다음 실행에도 중복 없이 만든다.
                subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "check_women.py"), data],
                               env={**os.environ, "DATA_GO_KR_KEY": "unused"}, check=True, capture_output=True)
                real = json.load(open(os.path.join(tmp, "data.json")))
                self.assertEqual([r["상품코드"] for r in real["rows"]], ["G1", "G2"])
                self.assertEqual(real["meta"]["totalItems"], 2)
                csv_rows = list(csv.DictReader(open(os.path.join(tmp, "women_business_items.csv"), encoding="utf-8-sig")))
                self.assertEqual([r["상품코드"] for r in csv_rows], ["G1", "G2"])


if __name__ == "__main__":
    unittest.main()
