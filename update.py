#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub Actions 에서 실행: 오피넷 가격을 받아 _site/index.html 생성 (표준 라이브러리만 사용)
필요: 저장소 Secret 'OPINET_KEY'.  선택: hours.csv (열: 상호,영업시간)
"""
import csv, datetime as dt, json, math, os, re, sys, time, urllib.parse, urllib.request

GU = ("동구", "서구", "남구", "북구", "광산구")
BRANDS = {"SKE": "SK에너지", "GSC": "GS칼텍스", "HDO": "HD현대오일뱅크", "SOL": "S-OIL",
          "RTE": "자영알뜰", "RTX": "고속도로알뜰", "NHO": "농협알뜰", "ETC": "자가상표"}

# 가맹 주유소 대조 결과 (상생카드 2026-09-21, 온누리 2026-10-31)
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
{"name": "주남셀프주유소", "alias": [], "gu": "동구", "addr": "동구 남문로 350(월남동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "(유)매월주유소", "alias": [], "gu": "서구", "addr": "서구 회재로 845 (매월동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"타이어프로풍암점\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "(주)옥산", "alias": [], "gu": "서구", "addr": "서구 벽진동 266-1(266-6)", "s": "ok", "o": null, "station": true, "note": "같은 주소의 다른 업소 \"(주) 한솔자동차공업사\"만 온누리 등록 (주유 결제는 별개일 수 있음)"},
{"name": "(주)자연개발 옥산주유소", "alias": [], "gu": "서구", "addr": "서구 풍서우로 176(벽진동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "골든타임주유소", "alias": ["골든타임 주유소"], "gu": "서구", "addr": "서구 상무대로1206번길 3(농성동)", "s": "ok", "o": "ok", "station": true, "note": ""},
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
{"name": "운천주유소", "alias": [], "gu": "서구", "addr": "서구 상무대로 758 (마륵동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"제이에스 모터스(JS MOTORS)\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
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
{"name": "삼일윤활유", "alias": [], "gu": "남구", "addr": "남구 송암로 46(송하동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "서양새마을금고 주유소", "alias": [], "gu": "남구", "addr": "남구 독립로 140 (월산동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "송암 A주유소", "alias": ["송암a주유소"], "gu": "남구", "addr": "남구 서문대로 566(송하동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "송암b주유소", "alias": [], "gu": "남구", "addr": "남구 서문대로 483 (송하동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "신성에너지송암공단주유소", "alias": [], "gu": "남구", "addr": "남구 송암로 49 (송하동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "안전석유", "alias": [], "gu": "남구", "addr": "남구 서당골길 4 (서동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "양촌주유소", "alias": [], "gu": "남구", "addr": "남구 포충로 121 (양촌동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "에스케이(SK)남부석유", "alias": [], "gu": "남구", "addr": "남구 회서로21번길 3 (주월동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "에스케이금호석유", "alias": ["에스케이(SK)금호석유"], "gu": "남구", "addr": "남구 금화로 476(월산동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "온누리주유소", "alias": [], "gu": "남구", "addr": "남구 금화로 407 (월산동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "유창석유", "alias": [], "gu": "남구", "addr": "남구 천변좌로542번길 20 (방림동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "주식회사 우성고속관광 효천산업주유소", "alias": [], "gu": "남구", "addr": "남구 서문대로 329 (임암동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "풍암주유소", "alias": ["(주)풍암주유소"], "gu": "남구", "addr": "남구 회재로 1208 (주월동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "화력주유소", "alias": [], "gu": "남구", "addr": "남구 회재로 338 (압촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "효천주유소", "alias": [], "gu": "남구", "addr": "남구 서문대로 321 (임암동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "(주)경훈에너지", "alias": ["경훈에너지"], "gu": "북구", "addr": "북구 서하로 237 (오치동)", "s": "ok", "o": "ok", "station": true, "note": ""},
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
{"name": "신용 구도일주유소", "alias": [], "gu": "북구", "addr": "북구 임방울대로 953 (신용동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "신용주유소", "alias": [], "gu": "북구", "addr": "북구 임방울대로 959 (신용동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "에스케이 신안석유", "alias": ["에스케이신안석유"], "gu": "북구", "addr": "북구 중흥로7번길 15 (임동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "에코주유소", "alias": [], "gu": "북구", "addr": "북구 무등로 213 (신안동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "영진상사", "alias": [], "gu": "북구", "addr": "북구 하남대로 801 (운암동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "오림이사삼각그린주유소", "alias": ["주식회사 오림이사"], "gu": "북구", "addr": "북구 설죽로 421 (삼각동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "용두주유소", "alias": [], "gu": "북구", "addr": "북구 빛고을대로 652(용두동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "용전IC주유소", "alias": [], "gu": "북구", "addr": "북구 우치로 842 (용전동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "용전주유소", "alias": ["용전주유마트"], "gu": "북구", "addr": "북구 용전동 1225-9", "s": "ok", "o": "check", "station": true, "note": "두 목록의 주소 표기가 다름(상호 일치)"},
{"name": "자모셀프주유소", "alias": [], "gu": "북구", "addr": "북구 우치로 7(중흥동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "전대주유소", "alias": [], "gu": "북구", "addr": "북구 무등로 165 (신안동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "주공주유소", "alias": [], "gu": "북구", "addr": "북구 북문대로 190 (운암동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "주식회사 스피드주유소", "alias": [], "gu": "북구", "addr": "북구 설죽로 226 (용봉동)", "s": null, "o": "ok", "station": true, "note": ""},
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
{"name": "행복가득양산주유소", "alias": [], "gu": "북구", "addr": "북구 하서로 255(양산동)", "s": "ok", "o": "ok", "station": true, "note": ""},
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
{"name": "광주주유소", "alias": [], "gu": "광산구", "addr": "광산구 동곡로 422(월전동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "금호석유", "alias": [], "gu": "광산구", "addr": "광산구 송정로15번길 71 (송정동)", "s": "ok", "o": "ok", "station": false, "note": ""},
{"name": "다올주유소HD", "alias": ["다올에너지산업(주)", "다올주유소"], "gu": "광산구", "addr": "광산구 북문대로 393 (신창동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "다올주유소SK", "alias": [], "gu": "광산구", "addr": "광산구 북문대로 389 (신창동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "대천주유소", "alias": [], "gu": "광산구", "addr": "광산구 용진로 599 (산수동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "동화석유", "alias": [], "gu": "광산구", "addr": "광산구 고내상길 3 (송정동)", "s": "ok", "o": null, "station": false, "note": ""},
{"name": "마트몰주식회사송헌지점", "alias": [], "gu": "광산구", "addr": "광산구 사암로 104 (우산동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "북문대로주유소", "alias": [], "gu": "광산구", "addr": "광산구 북문대로 319 (신창동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "브이넥스 주식회사", "alias": [], "gu": "광산구", "addr": "광산구 용아로 330 (산정동)", "s": "ok", "o": "ok", "station": true, "note": ""},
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
{"name": "순양주유소", "alias": [], "gu": "광산구", "addr": "광산구 어등대로 667(소촌동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "슈퍼크린주유소", "alias": [], "gu": "광산구", "addr": "광산구 상무대로 372 (신촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "신광주주유소", "alias": [], "gu": "광산구", "addr": "광산구 목련로 372-8 (신가동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "신촌주유소", "alias": [], "gu": "광산구", "addr": "광산구 사암로 63 (신촌동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "쌍용석유", "alias": [], "gu": "광산구", "addr": "광산구 목련로 310-8 (신가동)", "s": "ok", "o": null, "station": false, "note": ""},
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
{"name": "주식회사 대근주유소", "alias": ["대근주유소"], "gu": "광산구", "addr": "광산구 북문대로 639 (수완동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"광주첨단바다낚시\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "주식회사 무진대로주유소", "alias": [], "gu": "광산구", "addr": "광산구 무진대로 80 (소촌동)", "s": null, "o": "ok", "station": true, "note": "같은 주소의 다른 업소 \"명하성타이어\"만 상생카드 등록 (주유 결제는 별개일 수 있음)"},
{"name": "주식회사 버들산업", "alias": [], "gu": "광산구", "addr": "광산구 동곡로 510 (월전동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "주식회사 성후산업 장수IC주유소", "alias": [], "gu": "광산구", "addr": "광산구 고봉로 238 (장수동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "주식회사 에이치에스에너지 장수주유소", "alias": ["주식회사 에이치에스에너지 장수셀프주유소"], "gu": "광산구", "addr": "광산구 고봉로 239 (장수동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "주식회사 평산주유소", "alias": [], "gu": "광산구", "addr": "광산구 연산동 59-21번지", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "진영주유소", "alias": [], "gu": "광산구", "addr": "광산구 송도로 292 (송정동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "천지주유소", "alias": [], "gu": "광산구", "addr": "광산구 영광로 3270 (삼거동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "첨단현대주유소", "alias": ["첨단태양주유소"], "gu": "광산구", "addr": "광산구 비아동원촌길 89 (비아동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "푸른솔주유소", "alias": [], "gu": "광산구", "addr": "광산구 고봉로 905 (광산동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "프라임 주유소", "alias": [], "gu": "광산구", "addr": "광산구 목련로 216 (운남동)", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "하남현대주유소", "alias": [], "gu": "광산구", "addr": "광산구 안청동 672-5, 671-4", "s": "ok", "o": null, "station": true, "note": ""},
{"name": "하진에너지(주) 하진주유소", "alias": ["하진에너지 주식회사"], "gu": "광산구", "addr": "광산구 손재로 415(오선동)", "s": "ok", "o": "ok", "station": true, "note": ""},
{"name": "한백석유첨단주유소", "alias": [], "gu": "광산구", "addr": "광산구 첨단과기로 53 (비아동)", "s": null, "o": "ok", "station": true, "note": ""},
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


def detect_key_param(key):
    """인증키 항목 이름이 키 발급 경로에 따라 code / certkey 로 달라 둘 다 시험합니다."""
    global KEY_PARAM
    for name in ("code", "certkey"):
        KEY_PARAM = name
        if opinet("avgAllPrice", key):
            print("인증 방식 확인: %s" % name)
            return
    sys.exit("code, certkey 두 방식 모두 빈 결과입니다. 오피넷에서 발급받은 일반 API 키인지, "
             "Secret OPINET_KEY 에 정확히 붙여넣었는지 확인하세요.")


def opinet(path, key, **params):
    params[KEY_PARAM] = key
    params["out"] = "json"
    url = "https://www.opinet.co.kr/api/%s.do?%s" % (path, urllib.parse.urlencode(params))
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                raw = r.read()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                text = raw.decode("cp949")
            return json.loads(text)["RESULT"]["OIL"]
        except Exception as e:
            if attempt == 2:
                # 인증키가 오류 메시지에 노출되지 않도록 예외 종류만 표시
                sys.exit("오피넷 호출 실패(%s): %s\n인터넷 연결과 인증키를 확인하세요. "
                         "맥에서 SSL 오류라면 Python 폴더의 'Install Certificates.command'를 실행하세요."
                         % (path, type(e).__name__))
            time.sleep(1.5)


def is_gwangju(addr):
    parts = (addr or "").split()
    return len(parts) > 1 and "광주" in parts[0] and parts[1] in GU


def fetch_stations(key):
    detect_key_param(key)
    ids = set()
    lat = 35.04
    while lat <= 35.29:                     # 약 6.6km 간격, 반경 5km 원으로 광주 전역 포함
        lon = 126.64
        while lon <= 127.05:
            x, y = wgs84_to_katec(lat, lon)
            for prod in ("B027", "D047"):
                for o in opinet("aroundAll", key, x=round(x, 1), y=round(y, 1),
                                radius=5000, sort=1, prodcd=prod):
                    ids.add(o["UNI_ID"])
            lon += 0.07
        lat += 0.06
    if not ids:
        sys.exit("인증은 됐지만 주유소가 한 곳도 조회되지 않았습니다.")
    print("주변 포함 %d곳 상세정보 조회 중..." % len(ids))
    out = []
    for uid in sorted(ids):
        res = opinet("detailById", key, id=uid)
        if not res:
            continue
        d = res[0]
        road, jibun = d.get("NEW_ADR") or "", d.get("VAN_ADR") or ""
        if not (is_gwangju(road) or is_gwangju(jibun)):
            continue
        price, stamp = {}, ""
        for p in d.get("OIL_PRICE") or []:
            if p.get("PRODCD") in ("B027", "D047") and p.get("PRICE"):
                price[p["PRODCD"]] = int(float(p["PRICE"]))
                stamp = max(stamp, str(p.get("TRADE_DT", "")))
        lat, lon = katec_to_wgs84(float(d["GIS_X_COOR"]), float(d["GIS_Y_COOR"]))
        out.append({"id": uid, "name": d.get("OS_NM", ""), "road": road, "jibun": jibun,
                    "tel": d.get("TEL") or "", "lat": round(lat, 6), "lon": round(lon, 6),
                    "brand": BRANDS.get(d.get("POLL_DIV_CO") or d.get("POLL_DIV_CD"), "기타"),
                    "gas": price.get("B027"), "diesel": price.get("D047"), "date": stamp,
                    "wash": d.get("CAR_WASH_YN") == "Y", "cvs": d.get("CVS_YN") == "Y"})
        time.sleep(0.05)
    return out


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
<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">
<style>
*{box-sizing:border-box}
body{margin:0;font-family:-apple-system,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;color:#1c2430;background:#f5f6f8;display:flex;flex-direction:column;height:100dvh}
header{padding:10px 14px;background:#fff;border-bottom:1px solid #e1e4e9}
h1{font-size:17px;margin:0 0 8px}
.bar{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
select,button,input[type=search],label.chk{font:inherit;font-size:13px;padding:6px 9px;border:1px solid #cfd4dc;border-radius:8px;background:#fff;color:inherit}
#info{font-size:12px;color:#667085;margin-top:6px}
#demo{background:#fff3cd;color:#7a5b00;padding:6px 14px;font-size:13px;font-weight:600}
main{flex:1;display:flex;min-height:0}
#map{flex:1;background:#e8eaed}
#list{width:370px;overflow:auto;padding:8px;background:#f5f6f8}
.card{background:#fff;border:1px solid #e1e4e9;border-radius:10px;padding:10px 12px;margin-bottom:8px;cursor:pointer}
.card.best{border:2px solid #1769e0}
.name{font-weight:700;font-size:14px}
.sub{font-size:12px;color:#667085;margin-top:3px}
.price{display:flex;gap:14px;margin:6px 0 2px;font-size:13px}
.price b{font-size:17px}
.tag{display:inline-block;font-size:11px;padding:1px 6px;border-radius:5px;margin-right:4px;margin-top:4px}
.s{background:#e3f0ff;color:#0b4fb3}.o{background:#ffe9dc;color:#a3400c}.w{background:#fff3cd;color:#7a5b00}.g{background:#e2f5e6;color:#186a2b}.c{background:#eceef1;color:#555}
.pin{background:#fff;border:2px solid #1769e0;border-radius:8px;font-size:12px;font-weight:700;text-align:center;white-space:nowrap;padding:1px 4px;box-shadow:0 1px 4px #0004}
a{color:#1769e0;text-decoration:none}
footer{font-size:11px;color:#667085;padding:5px 12px;background:#fff}
#stale{background:#fde2e1;color:#912018;padding:6px 14px;font-size:13px}
@media(max-width:760px){main{flex-direction:column}#map{flex:none;height:44dvh}#list{width:100%;flex:1}}
</style></head><body>
<header><h1>⛽ 광주 상생카드 · 디지털 온누리 주유소</h1>
<div class="bar">
<select id="pay"><option value="both">두 결제수단 모두</option><option value="s">상생카드</option><option value="o">디지털 온누리</option><option value="any">둘 중 하나라도</option></select>
<select id="fuel"><option value="gas">휘발유</option><option value="diesel">경유</option></select>
<select id="gu"><option value="">전체 자치구</option></select>
<select id="sort"><option value="price">가격순</option><option value="dist">거리순</option></select>
<label class="chk"><input type="checkbox" id="open"> 지금 영업중</label>
<button id="me">📍 내 위치</button>
<input id="q" type="search" placeholder="상호·도로명 검색">
</div><div id="info"></div></header>
<div id="demo" hidden>미리보기용 가상 데이터입니다. 상호·가격·위치·가맹 여부 모두 실제가 아닙니다.</div>
<div id="stale" hidden>가격 갱신이 하루 넘게 멈췄습니다. GitHub의 Actions 탭을 확인하세요.</div>
<main><div id="map"></div><div id="list"></div></main>
<footer>가격·위치: 한국석유공사 오피넷 · 가맹: 상생카드 2026-09-21, 온누리 2026-10-31 기준 · 주유 전 결제 가능 여부를 확인하세요.</footer>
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

function render(fit) {
  const pay = $("pay").value, fuel = $("fuel").value, gu = $("gu").value;
  const rows = DB.stations.filter(s =>
    (pay === "both" ? s.s && s.o : pay === "s" ? s.s : pay === "o" ? s.o : true) &&
    (!gu || guOf(s) === gu) && (!$("q").value.trim() || (s.name + " " + s.road).toLowerCase().includes($("q").value.trim().toLowerCase())) && (!$("open").checked || isOpen(s.hours) === true));
  rows.sort($("sort").value === "dist" && here ? (a,b) => (a.lat ? km(a) : 1e9)-(b.lat ? km(b) : 1e9) : (a,b) => (a[fuel]||1e9)-(b[fuel]||1e9));
  const prices = rows.map(s => s[fuel]).filter(Boolean), low = Math.min(...prices);
  const avg = prices.length ? Math.round(prices.reduce((a,b)=>a+b,0)/prices.length) : 0;
  $("info").textContent = `${rows.length}곳` + (avg ? ` · 평균 ${won(avg)} · 최저 ${won(low)}` : "") + ` · 생성 ${DB.generated}`;
  $("list").innerHTML = rows.length ? "" : '<div class="card">조건에 맞는 주유소가 없습니다.</div>';
  if (map) { layer.clearLayers(); marks = {}; }
  rows.forEach(s => {
    const op = isOpen(s.hours);
    const tag = (v, cls, label) => v ? `<span class="tag ${v === "check" ? "w" : cls}">${label}${v === "check" ? " (확인 필요)" : ""}</span>` : "";
    const html = `<div class="name">${esc(s.name)} <span class="sub">${esc(s.brand)}</span></div>
      <div class="price"><span>휘발유 <b>${won(s.gas)}</b></span><span>경유 <b>${won(s.diesel)}</b></span></div>
      <div>${tag(s.s,"s","상생카드")}${tag(s.o,"o","디지털 온누리")}
        <span class="tag ${op === true ? "g" : "c"}">${op === true ? "영업중" : op === false ? "영업종료" : "시간 미확인"}</span>
        ${s.wash ? '<span class="tag c">세차</span>' : ""}${s.cvs ? '<span class="tag c">편의점</span>' : ""}</div>
      <div class="sub">영업시간: ${esc(s.hours || "미입력")}${here && s.lat ? " · " + km(s).toFixed(1) + "km" : ""}</div>
      <div class="sub">${esc(s.road || s.jibun)}</div>${s.note ? `<div class="sub">※ ${esc(s.note)}</div>` : ""}${s.lat ? "" : '<div class="sub">오피넷 가격 정보를 연결하지 못했습니다.</div>'}
      <div class="sub">${s.tel ? `<a href="tel:${esc(s.tel)}">${esc(s.tel)}</a> · ` : ""}<a target="_blank" rel="noopener" href="https://map.kakao.com/link/search/${encodeURIComponent("광주 " + s.name)}">카카오맵</a> · <a target="_blank" rel="noopener" href="https://map.naver.com/p/search/${encodeURIComponent("광주 " + s.gu + " " + s.name)}">네이버지도</a> · 가격기준 ${esc(s.date || "-")}</div>`;
    const el = document.createElement("div");
    el.className = "card" + (s[fuel] === low ? " best" : "");
    el.innerHTML = html;
    el.onclick = e => { if (e.target.tagName !== "A" && map && s.lat) { map.setView([s.lat,s.lon], 15); marks[s.id].openPopup(); } };
    $("list").appendChild(el);
    if (map && s.lat) marks[s.id] = L.marker([s.lat,s.lon], {icon: L.divIcon({className:"", iconSize:[52,22], iconAnchor:[26,11],
      html:`<div class="pin">${s[fuel] ? s[fuel].toLocaleString() : "-"}</div>`})}).bindPopup(html).addTo(layer);
  });
  const pts = rows.filter(s => s.lat).map(s => [s.lat,s.lon]);
  if (map && fit && pts.length) map.fitBounds(pts, {padding:[30,30], maxZoom:14});
}
["pay","fuel","gu","sort","open"].forEach(id => $(id).onchange = () => {
  if (id === "sort" && $("sort").value === "dist" && !here) return $("me").click();
  render(id === "pay" || id === "gu");
});
$("q").oninput = () => render(false);
$("me").onclick = () => navigator.geolocation ? navigator.geolocation.getCurrentPosition(p => {
  here = [p.coords.latitude, p.coords.longitude]; $("sort").value = "dist"; render(false);
  if (map) { L.circleMarker(here, {radius:8, color:"#d92d20"}).addTo(map); map.setView(here, 14); }
}, () => alert("위치 권한을 허용해 주세요.")) : alert("위치 기능을 지원하지 않습니다.");
render(true);
</script></body></html>
"""


def merge_status(values):
    return "ok" if "ok" in values else "check" if "check" in values else None


def combine(stations):
    """오피넷 주유소에 가맹 정보를 붙인다. 연결 안 된 가맹 주유소도 목록에는 남긴다."""
    used, out = set(), []
    for s in stations:
        keys = addr_keys(s["road"]) | addr_keys(s["jibun"])
        hits = [i for i, m in enumerate(MERCHANTS) if keys & addr_keys(m["gu"] + " " + m["addr"].split(" ", 1)[1])]
        by_name = False
        if not hits:
            gus = {k[0] for k in keys}
            sn = norm_name(s["name"])
            hits = [i for i, m in enumerate(MERCHANTS) if len(sn) > 1 and m["gu"] in gus
                    and sn in [norm_name(n) for n in [m["name"]] + m["alias"]]]
            by_name = bool(hits)
        if not hits:
            continue
        used.update(hits)
        ms = [MERCHANTS[i] for i in hits]
        s["gu"] = ms[0]["gu"]
        for code in ("s", "o"):
            s[code] = merge_status([m[code] for m in ms])
            if by_name and s[code]:
                s[code] = "check"
        if not (s["s"] or s["o"]):
            continue
        s["note"] = " / ".join(sorted({m["note"] for m in ms if m["note"]}))
        out.append(s)
    for i, m in enumerate(MERCHANTS):
        if i not in used and m["station"] and (m["s"] or m["o"]):
            out.append({"id": "m%d" % i, "name": m["name"], "gu": m["gu"], "road": m["addr"], "jibun": "",
                        "tel": "", "brand": "", "lat": None, "lon": None, "gas": None, "diesel": None,
                        "date": "", "wash": False, "cvs": False, "s": m["s"], "o": m["o"], "note": m["note"]})
    return out


def add_hours(stations):
    hours = {}
    if os.path.exists("hours.csv"):
        with open("hours.csv", encoding="utf-8-sig", newline="") as f:
            hours = {norm_name(r.get("상호", "")): (r.get("영업시간") or "").strip() for r in csv.DictReader(f)}
    for s in stations:
        s["hours"] = hours.get(norm_name(s["name"]), "")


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
        sys.exit("가격이 연결된 곳이 없어 사이트를 갱신하지 않습니다.")
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    data = {"demo": False, "generated": now.strftime("%Y-%m-%d %H:%M"),
            "stamp": int(now.timestamp() * 1000), "stations": stations}
    os.makedirs("_site", exist_ok=True)
    with open("_site/index.html", "w", encoding="utf-8") as f:
        f.write(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))


if __name__ == "__main__":
    main()
