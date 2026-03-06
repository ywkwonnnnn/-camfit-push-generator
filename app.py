"""
캠핏 앱푸시 카피 생성기 - Flask 서버
"""
import os
import json
import sqlite3
from datetime import datetime

import pandas as pd
from flask import Flask, render_template, request, jsonify, g

from generator import generate_copies, analyze_excel_patterns
from trends import (
    KEYWORD_PRESETS, fetch_google_trends, fetch_related_queries,
    get_full_calendar, get_season_info, get_market_data, get_push_insights,
)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')
app.config['DATABASE'] = os.path.join(os.path.dirname(__file__), 'database.db')
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)


# ── DB ──
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(app.config['DATABASE'])
    db.execute('''CREATE TABLE IF NOT EXISTS selections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        campaign_type TEXT NOT NULL,
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        full_copy TEXT NOT NULL,
        send_date TEXT,
        created_at TEXT DEFAULT (datetime('now', 'localtime'))
    )''')
    db.execute('''CREATE TABLE IF NOT EXISTS uploads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        row_count INTEGER,
        avg_ctr REAL,
        uploaded_at TEXT DEFAULT (datetime('now', 'localtime'))
    )''')
    db.execute('''CREATE TABLE IF NOT EXISTS push_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        upload_id INTEGER,
        send_date TEXT,
        send_time TEXT,
        campaign_type TEXT,
        target TEXT,
        content TEXT,
        sent_count INTEGER,
        click_count INTEGER,
        ctr REAL,
        FOREIGN KEY (upload_id) REFERENCES uploads(id)
    )''')
    db.commit()
    db.close()


# ── PDF 파싱 ──
def _parse_pdf_to_df(filepath):
    """PDF에서 표 데이터를 추출하여 DataFrame으로 변환"""
    import pdfplumber

    all_rows = []
    header = None

    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                for i, row in enumerate(table):
                    cleaned = [cell.strip() if cell else '' for cell in row]
                    if not any(cleaned):
                        continue
                    # 첫 번째 유효한 행을 헤더로 판단
                    if header is None:
                        # 헤더 키워드가 있는지 확인
                        row_text = ' '.join(cleaned).lower()
                        if any(kw in row_text for kw in ['발송', '내용', '카피', '클릭', '기획전', '캠페인']):
                            header = cleaned
                            continue
                    if header:
                        all_rows.append(cleaned)

    if not header or not all_rows:
        raise ValueError('PDF에서 표 데이터를 찾을 수 없습니다. 표 형태의 데이터가 포함된 PDF를 업로드해주세요.')

    # 컬럼 수 맞추기
    max_cols = len(header)
    normalized = []
    for row in all_rows:
        if len(row) < max_cols:
            row = row + [''] * (max_cols - len(row))
        elif len(row) > max_cols:
            row = row[:max_cols]
        normalized.append(row)

    df = pd.DataFrame(normalized, columns=header)

    # 숫자 컬럼 변환
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in ['인원', '클릭', '수', '건']):
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', '').str.replace(' ', ''), errors='coerce')
        elif '클릭율' in col_lower or '클릭률' in col_lower:
            df[col] = df[col].astype(str).str.replace('%', '').str.replace(' ', '')
            df[col] = pd.to_numeric(df[col], errors='coerce')
            if df[col].max() > 1:  # % 단위로 들어온 경우
                df[col] = df[col] / 100

    return df


# ── Routes ──
@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/generate', methods=['POST'])
def api_generate():
    data = request.json
    campaign_type = data.get('campaign_type', '기타')
    benefit_amount = data.get('benefit_amount')
    season = data.get('season', 'auto')
    tone = data.get('tone', 'casual')
    send_date = data.get('send_date')
    custom_subject = data.get('custom_subject')
    count = int(data.get('count', 10))

    # 학습된 고성과 패턴 가져오기
    db = get_db()
    rows = db.execute(
        'SELECT content, ctr FROM push_data WHERE ctr >= 0.003 ORDER BY ctr DESC LIMIT 20'
    ).fetchall()
    learned = []
    for r in rows:
        content = r['content']
        if content and '\n' in content:
            parts = content.split('\n', 1)
            learned.append({'title': parts[0].strip(), 'ctr': r['ctr']})

    copies = generate_copies(
        campaign_type=campaign_type,
        benefit_amount=benefit_amount,
        season=season,
        tone=tone,
        send_date=send_date,
        custom_subject=custom_subject,
        count=count,
        learned_patterns=learned,
    )
    return jsonify({'copies': copies})


@app.route('/api/select', methods=['POST'])
def api_select():
    data = request.json
    db = get_db()
    db.execute(
        'INSERT INTO selections (campaign_type, title, body, full_copy, send_date) VALUES (?, ?, ?, ?, ?)',
        (data.get('campaign_type', ''),
         data.get('title', ''),
         data.get('body', ''),
         data.get('full_copy', ''),
         data.get('send_date', ''))
    )
    db.commit()
    return jsonify({'status': 'ok'})


@app.route('/api/selections')
def api_selections():
    db = get_db()
    rows = db.execute('SELECT * FROM selections ORDER BY created_at DESC LIMIT 100').fetchall()
    return jsonify({'selections': [dict(r) for r in rows]})


@app.route('/api/selections/<int:sid>', methods=['DELETE'])
def api_delete_selection(sid):
    db = get_db()
    db.execute('DELETE FROM selections WHERE id = ?', (sid,))
    db.commit()
    return jsonify({'status': 'ok'})


@app.route('/api/upload', methods=['POST'])
def api_upload():
    if 'file' not in request.files:
        return jsonify({'error': '파일이 없습니다'}), 400
    file = request.files['file']
    if not file.filename.endswith(('.xlsx', '.xls', '.pdf', '.csv')):
        return jsonify({'error': '엑셀(.xlsx), CSV, PDF 파일만 업로드 가능합니다'}), 400

    filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(filepath)

    try:
        if file.filename.endswith('.pdf'):
            df = _parse_pdf_to_df(filepath)
        elif file.filename.endswith('.csv'):
            df = pd.read_csv(filepath, encoding='utf-8-sig')
        else:
            df = pd.read_excel(filepath)
    except Exception as e:
        return jsonify({'error': f'파일 읽기 실패: {str(e)}'}), 400

    # 컬럼 매핑
    col_map = {}
    for col in df.columns:
        col_lower = str(col).lower()
        if '발송일' in col_lower or '날짜' in col_lower:
            col_map['send_date'] = col
        elif '시간' in col_lower:
            col_map['send_time'] = col
        elif '기획전' in col_lower or '캠페인' in col_lower:
            col_map['campaign'] = col
        elif '대상' in col_lower or '타겟' in col_lower:
            col_map['target'] = col
        elif '내용' in col_lower or '카피' in col_lower or '문구' in col_lower:
            col_map['content'] = col
        elif '발송' in col_lower and ('인원' in col_lower or '수' in col_lower):
            col_map['sent'] = col
        elif '클릭' in col_lower and ('수' in col_lower or '건' in col_lower):
            col_map['clicks'] = col
        elif '클릭율' in col_lower or '클릭률' in col_lower:
            col_map['ctr'] = col

    db = get_db()
    avg_ctr = float(df[col_map['ctr']].mean()) if 'ctr' in col_map else 0
    db.execute(
        'INSERT INTO uploads (filename, row_count, avg_ctr) VALUES (?, ?, ?)',
        (filename, len(df), avg_ctr)
    )
    upload_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]

    for _, row in df.iterrows():
        send_date = str(row.get(col_map.get('send_date', ''), ''))
        send_time = str(row.get(col_map.get('send_time', ''), ''))
        campaign = str(row.get(col_map.get('campaign', ''), ''))
        target = str(row.get(col_map.get('target', ''), ''))
        content = str(row.get(col_map.get('content', ''), ''))
        sent = int(row[col_map['sent']]) if 'sent' in col_map and pd.notna(row.get(col_map.get('sent', ''), None)) else 0
        clicks = int(row[col_map['clicks']]) if 'clicks' in col_map and pd.notna(row.get(col_map.get('clicks', ''), None)) else 0
        ctr = float(row[col_map['ctr']]) if 'ctr' in col_map and pd.notna(row.get(col_map.get('ctr', ''), None)) else 0

        db.execute(
            'INSERT INTO push_data (upload_id, send_date, send_time, campaign_type, target, content, sent_count, click_count, ctr) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
            (upload_id, send_date, send_time, campaign, target, content, sent, clicks, ctr)
        )
    db.commit()

    stats = analyze_excel_patterns(df)
    return jsonify({
        'status': 'ok',
        'filename': filename,
        'rows': len(df),
        'stats': stats,
    })


@app.route('/api/dashboard')
def api_dashboard():
    db = get_db()

    total = db.execute('SELECT COUNT(*) as cnt FROM push_data').fetchone()['cnt']
    avg_ctr = db.execute('SELECT AVG(ctr) as val FROM push_data').fetchone()['val'] or 0
    total_clicks = db.execute('SELECT SUM(click_count) as val FROM push_data').fetchone()['val'] or 0
    total_sent = db.execute('SELECT SUM(sent_count) as val FROM push_data').fetchone()['val'] or 0

    by_campaign = db.execute('''
        SELECT campaign_type, COUNT(*) as cnt, AVG(ctr) as avg_ctr,
               MAX(ctr) as max_ctr, SUM(click_count) as total_clicks
        FROM push_data WHERE campaign_type != ''
        GROUP BY campaign_type ORDER BY avg_ctr DESC
    ''').fetchall()

    top_copies = db.execute('''
        SELECT content, ctr, click_count, sent_count, campaign_type, send_date
        FROM push_data ORDER BY ctr DESC LIMIT 10
    ''').fetchall()

    bottom_copies = db.execute('''
        SELECT content, ctr, click_count, sent_count, campaign_type, send_date
        FROM push_data ORDER BY ctr ASC LIMIT 5
    ''').fetchall()

    uploads = db.execute('SELECT * FROM uploads ORDER BY uploaded_at DESC LIMIT 10').fetchall()

    selections_count = db.execute('SELECT COUNT(*) as cnt FROM selections').fetchone()['cnt']

    return jsonify({
        'total_pushes': total,
        'avg_ctr': avg_ctr,
        'total_clicks': total_clicks,
        'total_sent': total_sent,
        'by_campaign': [dict(r) for r in by_campaign],
        'top_copies': [dict(r) for r in top_copies],
        'bottom_copies': [dict(r) for r in bottom_copies],
        'uploads': [dict(r) for r in uploads],
        'selections_count': selections_count,
    })


# ── Trends Routes ──
@app.route('/api/trends/presets')
def api_trend_presets():
    return jsonify({'presets': KEYWORD_PRESETS})


@app.route('/api/trends/search', methods=['POST'])
def api_trend_search():
    data = request.json
    keywords = data.get('keywords', ['캠핑', '펜션', '글램핑'])
    timeframe = data.get('timeframe', 'today 3-m')
    result = fetch_google_trends(keywords[:5], timeframe=timeframe)
    if result is None:
        return jsonify({'error': '트렌드 데이터를 가져올 수 없습니다. 잠시 후 다시 시도해주세요.', 'data': None})
    return jsonify({'data': result})


@app.route('/api/trends/related', methods=['POST'])
def api_trend_related():
    data = request.json
    keyword = data.get('keyword', '캠핑')
    result = fetch_related_queries(keyword)
    if result is None:
        return jsonify({'error': '관련 검색어를 가져올 수 없습니다.', 'data': None})
    return jsonify({'data': result})


@app.route('/api/trends/calendar')
def api_trend_calendar():
    return jsonify({'calendar': get_full_calendar()})


@app.route('/api/trends/market')
def api_trend_market():
    return jsonify({'market': get_market_data()})


@app.route('/api/trends/insights')
def api_trend_insights():
    month = request.args.get('month', None)
    if month:
        month = int(month)
    return jsonify({'insights': get_push_insights(month)})


# ── 앱 초기화 (로컬 & 배포 공통) ──
init_db()

# 트렌드 크롤링 스케줄러 시작 (매일 오전 9시)
from scheduler import start_scheduler
start_scheduler()

if __name__ == '__main__':
    # 로컬 실행 시 기존 데이터 자동 로드
    default_file = os.path.join(os.path.dirname(__file__), '..', 'apppush', '2025apppush.xlsx')
    if os.path.exists(default_file):
        db = sqlite3.connect(app.config['DATABASE'])
        existing = db.execute('SELECT COUNT(*) FROM push_data').fetchone()[0]
        if existing == 0:
            print('[INFO] 기존 앱푸시 데이터 로드 중...')
            df = pd.read_excel(default_file)
            db.execute('INSERT INTO uploads (filename, row_count, avg_ctr) VALUES (?, ?, ?)',
                       ('2025apppush.xlsx (초기 로드)', len(df), float(df['클릭율(발송인원 대비)'].mean())))
            upload_id = db.execute('SELECT last_insert_rowid()').fetchone()[0]
            for _, row in df.iterrows():
                db.execute(
                    'INSERT INTO push_data (upload_id, send_date, send_time, campaign_type, target, content, sent_count, click_count, ctr) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)',
                    (upload_id, str(row['발송일']), str(row['시간']),
                     str(row['기획전명']), str(row['발송 대상 유저']),
                     str(row['내용']), int(row['발송 인원']),
                     int(row['클릭 수']), float(row['클릭율(발송인원 대비)']))
                )
            db.commit()
            print(f'[INFO] {len(df)}건 로드 완료')
        db.close()

    app.run(host='0.0.0.0', port=5001, debug=True)
