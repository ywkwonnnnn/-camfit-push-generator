"""
앱푸시 카피 생성 엔진 v2
- 키워드 중심 생성: 입력 키워드에 맞는 카피만 생성
- 학습된 고성과 카피의 톤앤매너(구조) 적용
- 트렌드 관련 키워드 연동
"""
import random

# ── 학습된 고성과 카피 구조 (CTR 0.35%+ 기반) ──
# 1줄차: 후킹 (호기심/공감/새로움)
# 2줄차: 설명 + CTA
# 톤: 격식 없는 대화체, 사회적 증거, 부담 없는 CTA

# ── 이모지 풀 ──
EMOJIS_HOOK = ['🔥', '👀', '📢', '🚀', '⚡', '✨', '🔔', '📍', '🧐', '📈', '💥', '🎯']
EMOJIS_CAMPING = ['🏕️', '⛺', '🌲', '🌿']
EMOJIS_BENEFIT = ['💸', '🎁', '🎉', '💰', '🏷️']

# ── 1줄차 타이틀 구조 (고성과 패턴 기반) ──
# {kw} = 사용자 입력 키워드
TITLE_STRUCTURES = [
    # 사회적 증거형 (선호도 높음)
    '{e} 다들 요즘 {kw} 여기로 가더라고요',
    '{e} 요즘 {kw} 예약이 심상치 않아요',
    '{e} 요즘 캠핑족들 사이에서 {kw} 난리났대요',
    '{e} 다들 벌써 {kw} 예약하고 있다는 거 아세요?',
    '{e} {kw} 예약이 몰리는 데는 이유가 있어요',

    # 호기심 자극형
    '{e} {kw}, 나만 몰랐다면?',
    '{e} 이번 {kw} 어디로 갈지 정하셨나요?',
    '{e} {kw} 어디가 좋을까? 고민될 때',
    '{e} {kw} 아직 예약 못하셨나요?',
    '{e} 지금 가장 핫한 {kw} 캠핑장은 어디?',
    '{e} {kw} 캠핑장, 어디가 제일 좋을까?',

    # 새로움/발견형 (1위 카피 구조)
    '{e} 띵동, {kw} 캠핑장 리스트 도착!',
    '{e} 띵동! 새로운 {kw} 캠핑장 배달왔어요',
    '{e} {kw} 캠핑장이 업데이트됐어요!',
    '{e} 이런 {kw} 캠핑장이 있었어? 하고 놀랄지도',
    '{e} 몰랐던 {kw} 캠핑장, 여기서 발견할지도?',

    # 감성/공감형
    '{e} {kw} 떠나기 딱 좋은 타이밍!',
    '{e} {kw} 감성 가득한 캠핑 어때요?',
    '{e} {kw} 캠핑, 올해는 여기 어때요?',
    '{e} {kw} 기분 내고 싶을 때, 캠핑만한 게 없죠',

    # 긴급성/선점형
    '{e} {kw} 자리 빠지기 전에 먼저 확인하세요',
    '{e} {kw} 예약 마감 임박! 서두르세요',
    '{e} {kw} 캠핑장, 빠르게 선점하지 않으면 놓칠지도',
    '{e} {kw} 놓치면 아쉬운 캠핑장 총정리',
]

# ── 혜택이 있을 때 추가 타이틀 ──
TITLE_BENEFIT = [
    '{e} {amt} 할인받고 {kw} 캠핑 떠나요',
    '{e} {kw} 캠핑장 {amt} 할인 쿠폰 오픈!',
    '{e} 최대 {amt} 혜택! {kw} 캠핑장 예약하세요',
    '{e} {kw} 예약하면 {amt} 할인!',
    '{e} {amt} 할인받고 {kw} 어때요?',
]

# ── 2줄차 본문 구조 ──
BODY_STRUCTURES = [
    # 일반 (가장 범용)
    '{kw} 캠핑장, 지금 바로 확인 {cta}',
    '놓치면 아쉬운 {kw} 캠핑장 리스트 {cta}',
    '지금 가장 핫한 {kw} 캠핑장만 모았어요 {cta}',
    '{kw} 캠핑장, 놓치기 전에 확인! {cta}',
    '요즘 뜨는 {kw} 캠핑장만 쏙쏙 모아봤어요 {cta}',

    # 행동 유도
    '빠르게 확인하고 {kw} 예약까지 한번에! {cta}',
    '{kw} 캠핑장 지금 바로 만나보세요 {ce} {cta}',
    '{kw} 리스트 확인하고 자리 선점하세요 {cta}',
    '지금 {kw} 캠핑장 둘러보고 예약하세요 {cta}',

    # 캐주얼
    '{kw} 캠핑장 한번 구경해보세요 {ce} {cta}',
    '가볍게 {kw} 캠핑장 둘러보고 가세요 {cta}',
    '{kw} 캠핑장, 부담 없이 둘러보세요 {cta}',
]

BODY_BENEFIT = [
    '할인 쿠폰 받고 {kw} 캠핑장 예약하세요 {cta}',
    '{kw} 캠핑장 할인 혜택, 지금 바로 확인 {cta}',
    '쿠폰 받고 {kw} 캠핑 떠나요 {ce} {cta}',
    '지금 예약하면 할인! {kw} 캠핑장 {cta}',
]

# ── CTA (학습: "구경가기", "둘러보기" 선호) ──
CTA_BROWSE = ['▶️ 구경가기', '▶️ 둘러보기', '▶️ 구경하러 가기']
CTA_CHECK = ['▶️ 확인하기', '▶️ 바로 확인하기', '▶️ 지금 확인하기']
CTA_BOOK = ['▶️ 예약하기', '▶️ 빠른예약', '▶️ 즉시 예약']
CTA_COUPON = ['▶️ 쿠폰 받기', '▶️ 할인받아 예약하기']


def format_amount(amount):
    """금액 포맷 (O 표기 활용 - 학습된 패턴)"""
    if not amount:
        return None
    amount_str = str(amount).replace(',', '').replace('원', '').strip()
    try:
        num = int(amount_str)
    except ValueError:
        return amount_str
    formatted = f'{num:,}'
    return formatted.replace('0', 'O') + '원'


def generate_copies(keyword, benefit_amount=None, tone='casual', count=10, extra_keywords=None):
    """
    키워드 기반 카피 생성
    - keyword: 핵심 키워드 (예: "봄캠핑", "가평", "물놀이")
    - benefit_amount: 할인 금액 (없으면 None)
    - tone: casual(대화체) / urgent(긴급) / neutral(중립)
    - count: 생성 개수
    - extra_keywords: 트렌드에서 가져온 관련 키워드 리스트
    """
    kw = keyword.strip()
    has_benefit = bool(benefit_amount)
    amt = format_amount(benefit_amount) if has_benefit else ''

    # CTA 풀 선택 (톤에 따라)
    if has_benefit:
        cta_pool = CTA_COUPON + CTA_BOOK
    elif tone == 'urgent':
        cta_pool = CTA_BOOK + CTA_CHECK
    else:
        # casual/neutral - 학습 결과: 부담 없는 CTA 선호
        cta_pool = CTA_BROWSE * 2 + CTA_CHECK

    # 타이틀 풀
    title_pool = list(TITLE_STRUCTURES)
    if has_benefit:
        title_pool += TITLE_BENEFIT * 3  # 혜택 있으면 혜택 타이틀 가중

    # 긴급 톤이면 긴급성 패턴 가중
    if tone == 'urgent':
        urgent_patterns = [t for t in title_pool if any(w in t for w in ['마감', '서두', '선점', '놓치', '빠지기'])]
        title_pool += urgent_patterns * 2

    # 본문 풀
    body_pool = list(BODY_STRUCTURES)
    if has_benefit:
        body_pool += BODY_BENEFIT * 3

    # 관련 키워드로 변형 카피 추가
    keyword_variants = [kw]
    if extra_keywords:
        keyword_variants += [k for k in extra_keywords[:3] if k != kw]

    results = []
    used = set()
    attempts = 0

    while len(results) < count and attempts < count * 8:
        attempts += 1

        # 키워드 변형 선택 (80% 원본, 20% 관련 키워드)
        current_kw = kw if random.random() < 0.8 or len(keyword_variants) == 1 else random.choice(keyword_variants)

        title_tmpl = random.choice(title_pool)
        body_tmpl = random.choice(body_pool)
        cta = random.choice(cta_pool)
        emoji = random.choice(EMOJIS_HOOK)
        camping_emoji = random.choice(EMOJIS_CAMPING)

        if has_benefit:
            emoji = random.choice(EMOJIS_BENEFIT + EMOJIS_HOOK[:4])

        title = title_tmpl.format(e=emoji, kw=current_kw, amt=amt)
        body = body_tmpl.format(kw=current_kw, cta=cta, ce=camping_emoji, amt=amt)

        # 중복 체크
        check_key = title.strip()
        if check_key in used:
            continue
        used.add(check_key)

        full = f'{title.strip()}\n{body.strip()}'
        results.append({
            'title': title.strip(),
            'body': body.strip(),
            'full': full,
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
        entry = {'content': str(row[content_col]), 'ctr': float(row[ctr_col])}
        if click_col: entry['clicks'] = int(row[click_col]) if row[click_col] else 0
        if send_col: entry['sent'] = int(row[send_col]) if row[send_col] else 0
        if campaign_col: entry['campaign'] = str(row[campaign_col]) if row[campaign_col] else ''
        stats['top_copies'].append(entry)

    for _, row in df_sorted.tail(5).iterrows():
        entry = {'content': str(row[content_col]), 'ctr': float(row[ctr_col])}
        if campaign_col: entry['campaign'] = str(row[campaign_col]) if row[campaign_col] else ''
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
