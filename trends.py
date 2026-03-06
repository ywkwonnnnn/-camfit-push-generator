"""
숙소 예약 시장 & 여행 트렌드 리서치 모듈
- Google Trends Korea 기반 검색 트렌드
- 시즌 캘린더 (연휴/성수기/비수기)
- 숙소 시장 동향
- 푸시 인사이트 연결
"""
import json
import os
import time
from datetime import datetime, timedelta

CACHE_DIR = os.path.join(os.path.dirname(__file__), 'cache')
os.makedirs(CACHE_DIR, exist_ok=True)
CACHE_TTL = 3600 * 24  # 24시간 (매일 오전 9시 갱신)

# ── 키워드 프리셋 ──
KEYWORD_PRESETS = {
    'camping': {
        'name': '캠핑/숙소',
        'keywords': ['캠핑', '펜션', '글램핑', '카라반', '캠핑장 예약'],
    },
    'travel': {
        'name': '여행 일반',
        'keywords': ['국내여행', '숙소 예약', '풀빌라', '애견펜션', '가족여행'],
    },
    'activity': {
        'name': '액티비티',
        'keywords': ['물놀이', '불멍', '바베큐', '낚시', '트레킹'],
    },
    'region': {
        'name': '인기 지역',
        'keywords': ['가평 캠핑', '태안 캠핑', '강원 캠핑', '제주 숙소', '경주 펜션'],
    },
    'season': {
        'name': '시즌 키워드',
        'keywords': ['봄캠핑', '여름휴가', '가을캠핑', '겨울캠핑', '벚꽃캠핑'],
    },
}

# ── 시즌 캘린더 ──
SEASON_CALENDAR = {
    1: {
        'name': '1월',
        'season': 'off',
        'season_label': '비수기',
        'holidays': ['신정 (1/1)', '설 연휴'],
        'weather': '한파, 영하권',
        'trend': '겨울캠핑, 실내 숙소, 온천',
        'push_tip': '설 연휴 예약 프로모션, 겨울 감성 캠핑 소구',
        'recommended_campaigns': ['할인/쿠폰', '시즌캠핑'],
        'demand_level': 2,
    },
    2: {
        'name': '2월',
        'season': 'off',
        'season_label': '비수기→준성수기',
        'holidays': [],
        'weather': '추위 점차 완화',
        'trend': '봄캠핑 준비, 사전예약 시작',
        'push_tip': '봄캠핑 사전예약, 얼리버드 할인',
        'recommended_campaigns': ['할인/쿠폰', '신규입점'],
        'demand_level': 3,
    },
    3: {
        'name': '3월',
        'season': 'shoulder',
        'season_label': '준성수기',
        'holidays': ['삼일절 (3/1)'],
        'weather': '봄 시작, 일교차 큼',
        'trend': '봄캠핑, 벚꽃캠핑, 봄나들이',
        'push_tip': '삼일절 연휴, 봄캠핑 시즌 오픈, 벚꽃 명소',
        'recommended_campaigns': ['시즌캠핑', '인기급상승', '위클리픽'],
        'demand_level': 5,
    },
    4: {
        'name': '4월',
        'season': 'shoulder',
        'season_label': '준성수기',
        'holidays': [],
        'weather': '따뜻, 벚꽃 만개~낙화',
        'trend': '벚꽃캠핑, 봄캠핑 절정, 가족 나들이',
        'push_tip': '벚꽃 개화시기 연동, 봄캠핑 절정 소구',
        'recommended_campaigns': ['시즌캠핑', '테마캠핑', '인기급상승'],
        'demand_level': 7,
    },
    5: {
        'name': '5월',
        'season': 'peak',
        'season_label': '최대 성수기',
        'holidays': ['어린이날 (5/5)', '어버이날 (5/8)', '석가탄신일'],
        'weather': '초여름, 야외활동 최적',
        'trend': '가족캠핑, 5월 연휴, 어린이날 캠핑',
        'push_tip': '5월 연휴 조기예약, 가족캠핑 소구, 신규입점 선점',
        'recommended_campaigns': ['인기급상승', '신규입점', '할인/쿠폰'],
        'demand_level': 9,
    },
    6: {
        'name': '6월',
        'season': 'peak',
        'season_label': '성수기',
        'holidays': ['현충일 (6/6)'],
        'weather': '초여름, 장마 시작',
        'trend': '여름 사전예약, 물놀이, 타프존',
        'push_tip': '현충일 연휴, 여름 사전예약, 우중캠핑/타프존',
        'recommended_campaigns': ['시즌캠핑', '테마캠핑', '숙박세일'],
        'demand_level': 8,
    },
    7: {
        'name': '7월',
        'season': 'peak',
        'season_label': '최대 성수기',
        'holidays': [],
        'weather': '장마 후 폭염, 본격 여름',
        'trend': '물놀이 캠핑, 계곡 캠핑, 여름휴가',
        'push_tip': '물놀이/계곡 캠핑 소구, 여름휴가 예약',
        'recommended_campaigns': ['인기급상승', '테마캠핑', '할인/쿠폰'],
        'demand_level': 10,
    },
    8: {
        'name': '8월',
        'season': 'peak',
        'season_label': '최대 성수기',
        'holidays': ['광복절 (8/15)'],
        'weather': '폭염, 열대야',
        'trend': '여름 캠핑 절정, 물놀이, 피서',
        'push_tip': '광복절 연휴, 여름 막바지 캠핑, 9월 사전예약',
        'recommended_campaigns': ['인기급상승', '숙박세일', '시즌캠핑'],
        'demand_level': 10,
    },
    9: {
        'name': '9월',
        'season': 'shoulder',
        'season_label': '준성수기',
        'holidays': ['추석 연휴'],
        'weather': '선선, 가을 시작',
        'trend': '가을캠핑, 추석연휴, 단풍',
        'push_tip': '추석 연휴 캠핑, 가을 시즌 오픈',
        'recommended_campaigns': ['시즌캠핑', '인기급상승', '위클리픽'],
        'demand_level': 7,
    },
    10: {
        'name': '10월',
        'season': 'shoulder',
        'season_label': '준성수기',
        'holidays': ['개천절 (10/3)', '한글날 (10/9)'],
        'weather': '단풍 절정, 캠핑 최적 날씨',
        'trend': '단풍 캠핑, 가을 감성, 불멍',
        'push_tip': '단풍 명소 캠핑, 가을 감성 소구, 연휴 프로모션',
        'recommended_campaigns': ['시즌캠핑', '테마캠핑', '인기급상승'],
        'demand_level': 8,
    },
    11: {
        'name': '11월',
        'season': 'off',
        'season_label': '비수기 진입',
        'holidays': [],
        'weather': '쌀쌀, 초겨울',
        'trend': '마지막 가을캠핑, 겨울 준비',
        'push_tip': '가을 막바지 캠핑, 연말/겨울 사전예약',
        'recommended_campaigns': ['할인/쿠폰', '신규입점'],
        'demand_level': 4,
    },
    12: {
        'name': '12월',
        'season': 'off',
        'season_label': '비수기',
        'holidays': ['크리스마스 (12/25)', '연말'],
        'weather': '한파, 겨울',
        'trend': '크리스마스 숙소, 연말 모임, 겨울 감성',
        'push_tip': '크리스마스/연말 프로모션, 겨울 불멍 캠핑',
        'recommended_campaigns': ['할인/쿠폰', '숙박세일', '시즌캠핑'],
        'demand_level': 3,
    },
}

# ── 숙소 시장 동향 (프리셋) ──
ACCOMMODATION_TRENDS = {
    'types': [
        {'name': '오토캠핑', 'share': 55, 'growth': '+12%', 'peak_months': '4~10월', 'note': '가장 큰 시장, 꾸준한 성장'},
        {'name': '글램핑', 'share': 18, 'growth': '+8%', 'peak_months': '5~10월', 'note': '캠린이 유입 증가, 프리미엄화'},
        {'name': '펜션', 'share': 15, 'growth': '-3%', 'peak_months': '7~8월', 'note': '경쟁 심화, 차별화 필요'},
        {'name': '카라반', 'share': 7, 'growth': '+20%', 'peak_months': '5~9월', 'note': '빠른 성장세, 신규 수요'},
        {'name': '풀빌라/독채', 'share': 5, 'growth': '+15%', 'peak_months': '6~8월', 'note': '프리미엄 시장 성장'},
    ],
    'regions': [
        {'name': '경기', 'share': 28, 'hot_keywords': '가평, 양평, 포천'},
        {'name': '강원', 'share': 22, 'hot_keywords': '홍천, 인제, 춘천'},
        {'name': '충남', 'share': 15, 'hot_keywords': '태안, 보령, 서천'},
        {'name': '충북', 'share': 10, 'hot_keywords': '제천, 단양, 충주'},
        {'name': '경북', 'share': 8, 'hot_keywords': '경주, 영덕, 울진'},
        {'name': '전남', 'share': 7, 'hot_keywords': '여수, 담양, 순천'},
        {'name': '경남', 'share': 5, 'hot_keywords': '통영, 거제, 남해'},
        {'name': '제주', 'share': 3, 'hot_keywords': '제주시, 서귀포'},
        {'name': '기타', 'share': 2, 'hot_keywords': ''},
    ],
    'consumer': {
        'core_age': '30~40대 (약 85%)',
        'gender_ratio': '남성 52% / 여성 48%',
        'avg_nights': '1~2박 (90% 이상)',
        'avg_price': '10~15만원대',
        'booking_lead': '평균 7~10일 전',
        'peak_booking_day': '수~목요일 (주말 이용 사전예약)',
        'device': '모바일 85% / PC 15%',
    },
}


def _cache_key(name):
    return os.path.join(CACHE_DIR, f'{name}.json')


def _read_cache(name):
    path = _cache_key(name)
    if not os.path.exists(path):
        return None
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if time.time() - data.get('ts', 0) > CACHE_TTL:
            return None
        return data.get('payload')
    except Exception:
        return None


def _write_cache(name, payload):
    path = _cache_key(name)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'ts': time.time(), 'payload': payload}, f, ensure_ascii=False)


def fetch_google_trends(keywords, timeframe='today 3-m', geo='KR'):
    """Google Trends에서 검색 트렌드 데이터 가져오기"""
    cache_name = f"trends_{'_'.join(keywords)}_{timeframe}"
    cached = _read_cache(cache_name)
    if cached:
        return cached

    try:
        from pytrends.request import TrendReq
        pytrends = TrendReq(hl='ko', tz=540)
        pytrends.build_payload(keywords, timeframe=timeframe, geo=geo)
        df = pytrends.interest_over_time()

        if df.empty:
            return None

        result = {
            'dates': [d.strftime('%Y-%m-%d') for d in df.index],
            'series': {},
        }
        for kw in keywords:
            if kw in df.columns:
                result['series'][kw] = df[kw].tolist()

        _write_cache(cache_name, result)
        return result
    except Exception as e:
        print(f'[WARN] Google Trends fetch failed: {e}')
        return None


def fetch_related_queries(keyword, geo='KR'):
    """관련 검색어 / 급상승 검색어"""
    cache_name = f"related_{keyword}"
    cached = _read_cache(cache_name)
    if cached:
        return cached

    try:
        from pytrends.request import TrendReq
        pytrends = TrendReq(hl='ko', tz=540)
        pytrends.build_payload([keyword], timeframe='today 3-m', geo=geo)
        related = pytrends.related_queries()

        result = {'rising': [], 'top': []}
        if keyword in related:
            rising_df = related[keyword].get('rising')
            top_df = related[keyword].get('top')
            if rising_df is not None and not rising_df.empty:
                result['rising'] = rising_df.head(15).to_dict('records')
            if top_df is not None and not top_df.empty:
                result['top'] = top_df.head(15).to_dict('records')

        _write_cache(cache_name, result)
        return result
    except Exception as e:
        print(f'[WARN] Related queries fetch failed: {e}')
        return None


def get_season_info(month=None):
    """시즌 캘린더 정보"""
    if month is None:
        month = datetime.now().month
    return SEASON_CALENDAR.get(month, {})


def get_full_calendar():
    """전체 시즌 캘린더"""
    return SEASON_CALENDAR


def get_market_data():
    """숙소 시장 동향 데이터"""
    return ACCOMMODATION_TRENDS


def get_push_insights(month=None):
    """현재 시점 기반 푸시 인사이트"""
    if month is None:
        month = datetime.now().month

    season = SEASON_CALENDAR.get(month, {})
    next_month = SEASON_CALENDAR.get(month % 12 + 1, {})

    insights = {
        'current_month': season,
        'next_month': next_month,
        'recommendations': [],
    }

    # 수요 레벨에 따른 추천
    level = season.get('demand_level', 5)
    if level >= 8:
        insights['recommendations'].append({
            'type': 'timing',
            'title': '성수기 집중 발송',
            'desc': f'{season["name"]}은 최대 성수기입니다. 주 2~3회 발송으로 빈도를 높이세요.',
            'priority': 'high',
        })
        insights['recommendations'].append({
            'type': 'content',
            'title': '긴급성/희소성 소구',
            'desc': '예약 마감, 인기 급상승 등 FOMO를 자극하는 카피가 효과적입니다.',
            'priority': 'high',
        })
    elif level >= 5:
        insights['recommendations'].append({
            'type': 'timing',
            'title': '준성수기 전략',
            'desc': f'수요가 상승하는 시기입니다. 주 1~2회 발송, 사전예약 유도가 핵심.',
            'priority': 'medium',
        })
        insights['recommendations'].append({
            'type': 'content',
            'title': '시즌 감성 소구',
            'desc': f'"{season.get("trend", "")}" 키워드를 활용한 시즌 감성 카피 추천.',
            'priority': 'medium',
        })
    else:
        insights['recommendations'].append({
            'type': 'timing',
            'title': '비수기 할인 전략',
            'desc': '할인/쿠폰 프로모션으로 수요를 창출하세요. 주 1회 발송 권장.',
            'priority': 'low',
        })
        insights['recommendations'].append({
            'type': 'content',
            'title': '혜택 중심 소구',
            'desc': '구체적 할인 금액을 명시한 카피가 비수기에 효과적입니다.',
            'priority': 'low',
        })

    # 연휴 관련 추천
    holidays = season.get('holidays', [])
    if holidays:
        insights['recommendations'].append({
            'type': 'event',
            'title': f'연휴 프로모션 ({", ".join(holidays)})',
            'desc': f'연휴 2~3주 전부터 사전예약 유도 푸시를 시작하세요.',
            'priority': 'high',
        })

    # 다음 달 사전예약
    if next_month.get('demand_level', 0) >= 7:
        insights['recommendations'].append({
            'type': 'planning',
            'title': f'다음 달({next_month.get("name","")}) 사전예약 유도',
            'desc': f'다음 달은 {next_month.get("season_label","")}입니다. 지금부터 사전예약을 유도하세요.',
            'priority': 'medium',
        })

    # 추천 기획전
    insights['recommended_campaigns'] = season.get('recommended_campaigns', [])

    # 추천 키워드
    insights['trend_keywords'] = [k.strip() for k in season.get('trend', '').split(',') if k.strip()]

    return insights
