#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub Actions 에서 실행: 오피넷 가격을 받아 _site/index.html 생성 (표준 라이브러리만 사용)
필요: 저장소 Secret 'OPINET_KEY'.  선택: hours.csv (열: 상호,영업시간)
"""
import base64
import gzip
import csv, datetime as dt, json, math, os, re, sys, time, urllib.parse, urllib.request

GU = ("동구", "서구", "남구", "북구", "광산구")
BRANDS = {"SKE": "SK에너지", "GSC": "GS칼텍스", "HDO": "HD현대오일뱅크", "SOL": "S-OIL",
          "RTE": "자영알뜰", "RTX": "고속도로알뜰", "NHO": "농협알뜰", "ETC": "자가상표"}

# 가맹 주유소 대조 결과 (상생카드 2026-10-06, 온누리 2026-10-31)
MERCHANTS = json.loads(r'''
[
{"name": "(유)광주개발", "alias": [], "gu": "동구", "addr": "동구 남계길 4 (내남동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "(주)대창석유 직영 동명주유소", "alias": [], "gu": "동구", "addr": "동구 필문대로 237 (동명동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "(주)대창석유직영 지산주유소", "alias": [], "gu": "동구", "addr": "동구 필문대로 219 (지산동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"지산경정비\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "(주)아승SK셀프주유소", "alias": [], "gu": "동구", "addr": "동구 필문대로153번길 3 (산수동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "동신석유", "alias": ["동신 석유"], "gu": "동구", "addr": "동구 경양로223번길 14-24 (계림동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "만국석유", "alias": [], "gu": "동구", "addr": "동구 경양로 215 (계림동)", "s": "ok", "o": null, "station": false, "note": "같은 주소의 다른 업소 \"남평부영한우식육식당 계림점\"만 온누리 등록 (주유 결제는 별개일 수 있음)"},
{"name": "에스케이(SK)만국석유", "alias": ["에스케이(sk)만국석유"], "gu": "동구", "addr": "동구 무등로 499-5 (산수동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "일등석유", "alias": [], "gu": "동구", "addr": "동구 동계천로 93 (동명동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "주남셀프주유소", "alias": [], "gu": "동구", "addr": "동구 남문로 350 (월남동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "(유)매월주유소", "alias": [], "gu": "서구", "addr": "서구 회재로 845 (매월동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"타이어프로풍암점\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "(주)옥산", "alias": [], "gu": "서구", "addr": "서구 벽진동 266-1(266-6)", "s": "ok", "o": null, "station": true, "note": "같은 주소의 다른 업소 \"(주) 한솔자동차공업사\"만 온누리 등록 (주유 결제는 별개일 수 있음)"},
{"name": "(주)자연개발 옥산주유소", "alias": [], "gu": "서구", "addr": "서구 풍서우로 176 (벽진동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "골든타임주유소", "alias": ["골든타임 주유소"], "gu": "서구", "addr": "서구 상무대로1206번길 3 (농성동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "남부오일상사", "alias": [], "gu": "서구", "addr": "서구 내방동 765-11번지", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "대광주유소", "alias": [], "gu": "서구", "addr": "서구 하남대로 556 (동천동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "대동에너지유한회사", "alias": [], "gu": "서구", "addr": "서구 회재로 783 (매월동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "대성석유", "alias": [], "gu": "서구", "addr": "서구 화개길 24-3 (매월동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "돌고개주유소", "alias": [], "gu": "서구", "addr": "서구 경열로 54 (농성동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "매월유통단지주유소", "alias": [], "gu": "서구", "addr": "서구 회재로 746 (매월동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "백일셀프오일뱅크", "alias": [], "gu": "서구", "addr": "서구 화정로 68 (쌍촌동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"오토오아시스 백일점\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "부일주유소", "alias": [], "gu": "서구", "addr": "서구 상무대로 933 (쌍촌동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "상록 주유소", "alias": [], "gu": "서구", "addr": "서구 상무대로 1180 (농성동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "서광주역주유소", "alias": [], "gu": "서구", "addr": "서구 풍서우로 152 (매월동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "시민주유소", "alias": [], "gu": "서구", "addr": "서구 눌재로 328 (세하동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "아세아오일뱅크", "alias": ["더푸른 주식회사", "더푸른주식회사"], "gu": "서구", "addr": "서구 내방로 264 (쌍촌동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "영광주유소", "alias": [], "gu": "서구", "addr": "서구 풍서우로 128 (금호동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"비앤지(BNG)\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "예향주유소", "alias": [], "gu": "서구", "addr": "서구 풍암신흥로 2 (풍암동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "우리셀프주유소", "alias": [], "gu": "서구", "addr": "서구 죽봉대로 24 (농성동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "운천주유소", "alias": [], "gu": "서구", "addr": "서구 상무대로 758 (마륵동)", "s": "ok", "o": "ok", "station": true, "note": "영업시간은 네이버지도 24시간, 다른 자료는 06:00~22:00"},
{"name": "유한회사신상무", "alias": [], "gu": "서구", "addr": "서구 운천로 170 (쌍촌동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "주식회사 아프리카주유소", "alias": [], "gu": "서구", "addr": "서구 천변좌하로 168 (치평동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "주식회사 일프로주유소", "alias": [], "gu": "서구", "addr": "서구 운천로 206 (치평동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "청정이엔지 주식회사", "alias": [], "gu": "서구", "addr": "서구 상무자유로 18 (치평동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "컨벤션주유소", "alias": [], "gu": "서구", "addr": "서구 상무대로 714 (마륵동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "풍암대림주유소", "alias": [], "gu": "서구", "addr": "서구 풍서좌로 83 (매월동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "한강주유소", "alias": [], "gu": "서구", "addr": "서구 천변좌로 6 (광천동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"성수여행사\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "(주)대창석유직영 월드컵주유소", "alias": [], "gu": "남구", "addr": "남구 금화로 412 (월산동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"SK월드컵카센타\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "(주)드림에너지/드림주유소", "alias": ["드림에너지"], "gu": "남구", "addr": "남구 대남대로 336 (월산동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "경인에너지", "alias": [], "gu": "남구", "addr": "남구 군분로169번길 7 (월산동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "경인에너지", "alias": [], "gu": "남구", "addr": "남구 월산동 924-26", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "늘푸른 주유소", "alias": [], "gu": "남구", "addr": "남구 독립로 69 (백운동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "대남로 주유소", "alias": ["대남로  주유소"], "gu": "남구", "addr": "남구 대남대로 399 (월산동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "대동주유소", "alias": ["대주에너지", "주식회사 대주에너지"], "gu": "남구", "addr": "남구 대남대로 153 (봉선동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "대원주유소", "alias": [], "gu": "남구", "addr": "남구 대남대로 329 (월산동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "대촌상주유소", "alias": [], "gu": "남구", "addr": "남구 회재로 206 (지석동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "대촌주유소", "alias": [], "gu": "남구", "addr": "남구 고싸움로 169 (지석동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "독립로주유소", "alias": [], "gu": "남구", "addr": "남구 독립로 143 (월산동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "무지개셀프주유소", "alias": [], "gu": "남구", "addr": "남구 독립로 24 (백운동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "미래주유소", "alias": [], "gu": "남구", "addr": "남구 금화로 380 (주월동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "보천상사", "alias": [], "gu": "남구", "addr": "남구 송암로24번길 20 (송하동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "삼일윤활유", "alias": [], "gu": "남구", "addr": "남구 송암로 46 (송하동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "서양새마을금고 주유소", "alias": [], "gu": "남구", "addr": "남구 독립로 140 (월산동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "송암 A주유소", "alias": ["송암a주유소"], "gu": "남구", "addr": "남구 서문대로 566 (송하동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "송암b주유소", "alias": [], "gu": "남구", "addr": "남구 서문대로 483 (송하동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "신성에너지송암공단주유소", "alias": [], "gu": "남구", "addr": "남구 송암로 49 (송하동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "안전석유", "alias": [], "gu": "남구", "addr": "남구 서당골길 4 (서동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "양촌주유소", "alias": [], "gu": "남구", "addr": "남구 포충로 121 (양촌동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "에스케이(SK)남부석유", "alias": [], "gu": "남구", "addr": "남구 회서로21번길 3 (주월동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "에스케이금호석유", "alias": ["에스케이(SK)금호석유"], "gu": "남구", "addr": "남구 금화로 476 (월산동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "온누리주유소", "alias": [], "gu": "남구", "addr": "남구 금화로 407 (월산동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "유창석유", "alias": [], "gu": "남구", "addr": "남구 천변좌로542번길 20 (방림동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "21세기주유소", "alias": ["주식회사 21세기에너지"], "gu": "남구", "addr": "남구 서문대로 697 (진월동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "주식회사 우성고속관광 효천산업주유소", "alias": [], "gu": "남구", "addr": "남구 서문대로 329 (임암동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "풍암주유소", "alias": ["(주)풍암주유소"], "gu": "남구", "addr": "남구 회재로 1208 (주월동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "화력주유소", "alias": [], "gu": "남구", "addr": "남구 회재로 338 (압촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "효천주유소", "alias": [], "gu": "남구", "addr": "남구 서문대로 321 (임암동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "(주)경훈에너지", "alias": ["경훈에너지"], "gu": "북구", "addr": "북구 서하로 237 (오치동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "(주)그린에너지", "alias": ["주식회사 중동 알라딘"], "gu": "북구", "addr": "북구 서암대로 323 (우산동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "(주)대창석유 직영 운암주유소", "alias": [], "gu": "북구", "addr": "북구 북문대로 34 (운암동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "(주)반디석유 본점", "alias": [], "gu": "북구", "addr": "북구 하남대로 819 (운암동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "(주)스피드에너지주유소", "alias": [], "gu": "북구", "addr": "북구 빛고을대로 849 (지야동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "77번가주유소", "alias": ["(주)엔씨아이 코끼주유소", "SK코끼리주유소", "코끼리주유소"], "gu": "북구", "addr": "북구 서하로 77 (매곡동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "S-OIL 망월주유소", "alias": ["CU망월주유소점"], "gu": "북구", "addr": "북구 동문대로 603 (망월동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "S-oil일곡주유소", "alias": ["(주)일곡석유"], "gu": "북구", "addr": "북구 우치로422번길 22 (삼각동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "SK경인석유", "alias": [], "gu": "북구", "addr": "북구 동문대로30번길 24 (풍향동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "SK동진석유", "alias": [], "gu": "북구", "addr": "북구 중가로85번길 28 (중흥동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "SK삼성에너지", "alias": [], "gu": "북구", "addr": "북구 탁영로15번길 10 (두암동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "SK석유에너지", "alias": ["광주석유판매협동조합"], "gu": "북구", "addr": "북구 자미로10번길 11 (신안동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "SK오치한전주유소", "alias": [], "gu": "북구", "addr": "북구 천지인로 91 (오치동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"이그린이엔지\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "경기장주유소", "alias": [], "gu": "북구", "addr": "북구 무등로 76 (임동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "광주주유소", "alias": [], "gu": "북구", "addr": "북구 빛고을대로 825 (지야동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "광주평화석유", "alias": [], "gu": "북구", "addr": "북구 면앙로89번길 27 (우산동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "도동재주유소", "alias": [], "gu": "북구", "addr": "북구 동문대로 410 (문흥동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "동부에너지주유소", "alias": [], "gu": "북구", "addr": "북구 하서로 571 (본촌동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"동서남북익스프레스\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "두암주유소", "alias": [], "gu": "북구", "addr": "북구 군왕로 103 (두암동 4,5)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "마트몰(주)더믿음가득주유소", "alias": [], "gu": "북구", "addr": "북구 하남대로 777", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "매곡주유소", "alias": [], "gu": "북구", "addr": "북구 서하로 86 (매곡동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "문화주유소", "alias": [], "gu": "북구", "addr": "북구 동문대로 299 (문흥동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "박물관주유소", "alias": [], "gu": "북구", "addr": "북구 하서로 211 (양산동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "본촌주유소", "alias": [], "gu": "북구", "addr": "북구 하서로 530 (본촌동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "북광주IC주유소", "alias": ["북광주 ic주유소"], "gu": "북구", "addr": "북구 하서로 678 (지야동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "북성주유소", "alias": [], "gu": "북구", "addr": "북구 금남로 49 (임동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "빛고을로셀프주유소", "alias": [], "gu": "북구", "addr": "북구 빛고을대로 657 (용두동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "서림주유소", "alias": [], "gu": "북구", "addr": "북구 무등로 126 (신안동 252-11,252-12,252-28)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "성실주유소", "alias": [], "gu": "북구", "addr": "북구 우치로 347 (삼각동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"주식회사 오림이사\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "세본주유소", "alias": [], "gu": "북구", "addr": "북구 용주로 21 (용봉동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "세오(주)직영 미래주유소", "alias": ["세오 주식회사"], "gu": "북구", "addr": "북구 임방울대로 979 (신용동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "스피드주유소", "alias": ["주식회사 스피드주유소"], "gu": "북구", "addr": "북구 설죽로 226 (용봉동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "신용 구도일주유소", "alias": [], "gu": "북구", "addr": "북구 임방울대로 953 (신용동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "신용주유소", "alias": [], "gu": "북구", "addr": "북구 임방울대로 959 (신용동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "에스케이 신안석유", "alias": ["에스케이신안석유"], "gu": "북구", "addr": "북구 중흥로7번길 15 (임동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "에코주유소", "alias": [], "gu": "북구", "addr": "북구 무등로 213 (신안동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "오림이사삼각그린주유소", "alias": ["주식회사 오림이사"], "gu": "북구", "addr": "북구 설죽로 421 (삼각동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "용두주유소", "alias": [], "gu": "북구", "addr": "북구 빛고을대로 652 (용두동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "용전IC주유소", "alias": [], "gu": "북구", "addr": "북구 우치로 842 (용전동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "용전주유소", "alias": ["용전주유마트"], "gu": "북구", "addr": "북구 용전동 1225-9", "s": "ok", "o": "check", "station": true, "note": "두 목록의 주소 표기가 다름(상호 일치)"},
{"name": "자모셀프주유소", "alias": [], "gu": "북구", "addr": "북구 우치로 7 (중흥동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "전대주유소", "alias": [], "gu": "북구", "addr": "북구 무등로 165 (신안동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "주공주유소", "alias": [], "gu": "북구", "addr": "북구 북문대로 190 (운암동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "주식회사 레드카펫주유소", "alias": [], "gu": "북구", "addr": "북구 용봉로 24 (신안동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "주식회사 아승클린", "alias": [], "gu": "북구", "addr": "북구 우치로 170 (용봉동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "주식회사 오씨홀딩스(동림주유소)", "alias": ["동림주유소(현대오일뱅크)"], "gu": "북구", "addr": "북구 북문대로 257 (동림동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "지산주유소", "alias": ["S-OIL지산주유소"], "gu": "북구", "addr": "북구 양산택지로 157 (본촌동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "차나라주유소", "alias": [], "gu": "북구", "addr": "북구 동문대로 138 (두암동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "천보주유소", "alias": [], "gu": "북구", "addr": "북구 우치로 812 (용전동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "첨단북광주IC주유소", "alias": [], "gu": "북구", "addr": "북구 삼소로 318 (월출동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "첨단용두주유소", "alias": [], "gu": "북구", "addr": "북구 빛고을대로 663 (용두동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "테크노파크주유소", "alias": [], "gu": "북구", "addr": "북구 삼소로 307 (월출동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "패밀리셀프주유소 주식회사", "alias": ["패밀리셀프주유소"], "gu": "북구", "addr": "북구 우치로 670 (생용동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "평화셀프주유소/주식회사 반디컴퍼니", "alias": [], "gu": "북구", "addr": "북구 경열로 257 (신안동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "플러스주유소", "alias": [], "gu": "북구", "addr": "북구 설죽로 408 (삼각동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "한일주유소", "alias": [], "gu": "북구", "addr": "북구 하서로 225 (양산동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "행복가득양산주유소", "alias": [], "gu": "북구", "addr": "북구 하서로 255 (양산동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "행복가득주유소", "alias": [], "gu": "북구", "addr": "북구 우치로 952 (용전동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "(주)대각주유소", "alias": [], "gu": "광산구", "addr": "광산구 용아로 143 (소촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "(주)더그린", "alias": [], "gu": "광산구", "addr": "광산구 동곡로 104 (하산동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "(주)명진주유소", "alias": [], "gu": "광산구", "addr": "광산구 고봉로 21 (하남동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "(주)스마일셀프주유소", "alias": [], "gu": "광산구", "addr": "광산구 고봉로 541 (주)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "(주)실크로드주유소", "alias": [], "gu": "광산구", "addr": "광산구 사암로 866 (도천동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "(주)아지산업", "alias": [], "gu": "광산구", "addr": "광산구 목련로 250 (운남동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "SK시민주유소", "alias": [], "gu": "광산구", "addr": "광산구 고봉로 249 (장수동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "㈜동행", "alias": [], "gu": "광산구", "addr": "광산구 북문대로 364-5 (신창동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "광장주유소", "alias": [], "gu": "광산구", "addr": "광산구 북문대로 907 (비아동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "광주주유소", "alias": [], "gu": "광산구", "addr": "광산구 동곡로 422 (월전동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "금호석유", "alias": [], "gu": "광산구", "addr": "광산구 송정로15번길 71 (송정동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "다올주유소HD", "alias": ["다올에너지산업(주)", "다올주유소"], "gu": "광산구", "addr": "광산구 북문대로 393 (신창동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "다올주유소SK", "alias": [], "gu": "광산구", "addr": "광산구 북문대로 389 (신창동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "대천주유소", "alias": [], "gu": "광산구", "addr": "광산구 용진로 599 (산수동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "동화석유", "alias": [], "gu": "광산구", "addr": "광산구 고내상길 3 (송정동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "마트몰주식회사송헌지점", "alias": [], "gu": "광산구", "addr": "광산구 사암로 104 (우산동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "북문대로주유소", "alias": [], "gu": "광산구", "addr": "광산구 북문대로 319 (신창동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "브이넥스 주식회사", "alias": [], "gu": "광산구", "addr": "광산구 용아로 330 (산정동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "비아도천주유소", "alias": [], "gu": "광산구", "addr": "광산구 사암로 841 (도천동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "빛고을충전소", "alias": [], "gu": "광산구", "addr": "광산구 하남대로 378 (신가동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "산월SELF주유소", "alias": [], "gu": "광산구", "addr": "광산구 북문대로 579 (수완동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "삼도주유소", "alias": [], "gu": "광산구", "addr": "광산구 삼도로 327 (도덕동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "서광상사", "alias": [], "gu": "광산구", "addr": "광산구 지죽동 439-1", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "성심주유소", "alias": [], "gu": "광산구", "addr": "광산구 사암로 865 (도천동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "송정현대주유소", "alias": [], "gu": "광산구", "addr": "광산구 송도로 104 (도산동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "송촌주유소", "alias": [], "gu": "광산구", "addr": "광산구 동곡로 656 (송촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "수완 구도일주유소", "alias": [], "gu": "광산구", "addr": "광산구 풍영로101번안길 19-2 (흑석동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"타이어마트\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "수완행복주유소", "alias": [], "gu": "광산구", "addr": "광산구 왕버들로 113 (수완동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"주식회사 은민디자인\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "수완현대주유소", "alias": [], "gu": "광산구", "addr": "광산구 임방울대로 472 (수완동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"타이어테크수완점\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "순양주유소", "alias": [], "gu": "광산구", "addr": "광산구 어등대로 667 (소촌동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "슈퍼크린주유소", "alias": [], "gu": "광산구", "addr": "광산구 상무대로 372 (신촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "신광주주유소", "alias": [], "gu": "광산구", "addr": "광산구 목련로 372-8 (신가동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "신촌주유소", "alias": [], "gu": "광산구", "addr": "광산구 사암로 63 (신촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "쌍용석유", "alias": [], "gu": "광산구", "addr": "광산구 목련로 310-8 (신가동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "어등산상주유소", "alias": [], "gu": "광산구", "addr": "광산구 무진대로 125 (소촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "어등산주유소", "alias": [], "gu": "광산구", "addr": "광산구 무진대로 68 (소촌동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "엘지석유", "alias": [], "gu": "광산구", "addr": "광산구 평동영천안길 57 (지죽동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "오일필드광산지점", "alias": [], "gu": "광산구", "addr": "광산구 동곡로 664 (송촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "우공주유소", "alias": [], "gu": "광산구", "addr": "광산구 영광로 3492 (오운동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "우이리 주유소", "alias": [], "gu": "광산구", "addr": "광산구 임방울대로 13 (우산동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "웰컴신가주유소", "alias": [], "gu": "광산구", "addr": "광산구 목련로 375 (신가동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "유한회사 동일에너지산업", "alias": [], "gu": "광산구", "addr": "광산구 동곡로 450 (월전동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "유한회사 모우리주유소", "alias": [], "gu": "광산구", "addr": "광산구 소촌로 68 (소촌동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "유한회사 우리주유소", "alias": [], "gu": "광산구", "addr": "광산구 목련로 225 (운남동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "이든랜드(주)반디석유 운남점", "alias": [], "gu": "광산구", "addr": "광산구 하남대로 364 (신가동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "이칠주유소", "alias": [], "gu": "광산구", "addr": "광산구 상무대로 378 (신촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "장덕셀프주유소", "alias": [], "gu": "광산구", "addr": "광산구 왕버들로 59 (장덕동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "전송주유소", "alias": [], "gu": "광산구", "addr": "광산구 어등대로 583 (운수동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "주식회사 대근주유소", "alias": ["대근주유소", "주식회사 대근"], "gu": "광산구", "addr": "광산구 북문대로 639 (수완동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "주식회사 무진대로주유소", "alias": [], "gu": "광산구", "addr": "광산구 무진대로 80 (소촌동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"명하성타이어\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "주식회사 버들산업", "alias": [], "gu": "광산구", "addr": "광산구 동곡로 510 (월전동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "주식회사 성후산업 장수IC주유소", "alias": [], "gu": "광산구", "addr": "광산구 고봉로 238 (장수동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "주식회사 에이치에스에너지 장수주유소", "alias": ["주식회사 에이치에스에너지 장수셀프주유소"], "gu": "광산구", "addr": "광산구 고봉로 239 (장수동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "주식회사 평산주유소", "alias": [], "gu": "광산구", "addr": "광산구 연산동 59-21번지", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "진영주유소", "alias": [], "gu": "광산구", "addr": "광산구 송도로 292 (송정동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "천지주유소", "alias": [], "gu": "광산구", "addr": "광산구 영광로 3270 (삼거동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "첨단현대주유소", "alias": ["첨단태양주유소"], "gu": "광산구", "addr": "광산구 비아동원촌길 89 (비아동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "푸른솔주유소", "alias": [], "gu": "광산구", "addr": "광산구 고봉로 905 (광산동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "하남현대주유소", "alias": [], "gu": "광산구", "addr": "광산구 안청동 672-5, 671-4", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "하진에너지(주) 하진주유소", "alias": ["하진에너지 주식회사"], "gu": "광산구", "addr": "광산구 손재로 415 (오선동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "한백석유첨단주유소", "alias": [], "gu": "광산구", "addr": "광산구 첨단과기로 53 (비아동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"마이홈케어\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "해피주유소", "alias": [], "gu": "광산구", "addr": "광산구 건재로 761 (본덕동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "현대석유", "alias": [], "gu": "광산구", "addr": "광산구 하남지실길 255-18 (산정동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "호대아름주유소", "alias": [], "gu": "광산구", "addr": "광산구 어등대로 473 (선암동)", "s": null, "o": "ok", "station": true, "note": ""}
]
''')

# ───────────── 좌표 변환 (KATEC ↔ WGS84) ─────────────
BA, BF = 6377397.155, 1 / 299.1528128          # Bessel
WA, WF = 6378137.0, 1 / 298.257223563          # WGS84
LAT0, LON0, K0, FE, FN = math.radians(38), math.radians(128), 0.9999, 400000.0, 600000.0
HELMERT = (-115.80, 474.99, 674.11, 1.16, -2.31, -1.63, 6.43)  # Bessel → WGS84


def _geo2xyz(lat, lon, a, f):
    e2 = f * (2 - f)
    n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
    return (n * math.cos(lat) * math.cos(lon), n * math.cos(lat) * math.sin(lon),
            n * (1 - e2) * math.sin(lat))


def _xyz2geo(x, y, z, a, f):
    e2 = f * (2 - f)
    p = math.hypot(x, y)
    lat = math.atan2(z, p * (1 - e2))
    for _ in range(6):
        n = a / math.sqrt(1 - e2 * math.sin(lat) ** 2)
        lat = math.atan2(z + e2 * n * math.sin(lat), p)
    return lat, math.atan2(y, x)


def _helmert(x, y, z, sign):
    tx, ty, tz, rx, ry, rz, s = [sign * v for v in HELMERT]
    rx, ry, rz = [math.radians(v / 3600) for v in (rx, ry, rz)]
    m = 1 + s * 1e-6
    return (tx + m * (x - rz * y + ry * z), ty + m * (rz * x + y - rx * z),
            tz + m * (-ry * x + rx * y + z))


def _merid(lat):
    e2 = BF * (2 - BF); e4 = e2 * e2; e6 = e4 * e2
    return BA * ((1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * lat
                 - (3 * e2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * math.sin(2 * lat)
                 + (15 * e4 / 256 + 45 * e6 / 1024) * math.sin(4 * lat)
                 - (35 * e6 / 3072) * math.sin(6 * lat))


def katec_to_wgs84(x, y):
    e2 = BF * (2 - BF); ep2 = e2 / (1 - e2)
    mu = (_merid(LAT0) + (y - FN) / K0) / (BA * (1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    p1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
          + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
          + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    c = ep2 * math.cos(p1) ** 2; t = math.tan(p1) ** 2
    n = BA / math.sqrt(1 - e2 * math.sin(p1) ** 2)
    r = BA * (1 - e2) / (1 - e2 * math.sin(p1) ** 2) ** 1.5
    d = (x - FE) / (n * K0)
    lat = p1 - (n * math.tan(p1) / r) * (
        d ** 2 / 2 - (5 + 3 * t + 10 * c - 4 * c * c - 9 * ep2) * d ** 4 / 24
        + (61 + 90 * t + 298 * c + 45 * t * t - 252 * ep2 - 3 * c * c) * d ** 6 / 720)
    lon = LON0 + (d - (1 + 2 * t + c) * d ** 3 / 6
                  + (5 - 2 * c + 28 * t - 3 * c * c + 8 * ep2 + 24 * t * t) * d ** 5 / 120) / math.cos(p1)
    lat, lon = _xyz2geo(*_helmert(*_geo2xyz(lat, lon, BA, BF), 1), WA, WF)
    return math.degrees(lat), math.degrees(lon)


def wgs84_to_katec(lat, lon):
    lat, lon = _xyz2geo(*_helmert(*_geo2xyz(math.radians(lat), math.radians(lon), WA, WF), -1), BA, BF)
    e2 = BF * (2 - BF); ep2 = e2 / (1 - e2)
    n = BA / math.sqrt(1 - e2 * math.sin(lat) ** 2)
    t = math.tan(lat) ** 2; c = ep2 * math.cos(lat) ** 2
    a = (lon - LON0) * math.cos(lat)
    x = FE + K0 * n * (a + (1 - t + c) * a ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * ep2) * a ** 5 / 120)
    y = FN + K0 * (_merid(lat) - _merid(LAT0) + n * math.tan(lat) * (
        a * a / 2 + (5 - t + 9 * c + 4 * c * c) * a ** 4 / 24
        + (61 - 58 * t + t * t + 600 * c - 330 * ep2) * a ** 6 / 720))
    return x, y


# ───────────── 오피넷 API ─────────────
KEY_PARAM = "certkey"                       # detect_key_param() 이 실제 이름을 정합니다


class ApiDown(Exception):
    """오피넷을 일시적으로 쓸 수 없는 상태(빈 응답, 점검, 호출 한도). 코드 오류와 구분한다."""


def detect_key_param(key):
    """인증키 항목 이름이 키 발급 경로에 따라 code / certkey 로 달라 둘 다 시험합니다."""
    global KEY_PARAM
    # 오피넷은 점검·한도 초과 때도 오류 문구 없이 빈 목록만 돌려주므로, 넉넉히 기다리며 다시 확인한다
    for wait in (60, 180, 300, 0):
        for name in ("code", "certkey"):
            KEY_PARAM = name
            if opinet("avgAllPrice", key):
                print("인증 방식 확인: %s" % name)
                return
        if wait:
            print("오피넷이 빈 응답입니다. %d초 후 다시 확인합니다." % wait)
            time.sleep(wait)
    raise ApiDown("오피넷이 계속 빈 응답입니다(누적 호출 %d회). 점검이나 일일 호출 한도(1,500회) "
                  "초과로 보입니다. 인증키 문제라면 이전 실행도 실패했을 것입니다." % CALLS["n"])


CALLS = {"n": 0}
LAST = {}                                   # API별 마지막 응답 앞부분(원인 파악용, 키는 가림)


def opinet(path, key, **params):
    params[KEY_PARAM] = key
    params["out"] = "json"
    url = "https://www.opinet.co.kr/api/%s.do?%s" % (path, urllib.parse.urlencode(params))
    why = ""
    for attempt in range(4):
        snippet = ""
        try:
            CALLS["n"] += 1
            with urllib.request.urlopen(url, timeout=25) as r:
                raw = r.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("cp949", "replace")
            snippet = ("길이%d " % len(text)) + " ".join(text.split())[:240].replace(key, "***")
            LAST[path] = snippet
            return json.loads(text)["RESULT"]["OIL"]
        except Exception as e:
            code = getattr(e, "code", "")
            why = "%s %s 응답:%s" % (type(e).__name__, code, snippet or "없음")
            if attempt < 3:
                time.sleep((3, 10, 30)[attempt])
    # 인증키가 노출되지 않도록 키 값은 지우고 원인만 남긴다
    raise ApiDown("오피넷 호출 실패(%s, 누적 %d회): %s" % (path, CALLS["n"], why.replace(key, "***")))


def norm_addr(addr):
    """'전남 광주 서구', '광주서구' 처럼 표기가 달라도 '광주 서구 …' 로 맞춘다. 광주가 아니면 빈 문자열"""
    m = re.match(r"(.{0,24}?)(광산구|동구|서구|남구|북구)(?![가-힣])\s*(.*)", addr or "")
    return "광주 %s %s" % (m.group(2), m.group(3)) if m and "광주" in m.group(1) else ""


def is_gwangju(addr):
    return bool(norm_addr(addr))


STATS = {"classified": 0, "max": 0, "ids": 0, "empty": 0, "retried": 0, "rejected": [], "byname": 0, "cached": 0, "detail": 0}


def fetch_stations(key):
    """주변검색(aroundAll)에는 주소가 없고 번호·상호·좌표·가격만 온다.
       광주 여부는 직전 자료(이미 광주로 확인된 곳)와 좌표로 먼저 거르고, 처음 보는 곳만 상세조회로 주소를 확인한다."""
    detect_key_param(key)
    load_prev()
    rows = {}                                   # 주유소 번호 -> {"o": 주변검색 한 건, "gas": 가격, "diesel": 가격}
    lat = 35.04
    while lat <= 35.29:                         # 약 6.6km 간격, 반경 5km 원으로 광주 전역 포함
        lon = 126.64
        while lon <= 127.05:
            x, y = wgs84_to_katec(lat, lon)
            for prod, field in (("B027", "gas"), ("D047", "diesel")):
                got = opinet("aroundAll", key, x=round(x, 1), y=round(y, 1),
                             radius=5000, sort=1, prodcd=prod)
                if not got:
                    STATS["emptycells"] = STATS.get("emptycells", 0) + 1
                if STATS.get("emptycells", 0) >= 12 and not rows:
                    raise ApiDown("주변검색(aroundAll)이 계속 빈 목록입니다(12칸 연속). 마지막 응답: %s"
                                  % LAST.get("aroundAll", "없음"))
                STATS["max"] = max(STATS["max"], len(got))
                STATS["rows"] = STATS.get("rows", 0) + len(got)
                if got and "first" not in STATS:
                    STATS["first"] = " ".join(json.dumps(got[0], ensure_ascii=False).split())[:300]
                for o in got:
                    uid = o.get("UNI_ID")
                    if not uid:
                        continue
                    r = rows.setdefault(uid, {"o": o})
                    if o.get("PRICE"):
                        try:
                            r[field] = int(float(o["PRICE"]))
                        except (TypeError, ValueError):
                            pass
            lon += 0.07
        lat += 0.06
    STATS["ids"] = len(rows)
    budget = 450 if not PREV else 150
    out = []
    for uid, r in rows.items():
        st = classify(key, uid, r["o"], budget)
        if st:
            for f in ("gas", "diesel"):
                if r.get(f):
                    st[f] = r[f]
            out.append(st)
    if not out:
        raise ApiDown("인증은 됐지만 광주 주유소가 한 곳도 조회되지 않았습니다. 마지막 응답: %s / 받은 행 %d건 / 첫 행: %s"
                      % (LAST.get("aroundAll", "없음"), STATS.get("rows", 0), STATS.get("first", "없음")))
    print("광주 %d곳 조회(전체 %d곳, 주소 새로 확인 %d곳, 다음으로 미룸 %d곳)"
          % (len(out), len(rows), STATS["classified"], STATS.get("deferred", 0)))
    fill_details(key, out)
    out += search_missing(key, out, set(rows))
    return out


OUTSIDE = set()                             # 광주가 아니라고 확인된 주유소 번호(다음 수집 때 다시 묻지 않음)
BBOX = (34.95, 35.32, 126.60, 127.08)       # 광주 둘레를 넉넉히 감싼 위도·경도 범위


def load_prev():
    """직전에 사이트에 올라간 자료를 읽어 광주로 확인된 곳·광주 밖으로 확인된 곳을 기억한다."""
    if PREV or OUTSIDE:
        return
    try:
        pub = fetch_published() or {}
        for st in pub.get("stations", []):
            if st.get("id"):
                PREV[st["id"]] = st
        OUTSIDE.update(pub.get("outside", []))
    except Exception as e:
        print("직전 자료를 읽지 못했습니다(%s). 주소를 새로 확인합니다." % type(e).__name__)


def classify(key, uid, o, budget):
    """주변검색 한 건이 광주 주유소인지 가려 자료로 만든다. 광주가 아니거나 아직 모르면 None"""
    try:
        lat, lon = katec_to_wgs84(float(o["GIS_X_COOR"]), float(o["GIS_Y_COOR"]))
    except (TypeError, ValueError, KeyError):
        return None
    k = PREV.get(uid)
    if k:                                   # 이미 광주로 확인된 곳: 주소·부가정보를 그대로 쓴다
        return {"id": uid, "name": o.get("OS_NM") or k.get("name", ""), "road": k.get("road", ""),
                "jibun": k.get("jibun", ""), "tel": k.get("tel", ""), "lat": round(lat, 6),
                "lon": round(lon, 6), "brand": BRANDS.get(o.get("POLL_DIV_CD") or o.get("POLL_DIV_CO"), "기타"),
                "gas": None, "diesel": None, "date": "", "wash": k.get("wash", False),
                "cvs": k.get("cvs", False), "known": True}
    if uid in OUTSIDE:
        return None
    if not (BBOX[0] <= lat <= BBOX[1] and BBOX[2] <= lon <= BBOX[3]):
        OUTSIDE.add(uid)
        return None
    if STATS["classified"] >= budget:
        return None                         # 이번엔 호출 수를 아끼고 다음 수집 때 확인한다
    if STATS.get("fail_streak", 0) >= 5:    # 상세조회가 계속 비면 이번엔 포기: 아는 곳 가격 갱신이 먼저
        STATS["deferred"] = STATS.get("deferred", 0) + 1
        return None
    STATS["classified"] += 1
    before = STATS["empty"]
    st = station_detail(key, uid, (0.15, 2, 0))   # 광주 밖이면 OUTSIDE 에 기록하고 None
    STATS["fail_streak"] = STATS.get("fail_streak", 0) + 1 if STATS["empty"] > before else 0
    if st:
        st["known"] = True                  # 부가정보도 방금 상세조회로 받았다
    return st


def make_station(uid, o):
    """주변검색 한 건을 주유소 자료로 바꾼다. 광주가 아니면 None"""
    road, jibun = o.get("NEW_ADR") or "", o.get("VAN_ADR") or ""
    if not (is_gwangju(road) or is_gwangju(jibun)):
        if "광주" in road + jibun:
            STATS["rejected"].append("%s | %s | %s" % (o.get("OS_NM", ""), road, jibun))
        return None
    try:
        lat, lon = katec_to_wgs84(float(o["GIS_X_COOR"]), float(o["GIS_Y_COOR"]))
    except (TypeError, ValueError, KeyError):
        return None
    return {"id": uid, "name": o.get("OS_NM", ""), "road": norm_addr(road) or road,
            "jibun": norm_addr(jibun) or jibun, "tel": "", "lat": round(lat, 6),
            "lon": round(lon, 6), "brand": BRANDS.get(o.get("POLL_DIV_CD") or o.get("POLL_DIV_CO"), "기타"),
            "gas": None, "diesel": None, "date": "", "wash": False, "cvs": False}


PREV = {}                                   # 직전 수집 결과(가격 변동 비교용)


def fill_details(key, stations, budget=40):
    """classify 에서 부가정보(전화·세차장·편의점)를 못 받은 곳만 상세조회한다."""
    used = 0
    for st in stations:
        if st.pop("known", False):
            STATS["cached"] += 1
        elif used < budget:
            used += 1
            d = station_detail(key, st["id"])
            if d:
                st["tel"], st["wash"], st["cvs"] = d["tel"], d["wash"], d["cvs"]
    STATS["detail"] = used
    print("부가정보: 이미 아는 곳 %d곳, 새로 조회 %d곳" % (STATS["cached"], used))


def station_detail(key, uid, waits=(0.15, 1.5, 5, 0)):
    # 오피넷은 빠르게 연달아 부르면 오류 없이 빈 응답을 준다. 간격을 두고 다시 묻는다
    res = None
    for wait in waits:
        res = opinet("detailById", key, id=uid)
        time.sleep(0.15)
        if res:
            if wait != 0.15:
                STATS["retried"] += 1
            break
        if wait:
            time.sleep(wait)
    if not res:
        STATS["empty"] += 1
        return None
    d = res[0]
    road, jibun = d.get("NEW_ADR") or "", d.get("VAN_ADR") or ""
    if not (is_gwangju(road) or is_gwangju(jibun)):
        if "광주" in road + jibun:
            STATS["rejected"].append("%s | %s | %s" % (d.get("OS_NM", ""), road, jibun))
        elif road or jibun:
            OUTSIDE.add(uid)                # 주소가 확인된 광주 밖 주유소: 다음부터 묻지 않는다
        return None
    price, stamp = {}, ""
    for p in d.get("OIL_PRICE") or []:
        if p.get("PRODCD") in ("B027", "D047") and p.get("PRICE"):
            price[p["PRODCD"]] = int(float(p["PRICE"]))
            stamp = max(stamp, str(p.get("TRADE_DT", "")))
    lat, lon = katec_to_wgs84(float(d["GIS_X_COOR"]), float(d["GIS_Y_COOR"]))
    return {"id": uid, "name": d.get("OS_NM", ""), "road": norm_addr(road) or road,
            "jibun": norm_addr(jibun) or jibun, "tel": d.get("TEL") or "",
            "lat": round(lat, 6), "lon": round(lon, 6),
            "brand": BRANDS.get(d.get("POLL_DIV_CO") or d.get("POLL_DIV_CD"), "기타"),
            "gas": price.get("B027"), "diesel": price.get("D047"), "date": stamp,
            "wash": d.get("CAR_WASH_YN") == "Y", "cvs": d.get("CVS_YN") == "Y"}


def search_missing(key, found, seen):
    """반경 조회에 안 나온 가맹 주유소를 상호 검색으로 다시 찾는다."""
    have = set()
    for s in found:
        have |= addr_keys(s["road"]) | addr_keys(s["jibun"])
    extra, seen = [], set(seen)
    for m in MERCHANTS:
        keys = addr_keys(m["gu"] + " " + m["addr"].split(" ", 1)[1])
        if not (m["station"] and keys) or keys & have:
            continue
        word = core_name(m["name"]).replace("주유소", "")
        if len(word) < 2:
            continue
        try:
            rows = opinet("searchByName", key, osnm=word)
        except ApiDown:                       # 검색이 막히면 더 시도하지 않고 지도는 갱신
            print("상호 검색을 쓸 수 없어 건너뜁니다.")
            break
        for r in rows:
            uid = r.get("UNI_ID")
            addr = r.get("NEW_ADR") or r.get("VAN_ADR") or ""
            if uid and uid not in seen and is_gwangju(addr):
                seen.add(uid)
                st = station_detail(key, uid)
                if st:
                    extra.append(st)
                    have |= addr_keys(st["road"]) | addr_keys(st["jibun"])
    STATS["byname"] = len(extra)
    print("상호 검색으로 추가 %d곳" % len(extra))
    return extra


# 확인된 영업시간 "자치구|도로명|번호": 시간 (참고 자료 기준). hours.csv 가 있으면 그 값이 우선
KNOWN_HOURS = {"서구|회재로|845": "24시간", "광산구|북문대로|639": "24시간", "광산구|하남대로|364": "24시간", "남구|서문대로|329": "24시간", "광산구|동곡로|104": "24시간", "남구|대남대로|336": "24시간", "북구|북문대로|34": "24시간", "남구|회재로|1208": "24시간", "광산구|북문대로|364-5": "24시간", "서구|상무대로|933": "24시간", "서구|죽봉대로|24": "24시간", "서구|풍서우로|152": "24시간", "남구|금화로|407": "24시간", "서구|상무대로|758": "24시간", "남구|대남대로|329": "24시간", "서구|천변좌로|6": "24시간", "광산구|첨단과기로|53": "24시간", "북구|무등로|213": "24시간", "광산구|사암로|865": "24시간", "광산구|무진대로|80": "24시간", "동구|남문로|350": "24시간", "북구|우치로|809": "24시간", "서구|회재로|746": "24시간", "북구|용주로|21": "24시간", "서구|운천로|206": "24시간", "광산구|용아로|330": "24시간", "북구|하남대로|819": "04:00-01:00", "북구|하남대로|777": "06:00-23:00", "북구|하서로|211": "04:00-22:30 (이후 주유기만)", "북구|서하로|77": "06:00-22:00"}
# 직접 결제해 확인한 곳 (자치구, 상호, 결제수단): 상호로 연결돼도 "확인 필요"를 붙이지 않음
VERIFIED = {("서구", "운천주유소", "o"), ("서구", "운천주유소", "s")}
ADDR_INDEX = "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"


def addr_keys(addr):
    """주소 → {(구, 도로명/동, 번호)}. 도로명주소와 지번주소 모두 처리"""
    a = re.sub(r"\(.*?\)", " ", addr or "")
    a = re.sub(r"(로|길|동|가|리),\s*(?=\d)", r"\1 ", a).split(",")[0]
    gu = next((t for t in a.split() if t in GU), None)
    if not gu:
        return set()
    a = a.split(gu, 1)[1]
    a = re.sub(r"(로)\s+(\d+번?[가-힣]?길)", r"\1\2", a)      # '상무대로 12번길' 붙이기
    keys = set()
    m = re.search(r"([가-힣][가-힣0-9·.]*?(?:번길|로|길))\s*(?:지하\s*)?(\d+(?:-\d+)?)(?![\d가-힣-])", a)
    if m:
        keys.add((gu, m.group(1), m.group(2)))
    m = re.search(r"([가-힣]+\d?(?:동|가|리))\s*(\d+(?:-\d+)?)(?:번지)?(?![\d가-힣-])", a)
    if m:
        keys.add((gu, m.group(1), m.group(2)))
    return keys


def norm_name(s):
    s = re.sub(r"\(주\)|㈜|주식회사|\(유\)|유한회사", "", s or "")
    return re.sub(r"주유소|충전소|셀프|self|[^가-힣a-z0-9]", "", s.lower())



HTML = r"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>광주 상생·온누리 주유소 지도</title>
<link rel="manifest" href="app.webmanifest">
<link rel="apple-touch-icon" href="icon-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="default">
<meta name="apple-mobile-web-app-title" content="광주주유">
<meta name="theme-color" content="#1769e0">
<script>if ("serviceWorker" in navigator) addEventListener("load", () => navigator.serviceWorker.register("sw.js").catch(() => {}));</script>
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<style>
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#1c2430;background:#f5f6f8;display:flex;flex-direction:column;height:100dvh}
header{padding:10px 14px;background:#fff;border-bottom:1px solid #e1e4e9}
h1{font-size:17px;margin:0 0 8px}
.nav{font-size:13px;margin-bottom:8px}
.nav a{display:inline-block;padding:4px 10px;border:1px solid #cfd4dc;border-radius:999px;margin-right:6px;background:#fff}
.nav a.on{background:#1769e0;border-color:#1769e0;color:#fff;font-weight:700}
.scope{display:flex;gap:6px;margin-top:8px}
.scope button{flex:1;font-size:13px;font-weight:600;padding:8px 6px;border:1px solid #cfd4dc;border-radius:8px;background:#fff;color:#667085}
.scope button.on{background:#1769e0;border-color:#1769e0;color:#fff}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
select,button,input[type=search],label.chk{font:inherit;font-size:13px;padding:6px 9px;border:1px solid #cfd4dc;border-radius:8px;background:#fff;color:inherit}
#info{font-size:12px;color:#667085;margin-top:6px}
#demo{background:#fff3cd;color:#7a5b00;padding:6px 14px;font-size:13px;font-weight:600}
main{flex:1;display:flex;min-height:0}
#map{flex:1;background:#e8eaed}
#list{width:370px;overflow:auto;padding:8px;background:#f5f6f8}
.card{background:#fff;border:1px solid #e1e4e9;border-radius:10px;padding:10px 12px;margin-bottom:8px;cursor:pointer}
.card.best{border:2px solid #1769e0}
.card{position:relative}
.fav{position:absolute;top:6px;right:6px;border:0;background:none;font-size:22px;line-height:1;padding:4px 6px;cursor:pointer;color:#c9ced6}
.fav.on{color:#f5a524}
.name{padding-right:34px}
.card:active{background:#f0f5ff}
.card{-webkit-tap-highlight-color:rgba(23,105,224,.12)}
.name{font-weight:700;font-size:14px}
.sub{font-size:12px;color:#667085;margin-top:3px}
.price{display:flex;gap:14px;margin:6px 0 2px;font-size:13px}
.price b{font-size:17px}
.up{color:#b42318;font-size:12px;font-weight:700;margin-left:3px}
.dn{color:#186a2b;font-size:12px;font-weight:700;margin-left:3px}
.tag{display:inline-block;font-size:11px;padding:1px 6px;border-radius:5px;margin-right:4px;margin-top:4px}
.s{background:#e3f0ff;color:#0b4fb3}.o{background:#ffe9dc;color:#a3400c}.w{background:#fff3cd;color:#7a5b00}.g{background:#e2f5e6;color:#186a2b}.c{background:#eceef1;color:#555}
.pin{background:#fff;border:2px solid #1769e0;border-radius:8px;font-size:12px;font-weight:700;text-align:center;white-space:nowrap;padding:1px 4px;box-shadow:0 1px 4px #0004}
.pin.ps{border-color:#1769e0}.pin.po{border-color:#c2561a}.pin.pb{border-color:#6b3fd6;background:#f3edff}
a{color:#1769e0;text-decoration:none}
footer{font-size:11px;color:#667085;padding:5px 12px;background:#fff}
#stale{background:#fde2e1;color:#912018;padding:6px 14px;font-size:13px}
@media(max-width:760px){
 body{height:auto;min-height:100dvh}
 main{flex-direction:column;flex:none}
 #map{flex:none;height:42dvh;min-height:240px;max-height:380px}
 #list{width:100%;flex:none;overflow:visible;padding:8px 10px 28px}
 select,button,input[type=search],label.chk{min-height:40px;font-size:14px}
 .bar{gap:7px}
 .card{padding:13px 14px;margin-bottom:9px}
 .name{font-size:15px}
 .sub{font-size:13px}
 .price{font-size:14px}
 .price b{font-size:19px}
 .tag{font-size:12px;padding:2px 7px}
 h1{font-size:16px}
}
</style></head><body>
<header><h1>⛽ 광주 상생카드 · 디지털 온누리 주유소</h1>
<div class="nav"><a class="on" href="./">⛽ 주유소 지도</a><a href="merchants.html">🛒 전체 가맹점</a></div>
<div class="bar">
<select id="pay"><option value="both">두 결제수단 모두</option><option value="s">상생카드</option><option value="o">디지털 온누리</option><option value="any" selected>둘 중 하나라도</option></select>
<select id="fuel"><option value="gas">휘발유</option><option value="diesel">경유</option></select>
<select id="gu"><option value="">전체 자치구</option></select>
<select id="sort"><option value="price">가격순</option><option value="dist">거리순</option></select>
<label class="chk"><input type="checkbox" id="open"> 지금 영업중</label>
<label class="chk"><input type="checkbox" id="favonly"> ★ 즐겨찾기만</label>
<button id="me">📍 내 위치</button>
<input id="q" type="search" placeholder="상호·도로명 검색">
</div>
<div class="scope"><button id="scAll" class="on">전체 목록</button><button id="scMap">지도에 보이는 곳</button></div>
<div id="info"></div><div class="sub">지도 테두리: <b style="color:#1769e0">파랑 상생</b> · <b style="color:#c2561a">주황 온누리</b> · <b style="color:#6b3fd6">보라 둘 다</b> · 영업시간은 참고용</div></header>
<div id="demo" hidden>미리보기용 가상 데이터입니다. 상호·가격·위치·가맹 여부 모두 실제가 아닙니다.</div>
<div id="stale" hidden>가격 갱신이 하루 넘게 멈췄습니다. GitHub의 Actions 탭을 확인하세요.</div>
<main><div id="map"></div><div id="list"></div></main>
<footer>가격·위치: 한국석유공사 오피넷 · 가맹: 상생카드 2026-10-06, 온누리 2026-10-31 기준 · 주유 전 결제 가능 여부를 확인하세요.</footer>
<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>
<script>
const DB = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let map = null, layer, here = null, marks = {};
if (window.L) {
  map = L.map("map").setView([35.155, 126.85], 12);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {maxZoom: 19, attribution: "© OpenStreetMap"}).addTo(map);
  layer = L.layerGroup().addTo(map);
} else $("map").textContent = "지도를 불러오지 못했습니다. 인터넷 연결을 확인하세요.";
$("demo").hidden = !DB.demo;
$("stale").hidden = Date.now() - DB.stamp < 26*3600*1000;
const guOf = s => s.gu;
["동구","서구","남구","북구","광산구"].forEach(g => $("gu").add(new Option(g, g)));

// "24시간" 또는 "06:00-23:00" → true/false, 미입력·해석불가 → null
function isOpen(h) {
  if (!h) return null;
  if (h.includes("24시")) return true;
  const m = h.match(/(\d{1,2}):(\d{2})\s*[-~]\s*(\d{1,2}):(\d{2})/);
  if (!m) return null;
  const p = new Intl.DateTimeFormat("en-GB", {timeZone:"Asia/Seoul", hour:"2-digit", minute:"2-digit", hourCycle:"h23"}).format(new Date()).split(":");
  const now = +p[0]*60 + +p[1], a = +m[1]*60 + +m[2], b = +m[3]*60 + +m[4];
  return a < b ? now >= a && now < b : now >= a || now < b;
}
const km = s => { const r = Math.PI/180, x = (s.lon-here[1])*r*Math.cos((s.lat+here[0])*r/2), y = (s.lat-here[0])*r; return Math.hypot(x,y)*6371; };
const won = v => v ? v.toLocaleString() + "원" : "-";

function fid(s) { return s.id || (s.gu + "|" + s.name); }
function loadFav() {
  try { return new Set(JSON.parse(localStorage.getItem("fav") || "[]")); } catch (e) { return new Set(); }
}
function saveFav() {
  try { localStorage.setItem("fav", JSON.stringify([...fav])); } catch (e) {}
}
let fav = loadFav();

function chg(now, before) {                         // 직전 수집가와의 차이
  if (!now || !before || now === before) return "";
  const d = now - before;
  return `<span class="${d > 0 ? "up" : "dn"}">${d > 0 ? "▲" : "▼"}${Math.abs(d)}</span>`;
}

let scope = "all";                                  // all = 전체 목록, map = 지도에 보이는 곳만
function inView(s) {
  if (scope !== "map") return true;
  if (!map || !s.lat) return false;                 // 위치를 모르는 곳은 지도 범위로 가릴 수 없다
  return map.getBounds().contains([s.lat, s.lon]);
}

function setScope(v) {
  scope = v;
  $("scAll").classList.toggle("on", v === "all");
  $("scMap").classList.toggle("on", v === "map");
  render(false);
}

function render(fit) {
  const pay = $("pay").value, fuel = $("fuel").value, gu = $("gu").value;
  const rows = DB.stations.filter(s => inView(s) &&
    (pay === "both" ? s.s && s.o : pay === "s" ? s.s : pay === "o" ? s.o : true) &&
    (!$("favonly").checked || fav.has(fid(s))) && (!gu || guOf(s) === gu) && (!$("q").value.trim() || (s.name + " " + s.road).toLowerCase().includes($("q").value.trim().toLowerCase())) && (!$("open").checked || isOpen(s.hours) === true));
  rows.sort($("sort").value === "dist" && here ? (a,b) => (a.lat ? km(a) : 1e9)-(b.lat ? km(b) : 1e9) : (a,b) => (a[fuel]||1e9)-(b[fuel]||1e9));
  rows.sort((a, b) => (fav.has(fid(b)) ? 1 : 0) - (fav.has(fid(a)) ? 1 : 0));   // 즐겨찾기를 맨 위로
  const prices = rows.map(s => s[fuel]).filter(Boolean), low = Math.min(...prices);
  const avg = prices.length ? Math.round(prices.reduce((a,b)=>a+b,0)/prices.length) : 0;
  $("info").textContent = `${rows.length}곳` + (avg ? ` · 평균 ${won(avg)} · 최저 ${won(low)}` : "") + ` · 오피넷 최종 연결 ${DB.generated}`;
  $("list").innerHTML = rows.length ? "" : '<div class="card">조건에 맞는 주유소가 없습니다.</div>';
  if (map) { layer.clearLayers(); marks = {}; }
  rows.forEach(s => {
    const op = isOpen(s.hours);
    const tag = (v, cls, label) => v ? `<span class="tag ${v === "check" ? "w" : cls}">${label}${v === "check" ? " (확인 필요)" : ""}</span>` : "";
    const html = `<div class="name">${esc(s.name)} <span class="sub">${esc(s.brand)}</span></div>
      <div class="price"><span>휘발유 <b>${won(s.gas)}</b>${chg(s.gas, s.pgas)}</span><span>경유 <b>${won(s.diesel)}</b>${chg(s.diesel, s.pdiesel)}</span></div>
      <div>${tag(s.s,"s","상생카드")}${tag(s.o,"o","디지털 온누리")}
        <span class="tag ${op === true ? "g" : "c"}">${op === true ? "영업중" : op === false ? "영업종료" : "시간 미확인"}</span>
        ${s.wash ? '<span class="tag c">세차</span>' : ""}${s.cvs ? '<span class="tag c">편의점</span>' : ""}</div>
      <div class="sub">영업시간: ${esc(s.hours || "미입력")}${here && s.lat ? " · " + km(s).toFixed(1) + "km" : ""}</div>
      <div class="sub">${esc(s.road || s.jibun)}</div>${s.note ? `<div class="sub">※ ${esc(s.note)}</div>` : ""}${s.lat ? "" : '<div class="sub">오피넷 가격 정보를 연결하지 못했습니다.</div>'}
      <button class="fav${fav.has(fid(s)) ? " on" : ""}" data-id="${esc(fid(s))}" title="즐겨찾기">${fav.has(fid(s)) ? "★" : "☆"}</button>
      <div class="sub">${s.tel ? `<a href="tel:${esc(s.tel)}">${esc(s.tel)}</a> · ` : ""}<a target="_blank" rel="noopener" href="https://map.kakao.com/link/search/${encodeURIComponent("광주 " + s.name)}">카카오맵</a> · <a target="_blank" rel="noopener" href="https://map.naver.com/p/search/${encodeURIComponent("광주 " + s.gu + " " + s.name)}">네이버지도</a></div>`;
    const el = document.createElement("div");
    el.className = "card" + (s[fuel] === low ? " best" : "");
    el.innerHTML = html;
    el.onclick = e => {
      if (e.target.tagName === "A" || !map || !s.lat) return;
      map.setView([s.lat,s.lon], 15);
      marks[s.id].openPopup();
      if (matchMedia("(max-width:760px)").matches)
        $("map").scrollIntoView({behavior: "smooth", block: "start"});
    };
    $("list").appendChild(el);
    if (map && s.lat) marks[s.id] = L.marker([s.lat,s.lon], {icon: L.divIcon({className:"", iconSize:[52,22], iconAnchor:[26,11],
      html:`<div class="pin ${s.s && s.o ? "pb" : s.s ? "ps" : "po"}">${s[fuel] ? s[fuel].toLocaleString() : "-"}</div>`})}).bindPopup(html).addTo(layer);
  });
  const pts = rows.filter(s => s.lat).map(s => [s.lat,s.lon]);
  if (map && fit && pts.length) map.fitBounds(pts, {padding:[30,30], maxZoom:14});
}
["pay","fuel","gu","sort","open","favonly"].forEach(id => $(id).onchange = () => {
  if (id === "sort" && $("sort").value === "dist" && !here) return $("me").click();
  render(id === "pay" || id === "gu");
});
$("q").oninput = () => render(false);
$("list").addEventListener("click", e => {
  const b = e.target.closest(".fav");
  if (!b) return;
  e.stopPropagation();
  const id = b.dataset.id;
  fav.has(id) ? fav.delete(id) : fav.add(id);
  saveFav();
  render(false);
});
$("scAll").onclick = () => setScope("all");
$("scMap").onclick = () => setScope("map");
if (map) map.on("moveend", () => { if (scope === "map") render(false); });
$("me").onclick = () => navigator.geolocation ? navigator.geolocation.getCurrentPosition(p => {
  here = [p.coords.latitude, p.coords.longitude]; $("sort").value = "dist"; render(false);
  if (map) { L.circleMarker(here, {radius:8, color:"#d92d20"}).addTo(map); map.setView(here, 14); }
}, () => alert("위치 권한을 허용해 주세요.")) : alert("위치 기능을 지원하지 않습니다.");
render(true);
</script></body></html>
"""


def merge_status(values):
    return "ok" if "ok" in values else "check" if "check" in values else None


def core_name(n):
    """정유사·직영 표기를 뺀 상호. 'HD현대오일뱅크㈜직영 운천주유소' → '운천주유소'"""
    n = re.sub(r"\(주\)|㈜|주식회사|\(유\)|유한회사|\s", "", n or "").upper()
    return re.sub(r"HD|현대오일뱅크|오일뱅크|SK에너지|GS칼텍스|S-?OIL|에쓰오일|직영|셀프|알뜰", "", n)


def combine(stations):
    """오피넷 주유소에 가맹 정보를 붙인다. 연결 안 된 가맹 주유소도 목록에는 남긴다."""
    index = json.loads(gzip.decompress(base64.b64decode(ADDR_INDEX)))
    mkeys = [addr_keys(m["gu"] + " " + m["addr"].split(" ", 1)[1]) for m in MERCHANTS]
    used, out, found = set(), [], []
    for s in stations:                                   # 1차: 주소 일치
        keys = addr_keys(s["road"]) | addr_keys(s["jibun"])
        hits = [i for i in range(len(MERCHANTS)) if keys & mkeys[i]]
        used.update(hits)
        found.append((s, keys, hits))
    for s, keys, hits in found:                          # 2차: 상호 일치, 3차: 주소 색인
        by_name = False
        gus = {k[0] for k in keys}
        if not hits:
            sn, sc = norm_name(s["name"]), core_name(s["name"])
            for i, m in enumerate(MERCHANTS):
                names = [m["name"]] + m["alias"]
                if i not in used and m["gu"] in gus and (
                        (len(sn) > 1 and sn in [norm_name(n) for n in names])
                        or (len(sc) >= 4 and sc in [core_name(n) for n in names])):
                    hits.append(i)
            used.update(hits)
            by_name = bool(hits)
        if hits:
            ms = [MERCHANTS[i] for i in hits]
            s["gu"] = ms[0]["gu"]
            for code in ("s", "o"):
                s[code] = merge_status([m[code] for m in ms])
                if by_name and s[code] and not any((m["gu"], m["name"], code) in VERIFIED for m in ms):
                    s[code] = "check"
            s["note"] = " / ".join(sorted({m["note"] for m in ms if m["note"]}))
        else:
            reg = [index["|".join(k)] for k in sorted(keys) if "|".join(k) in index]
            if not reg:
                continue
            s["gu"] = sorted(gus)[0]
            s["s"] = "check" if any(v[0] for v in reg) else None
            s["o"] = "check" if any(v[1] for v in reg) else None
            s["note"] = "같은 주소에 '%s'(으)로 가맹 등록 (주유 결제 여부 확인 필요)" % "', '".join(
                sorted({n for v in reg for n in v if n}))
        if s["s"] or s["o"]:
            out.append(s)
    for i, m in enumerate(MERCHANTS):
        if i not in used and m["station"] and (m["s"] or m["o"]):
            out.append({"id": "m%d" % i, "name": m["name"], "gu": m["gu"], "road": m["addr"], "jibun": "",
                        "tel": "", "brand": "", "lat": None, "lon": None, "gas": None, "diesel": None,
                        "date": "", "wash": False, "cvs": False, "s": m["s"], "o": m["o"], "note": m["note"]})
    return out


def diagnose(found, stations):
    """가격이 안 붙는 원인을 확인할 수 있게 _site/diag.txt 를 남긴다(오피넷 공개정보만)."""
    linked = {s["id"] for s in stations}
    lines = ["광주 조회 %d곳 / 전체 ID %d / 1회 조회 최대 %d건" % (len(found), STATS["ids"], STATS["max"]),
             "상호 검색 추가 %d / 부가정보 재사용 %d · 새 조회 %d / 상세정보 없음 %d / 오피넷 호출 %d회"
             % (STATS["byname"], STATS["cached"], STATS["detail"], STATS["empty"], CALLS["n"]),
             "", "[광주로 인식 못 한 주소]"] + STATS["rejected"] + ["", "[가격 미연결 가맹 주유소]"]
    lines += ["%s | %s" % (s["name"], s["road"]) for s in stations if not s["lat"]]
    lines += ["", "[가맹 목록에 연결되지 않은 오피넷 주유소]"]
    lines += ["%s | %s | %s | %s" % (f["name"], f["road"], f["jibun"], f["gas"])
              for f in found if f["id"] not in linked]
    return "\n".join(lines) + "\n"


def add_hours(stations):
    hours = {}
    if os.path.exists("hours.csv"):
        with open("hours.csv", encoding="utf-8-sig", newline="") as f:
            hours = {norm_name(r.get("상호", "")): (r.get("영업시간") or "").strip() for r in csv.DictReader(f)}
    for s in stations:
        s["hours"] = hours.get(norm_name(s["name"]), "")
        for k in sorted(addr_keys(s["road"]) | addr_keys("광주 " + s["road"])):
            if not s["hours"]:
                s["hours"] = KNOWN_HOURS.get("|".join(k), "")


def main():
    key = os.environ.get("OPINET_KEY", "").strip()
    if not key:
        sys.exit("OPINET_KEY 가 없습니다. 저장소 Settings > Secrets and variables > Actions 에 등록하세요.")
    found = fetch_stations(key)
    stations = combine(found)
    add_hours(stations)
    priced = sum(1 for s in stations if s["lat"])
    print("광주 주유소 %d곳 조회 / 가맹 %d곳 중 가격 연결 %d곳" % (len(found), len(stations), priced))
    if not priced:
        raise ApiDown("가격이 연결된 곳이 없어 사이트를 갱신하지 않습니다.")
    for st in stations:                     # 직전 수집가와 견줘 오르내림을 표시한다
        p = PREV.get(st.get("id"))
        if p:
            for f in ("gas", "diesel"):
                if p.get(f) and st.get(f) and p[f] != st[f]:
                    st["p" + f] = p[f]
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    data = {"demo": False, "generated": now.strftime("%Y-%m-%d %H:%M"),
            "stamp": int(now.timestamp() * 1000), "stations": stations, "outside": sorted(OUTSIDE)}
    write_site(data)
    with open("_site/stations.json", "w", encoding="utf-8") as f:   # 다음번 오피넷 장애 때 되살려 쓴다
        json.dump(data, f, ensure_ascii=False)
    with open("_site/diag.txt", "w", encoding="utf-8") as f:
        f.write(diagnose(found, stations))


def write_site(data):
    os.makedirs("_site", exist_ok=True)
    with open("_site/index.html", "w", encoding="utf-8") as f:
        f.write(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))


def fetch_published():
    """직전에 사이트에 올라간 주유소 자료를 가져온다."""
    url = os.environ.get("SITE_URL", "https://leejh7466-beep.github.io/leejh7466.github.io").rstrip("/")

    def grab(path):
        with urllib.request.urlopen(url + path, timeout=30) as r:
            return r.read().decode("utf-8")

    try:
        return json.loads(grab("/stations.json"))
    except Exception:
        # stations.json 을 올리기 전에 배포된 사이트라면, 페이지 안에 박힌 자료를 꺼내 쓴다
        page = grab("/index.html")
        m = re.search(r"const DB = (\{.*?\});", page, re.S)
        if not m:
            raise ValueError("직전 페이지에서 자료를 찾지 못했습니다")
        return json.loads(m.group(1).replace("<\\/", "</"))


def rebuild_from_published():
    """오피넷이 안 될 때, 직전에 올라간 가격을 그대로 다시 써서 페이지만 새로 만든다.
       화면 디자인이나 가맹점 목록 수정이 오피넷 사정에 막히지 않게 한다."""
    data = fetch_published()
    if not data or not data.get("stations"):
        raise ValueError("직전 자료가 비어 있습니다")
    write_site(data)
    with open("_site/stations.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    with open("_site/diag.txt", "w", encoding="utf-8") as f:
        f.write("오피넷을 쓸 수 없어 %s 기준 가격을 그대로 다시 올렸습니다.\n" % data.get("generated", "?"))
    print("직전 가격(%s 기준)으로 페이지를 다시 만들었습니다." % data.get("generated", "?"))


if __name__ == "__main__":
    try:
        main()
    except ApiDown as e:
        # 오피넷 쪽 사정이므로 실패로 처리하지 않는다
        print("::notice title=오피넷 사용 불가::%s" % str(e).replace("\n", " "))
        try:
            rebuild_from_published()          # 가격은 직전 것을 쓰고, 나머지 수정은 반영한다
        except Exception as e2:
            print("::notice title=갱신 건너뜀::직전 가격도 가져오지 못했습니다(%s). 사이트는 그대로 둡니다." % type(e2).__name__)
            sys.exit(75)
    except SystemExit as e:
        if isinstance(e.code, str):          # Actions 실행 화면 '주석'에 사유가 보이도록 한다
            print("::error title=주유소 지도 갱신 실패::%s" % e.code.replace("\n", " "))
        raise
