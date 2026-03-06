"""
앱푸시 카피 룰 기반 생성 엔진
- 학습된 데이터에서 패턴을 추출하고 조합하여 카피 생성
- 기획전 유형, 혜택, 시즌, 톤 등 옵션에 따라 최적화
"""
import random
import re
from datetime import datetime

# ── 이모지 풀 ──
EMOJI_POOLS = {
    'hook': ['🔥', '👀', '📢', '🚀', '⚡', '✨', '🔔', '📍', '🧐', '📈', '💥', '🎯'],
    'camping': ['🏕️', '⛺', '🌲', '🏕️', '🌿'],
    'season_spring': ['🌸', '🌷', '🍃', '🌿', '☀️'],
    'season_summer': ['☀️', '🏖️', '🌊', '🏄‍♂️', '💧'],
    'season_fall': ['🍂', '🍁', '🌾', '🎃'],
    'season_winter': ['❄️', '⛄', '🔥', '☕'],
    'benefit': ['💸', '🎁', '🎉', '💰', '🏷️'],
    'pet': ['🐶', '🐾', '🐕'],
    'family': ['👨‍👩‍👧‍👦', '👶', '🏠'],
    'weather_rain': ['🌧️', '🌦️', '☔'],
    'notification': ['🔔', '📬', '📩'],
}

# ── 타이틀(1줄차) 패턴 ──
TITLE_PATTERNS = {
    'discovery': [
        '{emoji} 새로운 캠핑장이 찾아왔어요',
        '{emoji} 이번엔 어떤 캠핑장이 들어왔을까?',
        '{emoji} 몰랐던 캠핑장, 여기서 발견할지도?',
        '{emoji} 요즘 뜨는 캠핑장, 나만 몰랐다면?',
        '{emoji} 이런 캠핑장이 있었어? 하고 놀랄지도',
    ],
    'social_proof': [
        '{emoji} 다들 요즘 여기로 가더라고요',
        '{emoji} 요즘 캠핑족들 사이에서 난리난 곳',
        '{emoji} 남들 다 예약하는 그 캠핑장, 궁금하지 않으세요?',
        '{emoji} 다들 벌써 예약하고 있다는 그곳',
        '{emoji} 요즘 예약이 심상치 않은 캠핑장',
    ],
    'curiosity': [
        '{emoji} 이 캠핑장, 요즘 예약이 심상치 않아요',
        '{emoji} 지금 예약이 가장 많은 캠핑장은 어디?',
        '{emoji} 예약이 몰리는 데는 이유가 있어요',
        '{emoji} 지금 캠핏에서 가장 핫한 캠핑장',
        '{emoji} 이번 주 예약 급상승 캠핑장은?',
    ],
    'urgency': [
        '{emoji} 자리 빠지기 전에 먼저 확인하세요',
        '{emoji} 놓치면 아쉬운 캠핑장, 지금 확인!',
        '{emoji} 마감 전 서두르세요!',
        '{emoji} 예약 마감 임박! 지금 바로 확인',
        '{emoji} 빠르게 선점하지 않으면 놓칠지도',
    ],
    'seasonal': [
        '{emoji} {season_keyword} 캠핑 어디로 가세요?',
        '{emoji} {season_keyword} 캠핑 시즌, 지금 가장 핫한 곳은?',
        '{emoji} {season_keyword}에 딱 맞는 캠핑장 추천',
        '{emoji} {season_keyword} 캠핑, 올해는 여기 어때요?',
        '{emoji} {season_keyword} 감성 가득한 캠핑장 모음',
    ],
    'question': [
        '{emoji} 이번 주말 어디로 갈지 고민 중?',
        '{emoji} 캠핑장 예약, 아직 못하셨나요?',
        '{emoji} 주말 캠핑 어디 갈지 정하셨나요?',
        '{emoji} 어디로 떠날지 고민되시죠?',
        '{emoji} 요즘 캠핑 어디가 좋을까?',
    ],
    'notification': [
        '{emoji} 띵동! {subject} 도착',
        '{emoji} 띵동, {subject} 배달왔어요!',
        '{emoji} {subject} 업데이트!',
        '{emoji} 새소식! {subject} 확인하세요',
        '{emoji} {subject} 리스트가 업데이트됐어요',
    ],
    'benefit': [
        '{emoji} {amount} 할인받고 캠핑 떠나요',
        '{emoji} {amount} 할인 쿠폰 지금 오픈!',
        '{emoji} 최대 {amount} 혜택, 놓치면 아쉬워요',
        '{emoji} {amount} 할인받고 {region} 캠핑 가요',
        '{emoji} 지금 예약하면 {amount} 할인!',
    ],
    'weather': [
        '{emoji} 비오는 날, 가볍게 떠나는 방법!',
        '{emoji} 날씨 좋은 날, 캠핑 가기 딱 좋은 타이밍',
        '{emoji} 예보는 흐림, 마음은 맑음',
        '{emoji} 맑은 하늘 아래 캠핑 어때요?',
        '{emoji} 날씨 걱정 없는 캠핑, 가능합니다',
    ],
}

# ── 본문(2줄차) 패턴 ──
BODY_PATTERNS = {
    'generic': [
        '{camping_emoji} {subject}, 지금 바로 확인 {cta}',
        '{subject} 지금 바로 확인! {cta}',
        '지금 가장 핫한 캠핑장만 모았어요 {cta}',
        '{subject}, 놓치기 전에 확인! {cta}',
        '요즘 뜨는 캠핑장만 쏙쏙 모아봤어요 {cta}',
    ],
    'action': [
        '빠르게 확인하고 예약까지 한번에! {cta}',
        '지금 바로 만나보세요 {camping_emoji} {cta}',
        '놓치면 아쉬운 리스트, 지금 확인! {cta}',
        '빠르게 둘러보고 예약하세요 {cta}',
        '지금 확인하고 자리 선점하세요 {cta}',
    ],
    'benefit_body': [
        '캠핑장 할인쿠폰 오픈! 지금 예약하세요 {cta}',
        '할인 혜택은 기본, 지금 바로 확인 {cta}',
        '지금 예약하고 할인 받아가세요 {cta}',
        '쿠폰 받고 캠핑장 예약하세요 {camping_emoji} {cta}',
        '혜택 놓치기 전에 지금 확인 {cta}',
    ],
    'casual': [
        '지금 바로 둘러보세요 {camping_emoji} {cta}',
        '한번 구경해보세요, 마음에 드실 거예요 {cta}',
        '가볍게 둘러보고 가세요 {camping_emoji} {cta}',
        '시간 될 때 한번 구경해보세요 {cta}',
        '부담 없이 둘러보세요 {cta}',
    ],
}

# ── CTA ──
CTA_OPTIONS = {
    'browse': ['▶️ 구경가기', '▶️ 둘러보기', '▶️ 구경하러 가기'],
    'book': ['▶️ 예약하기', '▶️ 빠른예약', '▶️ 즉시 예약'],
    'check': ['▶️ 확인하기', '▶️ 바로 확인하기', '▶️ 지금 확인하기'],
    'coupon': ['▶️ 쿠폰 받기', '▶️ 쿠폰 다운받기', '▶️ 할인받아 예약하기'],
    'go': ['▶️ 바로가기', '▶️ 지금 만나보기', '▶️ 지금 보러가기'],
}

# ── 시즌 키워드 ──
SEASON_MAP = {
    'spring': {'keywords': ['봄', '봄날', '따뜻한 봄'], 'emojis': 'season_spring'},
    'summer': {'keywords': ['여름', '초여름', '한여름'], 'emojis': 'season_summer'},
    'fall': {'keywords': ['가을', '단풍', '선선한 가을'], 'emojis': 'season_fall'},
    'winter': {'keywords': ['겨울', '연말', '따뜻한 겨울'], 'emojis': 'season_winter'},
    'none': {'keywords': [''], 'emojis': 'hook'},
}

# ── 기획전별 추천 패턴 가중치 ──
CAMPAIGN_WEIGHTS = {
    '인기급상승': {'social_proof': 3, 'curiosity': 3, 'discovery': 1, 'question': 2, 'notification': 1},
    '신규입점': {'discovery': 4, 'notification': 3, 'curiosity': 2, 'seasonal': 1},
    '위클리픽': {'notification': 3, 'question': 2, 'curiosity': 2, 'seasonal': 2},
    '할인/쿠폰': {'benefit': 4, 'urgency': 3, 'curiosity': 1},
    '시즌캠핑': {'seasonal': 4, 'question': 2, 'discovery': 2, 'social_proof': 1},
    '테마캠핑': {'discovery': 3, 'curiosity': 2, 'question': 2, 'seasonal': 2},
    '숙박세일': {'benefit': 4, 'urgency': 3, 'social_proof': 1},
    '기타': {'curiosity': 2, 'discovery': 2, 'question': 2, 'social_proof': 2, 'notification': 1},
}

# ── 기획전별 subject 매핑 ──
CAMPAIGN_SUBJECTS = {
    '인기급상승': ['인기급상승 캠핑장', '인기 캠핑장', '인기급상승 리스트', '핫한 캠핑장'],
    '신규입점': ['신규 입점 캠핑장', '새로운 캠핑장', '신규 캠핑장 리스트', '따끈따끈 신규 캠핑장'],
    '위클리픽': ['이 주의 추천 캠핑장', '위클리픽 캠핑장', '이번 주 추천 캠핑장'],
    '할인/쿠폰': ['할인 캠핑장', '쿠폰 혜택', '캠핑장 할인 리스트'],
    '시즌캠핑': ['시즌 캠핑장', '지금 가기 좋은 캠핑장', '제철 캠핑장'],
    '테마캠핑': ['테마 캠핑장', '추천 캠핑장', '캠핑장 추천 리스트'],
    '숙박세일': ['숙박세일 캠핑장', '할인 숙소', '특가 캠핑장'],
    '기타': ['추천 캠핑장', '캠핑장 리스트', '캠핑장'],
}


def get_season_from_date(date_str=None):
    if date_str:
        try:
            month = datetime.strptime(date_str, '%Y-%m-%d').month
        except ValueError:
            month = datetime.now().month
    else:
        month = datetime.now().month

    if month in [3, 4, 5]:
        return 'spring'
    elif month in [6, 7, 8]:
        return 'summer'
    elif month in [9, 10, 11]:
        return 'fall'
    else:
        return 'winter'


def format_amount(amount):
    if not amount:
        return None
    amount = str(amount).replace(',', '').replace('원', '').strip()
    try:
        num = int(amount)
    except ValueError:
        return amount
    if num >= 10000:
        man = num // 10000
        rest = num % 10000
        if rest == 0:
            return f'{man}만원'
        return f'{man}만 {rest:,}원'
    formatted = f'{num:,}'
    return formatted.replace(',', ',').replace('0', 'O') + '원'


def generate_copies(campaign_type, benefit_amount=None, season=None,
                    tone='casual', send_date=None, custom_subject=None,
                    count=10, learned_patterns=None):
    """카피 생성 메인 함수"""
    if season is None or season == 'auto':
        season = get_season_from_date(send_date)

    weights = CAMPAIGN_WEIGHTS.get(campaign_type, CAMPAIGN_WEIGHTS['기타'])
    subjects = CAMPAIGN_SUBJECTS.get(campaign_type, CAMPAIGN_SUBJECTS['기타'])
    if custom_subject:
        subjects = [custom_subject] + subjects

    season_info = SEASON_MAP.get(season, SEASON_MAP['none'])
    season_keyword = random.choice(season_info['keywords'])

    has_benefit = bool(benefit_amount)
    formatted_amount = format_amount(benefit_amount) if has_benefit else ''

    # CTA 선택 로직
    if has_benefit:
        cta_pool = CTA_OPTIONS['coupon'] + CTA_OPTIONS['book']
    elif tone == 'casual':
        cta_pool = CTA_OPTIONS['browse'] + CTA_OPTIONS['check']
    elif tone == 'urgent':
        cta_pool = CTA_OPTIONS['book'] + CTA_OPTIONS['check']
    else:
        cta_pool = CTA_OPTIONS['browse'] + CTA_OPTIONS['check'] + CTA_OPTIONS['go']

    # 가중치 기반 패턴 선택 풀 구성
    title_pool = []
    for pattern_type, weight in weights.items():
        if pattern_type in TITLE_PATTERNS:
            if pattern_type == 'benefit' and not has_benefit:
                continue
            if pattern_type == 'seasonal' and season == 'none':
                continue
            for _ in range(weight):
                title_pool.extend(TITLE_PATTERNS[pattern_type])

    # 학습된 패턴이 있으면 추가
    if learned_patterns:
        for p in learned_patterns:
            if p.get('ctr', 0) >= 0.003:  # 0.3% 이상만
                title_pool.append(p['title'])

    # 본문 풀
    body_pool = BODY_PATTERNS['generic'] + BODY_PATTERNS['action']
    if has_benefit:
        body_pool += BODY_PATTERNS['benefit_body'] * 2
    if tone == 'casual':
        body_pool += BODY_PATTERNS['casual'] * 2

    results = []
    used_titles = set()

    attempts = 0
    while len(results) < count and attempts < count * 5:
        attempts += 1

        title_template = random.choice(title_pool)
        body_template = random.choice(body_pool)
        cta = random.choice(cta_pool)
        subject = random.choice(subjects)
        camping_emoji = random.choice(EMOJI_POOLS['camping'])

        # 이모지 선택
        if 'seasonal' in title_template or season_keyword:
            emoji = random.choice(EMOJI_POOLS.get(season_info['emojis'], EMOJI_POOLS['hook']))
        elif has_benefit:
            emoji = random.choice(EMOJI_POOLS['benefit'])
        else:
            emoji = random.choice(EMOJI_POOLS['hook'])

        title = title_template.format(
            emoji=emoji,
            subject=subject,
            season_keyword=season_keyword,
            amount=formatted_amount,
            region='',
        )
        body = body_template.format(
            subject=subject,
            camping_emoji=camping_emoji,
            cta=cta,
            amount=formatted_amount,
        )

        # 중복 제거
        if title in used_titles:
            continue
        used_titles.add(title)

        results.append({
            'title': title.strip(),
            'body': body.strip(),
            'full': f'{title.strip()}\n{body.strip()}',
        })

    return results[:count]


def analyze_excel_patterns(df):
    """엑셀 데이터에서 패턴 분석"""
    stats = {
        'total': len(df),
        'avg_ctr': 0,
        'top_copies': [],
        'bottom_copies': [],
        'by_campaign': {},
        'ctr_distribution': {'high': 0, 'mid': 0, 'low': 0},
    }

    if df.empty:
        return stats

    ctr_col = None
    for col in df.columns:
        if '클릭율' in str(col) or '클릭률' in str(col):
            ctr_col = col
            break

    content_col = None
    for col in df.columns:
        if '내용' in str(col) or '카피' in str(col) or '문구' in str(col):
            content_col = col
            break

    campaign_col = None
    for col in df.columns:
        if '기획전' in str(col) or '캠페인' in str(col):
            campaign_col = col
            break

    click_col = None
    for col in df.columns:
        if '클릭' in str(col) and ('수' in str(col) or '건' in str(col)):
            click_col = col
            break

    send_col = None
    for col in df.columns:
        if '발송' in str(col) and ('인원' in str(col) or '수' in str(col)):
            send_col = col
            break

    if ctr_col is None or content_col is None:
        return stats

    df_clean = df.dropna(subset=[ctr_col, content_col]).copy()
    df_clean[ctr_col] = df_clean[ctr_col].astype(float)

    stats['avg_ctr'] = df_clean[ctr_col].mean()

    df_sorted = df_clean.sort_values(ctr_col, ascending=False)
    for _, row in df_sorted.head(10).iterrows():
        entry = {
            'content': str(row[content_col]),
            'ctr': float(row[ctr_col]),
        }
        if click_col:
            entry['clicks'] = int(row[click_col]) if row[click_col] else 0
        if send_col:
            entry['sent'] = int(row[send_col]) if row[send_col] else 0
        if campaign_col:
            entry['campaign'] = str(row[campaign_col]) if row[campaign_col] else ''
        stats['top_copies'].append(entry)

    for _, row in df_sorted.tail(5).iterrows():
        entry = {
            'content': str(row[content_col]),
            'ctr': float(row[ctr_col]),
        }
        if campaign_col:
            entry['campaign'] = str(row[campaign_col]) if row[campaign_col] else ''
        stats['bottom_copies'].append(entry)

    if campaign_col:
        for name, group in df_clean.groupby(campaign_col):
            stats['by_campaign'][str(name)] = {
                'count': len(group),
                'avg_ctr': float(group[ctr_col].mean()),
                'max_ctr': float(group[ctr_col].max()),
                'total_clicks': int(group[click_col].sum()) if click_col else 0,
            }

    high_threshold = stats['avg_ctr'] * 1.3
    low_threshold = stats['avg_ctr'] * 0.7
    stats['ctr_distribution']['high'] = int((df_clean[ctr_col] >= high_threshold).sum())
    stats['ctr_distribution']['mid'] = int(((df_clean[ctr_col] >= low_threshold) & (df_clean[ctr_col] < high_threshold)).sum())
    stats['ctr_distribution']['low'] = int((df_clean[ctr_col] < low_threshold).sum())

    return stats
