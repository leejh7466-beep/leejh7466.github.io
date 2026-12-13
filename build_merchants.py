# -*- coding: utf-8 -*-
"""광주상생카드·디지털온누리 전체 가맹점 목록 페이지를 만든다.
   하루 1회 오피넷 갱신과 무관하게, 자료가 새로 나올 때만 다시 실행한다."""
import collections, glob, gzip, json, os, re, sys
import openpyxl
import gas_map as g

GU = ["동구", "서구", "남구", "북구", "광산구"]
FILE = {"동구": "dong", "서구": "seo", "남구": "nam", "북구": "buk", "광산구": "gwangsan"}
BIG = [
    ("자동차", r"자동차|카센|주유|세차|타이어|정비|렌트|오토바이|차량|모터|주차"),
    ("의료·약국", r"병원|의원|한의|약국|치과|보건|의료|의약|한약|조산|수의"),
    ("학원·교육", r"학원|교육|교습|유치원|유아원|어린이집|독서실|학습|보육|강습"),
    ("미용·목욕", r"미용|이용원|이용실|피부|네일|에스테|사우나|목욕|화장품|이발|헤어|안마|마사지"),
    ("카페·간식", r"커피|제과|빵|아이스크림|음료|떡|과자|스넥|분식|차류|다방"),
    ("음식점", r"한식|중식|중국식|일식|일본|서양|양식|음식|갈비|고기|정육식당|치킨|닭|횟집|회집|식당|뷔페|탕|국수|면류|피자|햄버거|패스트|도시락|주점|호프|술집|유흥|단체급식|출장|배달"),
    ("마트·식품", r"슈퍼|마트|편의점|농축수산|농산|수산|축산|청과|정육|식품|쌀|곡물|반찬|건강원|건강식품|주류|홍삼|인삼|젓갈|김치|가공식품|제조|미곡|건어물|건강식|젓갈"),
    ("의류·잡화", r"의류|정장|캐주얼|아동복|내의|한복|신발|가방|피혁|시계|귀금속|안경|악세|스포츠|레져용품|완구|문구|서적|도서|가구|침구|커튼|주방|그릇|철물|공구|전기|전자|가전|컴퓨터|통신기기|핸드폰|자전거|꽃|화원|애완|사료|비료|종묘|페인트|건재|인테리어|조명|도배|유리|타일|기타소매|가정용품|생활용품|잡화|카페트|커텐|커튼|천막|지물|건축자재|건재|보일러|펌프|냉열|공예|민예|맞춤복"),
    ("여가·숙박", r"숙박|모텔|호텔|펜션|여관|여행|관광|노래|당구|볼링|헬스|골프|수영|스크린|레저|레져|공연|극장|영화|오락|게임|피씨|PC|낚시|승마|스키|체육|찜질"),
    ("생활·서비스", r"세탁|수선|수리|인쇄|사진|부동산|이사|택배|운송|통신|보험|사무|복지|장례|예식|화원|대행|서비스|용역|관리|상권"),
]


def big_cat(name):
    for label, pat in BIG:
        if re.search(pat, name):
            return label
    return "기타"


def load():
    """상생(엑셀)·온누리(CSV) 가맹점을 구별로 모아 같은 가게는 하나로 합친다."""
    xlsx = sorted(glob.glob("/mnt/user-data/uploads/*.xlsx"))[-1]
    ws = openpyxl.load_workbook(xlsx, read_only=True).active
    out = collections.defaultdict(dict)          # 구 -> 열쇠 -> 가게
    stat = collections.Counter()

    def put(gu, name, addr, cat, pay, market=""):
        if gu not in GU or not name or name == "None":
            return
        addr = clean_addr(addr)
        if not addr:
            return
        keys = g.addr_keys(gu + " " + addr)
        key = (sorted(keys)[0] if keys else addr, g.norm_name(name))
        cur = out[gu].get(key)
        if cur:
            cur["pay"] |= pay
            cur["market"] = cur["market"] or market
            if len(name) > len(cur["name"]):
                cur["name"] = name
            return
        out[gu][key] = {"name": name, "addr": addr, "cat": cat, "pay": pay, "market": market}
        stat[gu] += 1

    for r in list(ws.iter_rows(values_only=True))[1:]:
        put(str(r[0] or "").strip(), str(r[1] or "").strip(), str(r[3] or ""),
            str(r[2] or "").replace(" ", ""), 1)
    csvs = sorted(glob.glob("/mnt/user-data/uploads/*.csv"))
    for r in g.read_csv(csvs[-1]):
        if r["시군구"] in GU and "광주" in r["주소"] and r["디지털형 가맹 여부"] == "Y":
            cat = (r["취급품목"] or "").split(",")[0].strip() or r["업종"]
            put(r["시군구"], r["가맹점명"].strip(), r["주소"], cat, 2,
                r["소속 시장명(또는 상점가)"].strip())
    return out, stat


def clean_addr(addr):
    """'전남광주통합특별시 서구 상무대로 758,(마륵동)' -> '상무대로 758 (마륵동)'"""
    a = re.sub(r"^\s*(전남|전라남도)?\s*광주(광역시|통합특별시)?\s*", "", addr or "")
    a = re.sub(r"^(%s)\s*" % "|".join(GU), "", a)
    a = re.sub(r",[^()]*(?=\()", " ", a)
    return re.sub(r"\s+", " ", a.replace(",", " ")).strip(" ,.")


def write_data(out):
    os.makedirs("static/data", exist_ok=True)
    total = 0
    for gu, shops in out.items():
        cats = sorted({s["cat"] for s in shops.values()})
        ci = {c: i for i, c in enumerate(cats)}
        bigs = sorted({big_cat(c) for c in cats})
        bi = {b: i for i, b in enumerate(bigs)}
        rows = sorted(shops.values(), key=lambda s: (s["addr"], s["name"]))
        data = {"gu": gu, "cats": cats, "bigs": bigs,
                "big": [bi[big_cat(c)] for c in cats],
                "m": [[s["name"], s["addr"], ci[s["cat"]], s["pay"], s["market"]] for s in rows]}
        path = "static/data/%s.json" % FILE[gu]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        total += len(rows)
        print("%-4s %6d곳  %5.1fKB(gzip %4.1fKB)  업종 %d" %
              (gu, len(rows), os.path.getsize(path) / 1024,
               len(gzip.compress(open(path, "rb").read(), 9)) / 1024, len(cats)))
    print("합계 %d곳" % total)
    return total


if __name__ == "__main__":
    os.chdir(sys.argv[1] if len(sys.argv) > 1 else ".")
    data, stat = load()
    write_data(data)
