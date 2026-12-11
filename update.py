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
{"name": "21세기주유소", "alias": ["주식회사21세기에너지"], "gu": "남구", "addr": "남구 서문대로 697 (진월동)", "s": null, "o": "ok", "station": true, "note": ""},
{"name": "운천주유소", "alias": [], "gu": "서구", "addr": "서구 상무대로 758 (마륵동)", "s": "check", "o": "ok", "station": true, "note": "상생카드: 09-21 목록에는 없으나 주유기 안내문 사진에 표기 (결제 전 확인)"},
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


STATS = {"max": 0, "ids": 0}


def fetch_stations(key):
    detect_key_param(key)
    ids = set()
    lat = 35.04
    while lat <= 35.29:                     # 약 6.6km 간격, 반경 5km 원으로 광주 전역 포함
        lon = 126.64
        while lon <= 127.05:
            x, y = wgs84_to_katec(lat, lon)
            for prod in ("B027", "D047"):
                rows = opinet("aroundAll", key, x=round(x, 1), y=round(y, 1),
                              radius=5000, sort=1, prodcd=prod)
                STATS["max"] = max(STATS["max"], len(rows))
                ids.update(o["UNI_ID"] for o in rows)
            lon += 0.07
        lat += 0.06
    if not ids:
        sys.exit("인증은 됐지만 주유소가 한 곳도 조회되지 않았습니다.")
    STATS["ids"] = len(ids)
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


# 확인된 영업시간 (자치구, 상호, 시간). hours.csv 가 있으면 그 값이 우선
KNOWN_HOURS = [("서구", "운천주유소", "24시간")]
# 직접 결제해 확인한 곳 (자치구, 상호, 결제수단): 상호로 연결돼도 "확인 필요"를 붙이지 않음
VERIFIED = {("서구", "운천주유소", "o")}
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
<select id="pay"><option value="both">두 결제수단 모두</option><option value="s">상생카드</option><option value="o">디지털 온누리</option><option value="any" selected>둘 중 하나라도</option></select>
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
             "", "[가격 미연결 가맹 주유소]"]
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
        for gu, name, value in KNOWN_HOURS:
            if not s["hours"] and s.get("gu") == gu and core_name(s["name"]) == name:
                s["hours"] = value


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
    with open("_site/diag.txt", "w", encoding="utf-8") as f:
        f.write(diagnose(found, stations))


if __name__ == "__main__":
    main()
