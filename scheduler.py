"""
매일 오전 9시 트렌드 크롤링 스케줄러
- Google Trends에서 주요 키워드 데이터를 사전 크롤링하여 캐시 갱신
- app.py와 함께 백그라운드로 실행됨
"""
import threading
import time
import os
import json
from datetime import datetime, timedelta

CACHE_DIR = os.path.join(os.path.dirname(__file__), 'cache')
os.makedirs(CACHE_DIR, exist_ok=True)

CRAWL_KEYWORDS = [
    ['캠핑', '펜션', '글램핑', '카라반', '캠핑장 예약'],
    ['국내여행', '숙소 예약', '풀빌라', '애견펜션', '가족여행'],
    ['물놀이', '불멍', '바베큐', '낚시', '트레킹'],
    ['가평 캠핑', '태안 캠핑', '강원 캠핑', '제주 숙소', '경주 펜션'],
    ['봄캠핑', '여름휴가', '가을캠핑', '겨울캠핑', '벚꽃캠핑'],
]

RELATED_KEYWORDS = ['캠핑', '펜션', '글램핑', '캠핑장 예약', '국내여행']

TIMEFRAMES = ['today 3-m', 'today 12-m']


def crawl_all():
    """모든 프리셋 키워드 크롤링"""
    print(f'[SCHEDULER] {datetime.now().strftime("%Y-%m-%d %H:%M:%S")} 트렌드 크롤링 시작')

    try:
        from trends import fetch_google_trends, fetch_related_queries, _write_cache, _cache_key
    except ImportError:
        print('[SCHEDULER] trends 모듈 import 실패')
        return

    # 검색 트렌드 크롤링
    for keywords in CRAWL_KEYWORDS:
        for tf in TIMEFRAMES:
            try:
                result = fetch_google_trends(keywords, timeframe=tf)
                if result:
                    print(f'  [OK] {", ".join(keywords)} ({tf})')
                else:
                    print(f'  [SKIP] {", ".join(keywords)} ({tf}) - 데이터 없음')
                time.sleep(3)  # Google 제한 방지
            except Exception as e:
                print(f'  [ERR] {", ".join(keywords)}: {e}')
                time.sleep(5)

    # 관련 검색어 크롤링
    for kw in RELATED_KEYWORDS:
        try:
            result = fetch_related_queries(kw)
            if result:
                print(f'  [OK] 관련검색어: {kw}')
            else:
                print(f'  [SKIP] 관련검색어: {kw} - 데이터 없음')
            time.sleep(3)
        except Exception as e:
            print(f'  [ERR] 관련검색어 {kw}: {e}')
            time.sleep(5)

    print(f'[SCHEDULER] 크롤링 완료')


def _seconds_until_next_9am():
    """다음 오전 9시까지 남은 초"""
    now = datetime.now()
    target = now.replace(hour=9, minute=0, second=0, microsecond=0)
    if now >= target:
        target += timedelta(days=1)
    return (target - now).total_seconds()


def scheduler_loop():
    """매일 오전 9시에 크롤링 실행하는 무한 루프"""
    # 첫 실행: 캐시가 비어있으면 즉시 실행
    cache_files = [f for f in os.listdir(CACHE_DIR) if f.endswith('.json')] if os.path.exists(CACHE_DIR) else []
    if len(cache_files) == 0:
        print('[SCHEDULER] 캐시 비어있음 - 초기 크롤링 실행')
        crawl_all()

    while True:
        wait_seconds = _seconds_until_next_9am()
        hours = int(wait_seconds // 3600)
        minutes = int((wait_seconds % 3600) // 60)
        print(f'[SCHEDULER] 다음 크롤링까지 {hours}시간 {minutes}분 대기')
        time.sleep(wait_seconds)
        crawl_all()


def start_scheduler():
    """백그라운드 스레드로 스케줄러 시작"""
    t = threading.Thread(target=scheduler_loop, daemon=True)
    t.start()
    print('[SCHEDULER] 매일 오전 9시 크롤링 스케줄러 시작됨')
    return t
