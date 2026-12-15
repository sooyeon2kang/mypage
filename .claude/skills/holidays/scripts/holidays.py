#!/usr/bin/env python3
"""
여행 기간 공휴일 확인 (Nager.Date API · 키 불필요)

사용 예:
    python3 holidays.py ES 2027-02-24 2027-03-10                 # 스페인 전체 + 지역 공휴일
    python3 holidays.py ES 2027-02-24 2027-03-10 --regions AN,CT,IB,MD
    python3 holidays.py KR 2027-02-01 2027-02-28                 # 한국 (연휴 확인)
    python3 holidays.py --regions-help ES                        # 지역 코드 목록 보기

지역 코드 예 (스페인): AN 안달루시아(세비야·그라나다·말라가·론다), CT 카탈루냐(바르셀로나),
                      IB 발레아레스(마요르카), MD 마드리드
※ 시(市) 단위 지역 축일(예: 바르셀로나 라 메르세)은 API에 없으니 따로 확인한다.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import date, timedelta

BASE = "https://date.nager.at/api/v3"
DOW = "월화수목금토일"


def get(path):
    for attempt in range(4):
        try:
            req = urllib.request.Request(f"{BASE}/{path}", headers={"User-Agent": "holidays-skill"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return json.loads(r.read().decode("utf-8"))
        except (urllib.error.URLError, ConnectionError, TimeoutError) as e:
            if attempt < 3:
                time.sleep(1.5 * (attempt + 1))
                continue
            sys.exit(f"❌ 공휴일 조회 실패: {getattr(e, 'reason', e)} (date.nager.at 접속 허용 여부 확인)")


def main():
    p = argparse.ArgumentParser(description="여행 기간 공휴일 확인")
    p.add_argument("country", help="국가 코드 (ES, KR, PT, FR, IT ...)")
    p.add_argument("start", nargs="?", help="시작일 YYYY-MM-DD")
    p.add_argument("end", nargs="?", help="종료일 YYYY-MM-DD")
    p.add_argument("--regions", default="", help="지역 코드 콤마 구분 (예: AN,CT,IB). 비우면 전 지역")
    p.add_argument("--regions-help", action="store_true", help="해당 국가 공휴일에 나오는 지역 코드 목록")
    a = p.parse_args()
    cc = a.country.upper()

    if a.regions_help:
        y = date.today().year
        regs = sorted({c for h in get(f"PublicHolidays/{y}/{cc}") for c in (h.get("counties") or [])})
        print(f"{cc} 지역 코드: " + ", ".join(regs))
        return
    if not (a.start and a.end):
        sys.exit("시작일과 종료일을 넣어주세요 (YYYY-MM-DD)")

    s, e = date.fromisoformat(a.start), date.fromisoformat(a.end)
    want = {f"{cc}-{r.strip().upper()}" for r in a.regions.split(",") if r.strip()}
    rows = []
    for y in range(s.year, e.year + 1):
        for h in get(f"PublicHolidays/{y}/{cc}"):
            d = date.fromisoformat(h["date"])
            if not (s <= d <= e):
                continue
            counties = h.get("counties") or []
            if want and counties and not (want & set(counties)):
                continue
            rows.append((d, h, counties))

    print(f"# 📅 {cc} 공휴일 ({s} ~ {e}){' · 지역 ' + ','.join(sorted(want)) if want else ''}\n")
    if not rows:
        print("해당 기간 공휴일 없음 (시 단위 축일은 별도 확인)")
    else:
        print("| 날짜 | 요일 | 공휴일 | 적용 지역 |\n|---|---|---|---|")
        for d, h, c in sorted(rows, key=lambda x: x[0]):
            area = "전국" if not c else ", ".join(c)
            print(f"| {d} | {DOW[d.weekday()]} | {h['localName']} ({h['name']}) | {area} |")
    # 주말 겹침 안내
    print("\n※ 일요일 공휴일은 지역에 따라 월요일로 옮겨지기도 함 (API에는 옮겨진 날짜로 나옴).")
    print("※ 공휴일엔 상점·관광지 운영시간이 바뀌거나 휴무일 수 있음 → 해당 장소 공식 홈페이지 확인.")


if __name__ == "__main__":
    main()
