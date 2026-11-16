#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""高考志愿风险决策智能体 — local HTTP server, UI, API, and database lookup."""
import mimetypes
import os, re, json, sqlite3, gzip, shutil, time, urllib.request, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

from advisor_modules import (
    APP_NAME,
    DISCLAIMER,
    admission_source_fields,
    assess_major_adi,
    build_report,
    chat_completion,
    campus_life_insight,
    load_dotenv,
    local_admission_data_context,
    major_policy_trend,
    model_web_search,
    policy_for,
    policy_insight,
    public_source_search,
    public_config,
    school_official_sites,
    source_metadata,
    tavily_search,
)
from score_segments import ensure_score_segment_db, lookup_score_segment, score_segment_summary
from decision_engine import (
    AdmissionTextParser,
    CandidateEvidenceCollector,
    CandidateFilter,
    backfill_decision_data,
    clean_admission_display_name,
    ensure_decision_schema,
    high_rank_candidate_pool_status,
    select_focus_candidates,
)
from pdf_export import generate_report_pdf

HERE = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(HERE, ".env"))
GAOKAO_DATA_DIR = os.path.join(os.path.dirname(HERE), '高考数据')
DB_PATH = os.path.join(HERE, 'admission_clean.db')
GAOKAO_DB_PATH = os.path.join(GAOKAO_DATA_DIR, 'admission_clean.db')
GZ_PATH = os.path.join(HERE, 'admission_clean.db.gz')
GAOKAO_GZ_PATH = os.path.join(GAOKAO_DATA_DIR, 'admission_clean.db.gz')
STATIC_DIR = os.path.join(HERE, 'static')

# 优先使用高考数据目录中的数据库，如果没有则使用应用目录中的
if os.path.exists(GAOKAO_DB_PATH):
    DB_PATH = GAOKAO_DB_PATH
    GZ_PATH = GAOKAO_GZ_PATH
elif not os.path.exists(DB_PATH) and os.path.exists(GZ_PATH):
    with gzip.open(GZ_PATH, 'rb') as gz:
        with open(DB_PATH, 'wb') as f:
            shutil.copyfileobj(gz, f)
elif not os.path.exists(DB_PATH) and os.path.exists(GAOKAO_GZ_PATH):
    with gzip.open(GAOKAO_GZ_PATH, 'rb') as gz:
        with open(GAOKAO_DB_PATH, 'wb') as f:
            shutil.copyfileobj(gz, f)
    DB_PATH = GAOKAO_DB_PATH
    GZ_PATH = GAOKAO_GZ_PATH

HAS_DB = os.path.exists(DB_PATH)
if HAS_DB:
    ensure_score_segment_db(DB_PATH)
    ensure_decision_schema(DB_PATH)
    backfill_decision_data(DB_PATH)
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv('RATE_LIMIT_WINDOW_SECONDS', '60') or 60)
RATE_LIMIT_MAX_REQUESTS = int(os.getenv('RATE_LIMIT_MAX_REQUESTS', '240') or 240)
RATE_BUCKETS = {}

PROVINCES = ['北京','天津','上海','重庆','河北','山西','辽宁','吉林','黑龙江','江苏','浙江','安徽',
             '福建','江西','山东','河南','湖北','湖南','广东','广西','海南','四川','贵州','云南',
             '西藏','陕西','甘肃','青海','宁夏','新疆','内蒙古']

MAJOR_KEYWORD_ALIASES = {
    '理工科': ['工科', '理工', '计算机', '软件', '人工智能', '数据科学', '大数据', '电气', '电子', '自动化', '机械', '智能制造', '通信', '信息工程', '能源', '车辆', '土木', '材料', '测控'],
    '工科': ['计算机', '软件', '人工智能', '电气', '电子', '自动化', '机械', '智能制造', '通信', '信息工程', '能源', '车辆', '土木', '材料', '测控'],
    '理科': ['数学', '统计', '物理', '化学', '生物科学', '信息与计算科学', '应用统计'],
    '电气': ['电气', '电力', '智能电网', '能源与动力', '新能源', '自动化'],
    '电力': ['电气', '电力', '智能电网', '能源与动力'],
    '能源': ['能源与动力', '能源动力类', '新能源科学与工程', '储能科学与工程', '核工程与核技术', '智慧能源', '低碳能源', '工科试验班', '理科试验班'],
    '材料': ['材料类', '材料科学与工程', '材料物理', '材料化学', '高分子材料与工程', '纳米材料与技术', '纳米科学与工程', '功能材料', '新能源材料与器件', '材料成型及控制工程', '工科试验班', '理科试验班'],
    '机械': ['机械', '机械设计', '机械电子', '智能制造', '机器人工程', '车辆工程', '自动化'],
    '自动化': ['自动化', '机器人工程', '智能制造', '测控', '电气'],
    '电子': ['电子', '通信', '信息工程', '微电子', '集成电路'],
    '计算机': ['计算机', '软件', '人工智能', '数据科学', '大数据', '网络工程', '信息安全'],
    '医学': ['临床', '口腔', '医学影像', '麻醉', '儿科', '中医学'],
    '财经': ['金融', '会计', '财务管理', '经济', '财政', '审计'],
    '经管': ['工商管理', '管理科学', '信息管理', '会计', '金融', '经济', '市场营销'],
}

CONSTRAINT_KEYWORD_ALIASES = {
    '理工科': MAJOR_KEYWORD_ALIASES['理工科'],
    '工科': MAJOR_KEYWORD_ALIASES['工科'],
    '理科': MAJOR_KEYWORD_ALIASES['理科'],
    '土木': ['土木', '建筑', '给排水', '工程管理', '工程造价'],
    '建筑': ['建筑', '城乡规划', '风景园林', '土木'],
    '护理': ['护理', '助产'],
    '计算机': MAJOR_KEYWORD_ALIASES['计算机'],
    '食品': ['食品', '食品质量与安全', '食品科学', '食品工程', '食品营养'],
    '生物': ['生物', '生物科学', '生物工程', '生物技术'],
    '生化环材': ['生物', '化学', '化工', '环境', '材料'],
    '材料': ['材料', '冶金', '金属材料'],
    '化工': ['化工', '化学工程'],
    '环境': ['环境', '生态'],
    '医学检验': ['医学检验', '医学检验技术'],
    '医学影像': ['医学影像', '医学影像技术'],
    '口腔医学技术': ['口腔医学技术'],
    '管理类': ['管理类', '管理', '工商管理', '公共事业管理', '行政管理', '市场营销', '电子商务', '人力资源管理', '物流管理', '财务管理', '健康服务与管理', '养老服务'],
    '管理': ['管理类', '管理', '工商管理', '公共事业管理', '行政管理', '市场营销', '电子商务', '人力资源管理', '物流管理', '财务管理', '健康服务与管理', '养老服务'],
    '市场营销': ['市场营销', '营销'],
    '公共事业管理': ['公共事业管理'],
    '养老服务': ['养老服务', '智慧健康养老'],
    '外语': ['外语', '英语', '商务英语', '日语', '翻译'],
    '英语': ['英语', '商务英语', '翻译'],
    '艺术设计': ['艺术设计', '设计', '视觉传达', '环境设计', '产品设计', '数字媒体艺术'],
    '设计': ['艺术设计', '设计', '视觉传达', '环境设计', '产品设计', '数字媒体艺术'],
    '中外合作': ['中外合作', '合作办学', '国际班', '中外', '中美合作', '中英合作', '中澳合作', '中加合作', '中德合作', '中法合作', '中俄合作', '中日合作'],
    '国际班': ['国际班', '中外合作', '合作办学', '中美合作', '中英合作', '中澳合作'],
    '高收费': ['中外合作', '合作办学', '国际班', '高收费', '中美合作', '中英合作', '中澳合作', '中加合作', '中德合作', '中法合作', '中俄合作', '中日合作'],
    '民办': ['民办', '独立学院'],
    '专科': ['专科', '高职', '职业技术'],
    '高职': ['高职', '专科', '职业技术'],
}

def expand_major_keywords(keyword):
    raw_terms = [
        term.strip()
        for term in re.split(r'[,，、/\s;；]+', keyword or '')
        if term.strip()
    ]
    exact_terms = []
    expanded_terms = []
    for term in raw_terms:
        if term not in exact_terms:
            exact_terms.append(term)
        candidates = [term]
        for trigger, aliases in MAJOR_KEYWORD_ALIASES.items():
            if trigger in term or term in trigger:
                candidates.extend(aliases)
        if term.endswith('类') and len(term) > 1:
            candidates.append(term[:-1])
        for candidate in candidates:
            candidate = candidate.strip()
            if candidate and candidate not in expanded_terms:
                expanded_terms.append(candidate)
    return exact_terms, expanded_terms[:28]

def split_constraint_terms(text):
    return [
        term.strip()
        for term in re.split(r'[,，、/\s;；]+', text or '')
        if term.strip()
    ]

def expand_constraint_keywords(text):
    expanded = []
    for term in split_constraint_terms(text):
        candidates = [term]
        for trigger, aliases in CONSTRAINT_KEYWORD_ALIASES.items():
            if trigger in term or term in trigger:
                candidates.extend(aliases)
        if term.endswith('类') and len(term) > 1:
            candidates.append(term[:-1])
        for candidate in candidates:
            candidate = candidate.strip()
            if candidate and candidate not in expanded:
                expanded.append(candidate)
    return expanded[:80]

def strip_model_thinking_text(text):
    return re.sub(r'<think>[\s\S]*?(?:</think>|$)', '', str(text or ''), flags=re.IGNORECASE).strip()

def sanitize_chat_response(data):
    if not isinstance(data, dict):
        return data
    for choice in data.get('choices') or []:
        message = choice.get('message') if isinstance(choice, dict) else None
        if isinstance(message, dict) and isinstance(message.get('content'), str):
            message['content'] = strip_model_thinking_text(message.get('content'))
    return data

def province_coverage(conn, province):
    rows = conn.execute(
        """
        SELECT year, COUNT(*), SUM(CASE WHEN rank IS NOT NULL AND rank > 100 THEN 1 ELSE 0 END),
               SUM(CASE WHEN score IS NOT NULL AND score > 100 THEN 1 ELSE 0 END)
        FROM admission
        WHERE province LIKE ?
        GROUP BY year
        ORDER BY year DESC
        """,
        (f'%{province}%',),
    ).fetchall()
    sources = conn.execute(
        """
        SELECT source_file, COUNT(*)
        FROM admission
        WHERE province LIKE ?
        GROUP BY source_file
        ORDER BY COUNT(*) DESC
        LIMIT 6
        """,
        (f'%{province}%',),
    ).fetchall()
    total = sum(int(row[1] or 0) for row in rows)
    usable_rank = sum(int(row[2] or 0) for row in rows)
    usable_score = sum(int(row[3] or 0) for row in rows)
    confidence = "中"
    note = "本省历史库可作初筛参考，仍需回到当年官方计划和招生章程复核。"
    if total < 1000 or usable_rank < 200:
        confidence = "低"
        note = "本省本地录取库覆盖不足，不能直接形成可靠候选分层；应优先核对省考试院投档线、当年招生计划和本省志愿单位规则。"
    return {
        "province": province,
        "total_rows": total,
        "usable_rank_rows": usable_rank,
        "usable_score_rows": usable_score,
        "years": [{"year": row[0], "rows": row[1], "usable_rank_rows": row[2] or 0, "usable_score_rows": row[3] or 0} for row in rows],
        "top_sources": [{"source_file": row[0], "rows": row[1]} for row in sources],
        "confidence_level": confidence,
        "note": note,
    }

def query_db(province=None, school=None, major=None, limit=50):
    if not HAS_DB: return None
    conn = sqlite3.connect(DB_PATH)
    conds, params = [], []
    if province: conds.append("province LIKE ?"); params.append(f"%{province}%")
    if school: conds.append("school_name LIKE ?"); params.append(f"%{school}%")
    if major: conds.append("major_name LIKE ?"); params.append(f"%{major}%")
    if not conds: conn.close(); return None
    sql = f"SELECT province,year,category,batch,school_name,major_name,score,rank,quota,source_file FROM admission WHERE {' AND '.join(conds)} AND rank>100 ORDER BY year DESC,rank ASC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [{
        'province': r[0],
        'year': r[1],
        'category': r[2],
        'batch': r[3],
        'school_name': r[4],
        'major_name': r[5],
        'score': r[6],
        'rank': r[7],
        'quota': r[8],
        **admission_source_fields(r[1], r[9], DB_PATH),
    } for r in rows]

def web_search(query, n=5):
    results = tavily_search(query, max_results=n)
    if results:
        return [
            f"{r.get('title','联网结果')}: {r.get('content','')}"
            + (f" ({r.get('url')})" if r.get('url') else "")
            for r in results
        ]
    return ["搜索无结果。请在右上角 API 设置中配置 Tavily Key 以启用联网搜索。"]

class Handler(BaseHTTPRequestHandler):
    def _send(self, data, code=200):
        self.send_response(code)
        self.send_header('Content-Type','application/json;charset=utf-8')
        self.send_header('Access-Control-Allow-Origin','*')
        self.send_header('Access-Control-Allow-Methods','GET,POST,OPTIONS')
        self.send_header('Access-Control-Allow-Headers','Content-Type,Authorization')
        self.send_header('Cache-Control','no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma','no-cache')
        self.send_header('Expires','0')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def _read_json(self):
        try:
            length = int(self.headers.get('Content-Length') or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(length) if length else b'{}'
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            try:
                text = raw.decode('gbk')
            except Exception:
                text = raw.decode('utf-8', errors='replace')
        try:
            return json.loads(text or '{}')
        except (json.JSONDecodeError, ValueError):
            return None

    def _send_bytes(self, data, *, content_type, filename="", disposition="inline", code=200):
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Cache-Control', 'no-store')
        if filename:
            safe_name = re.sub(r'[^A-Za-z0-9._-]+', '-', filename).strip('-') or 'report.pdf'
            self.send_header('Content-Disposition', f'{disposition}; filename="{safe_name}"')
        self.end_headers()
        self.wfile.write(data)

    def _rate_limited(self):
        if RATE_LIMIT_MAX_REQUESTS <= 0:
            return False
        client = self.client_address[0] if self.client_address else 'local'
        now = time.time()
        start, count = RATE_BUCKETS.get(client, (now, 0))
        if now - start >= RATE_LIMIT_WINDOW_SECONDS:
            RATE_BUCKETS[client] = (now, 1)
            return False
        count += 1
        RATE_BUCKETS[client] = (start, count)
        return count > RATE_LIMIT_MAX_REQUESTS

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin','*')
        self.send_header('Access-Control-Allow-Methods','GET,POST,OPTIONS')
        self.send_header('Access-Control-Allow-Headers','Content-Type,Authorization')
        self.end_headers()

    def do_HEAD(self):
        parsed_path = urllib.parse.urlparse(self.path).path
        content_type = 'text/html;charset=utf-8'
        code = 200
        if parsed_path == '/ping' or parsed_path.startswith(('/api/', '/recommend', '/query', '/search')):
            content_type = 'application/json;charset=utf-8'
        elif parsed_path.startswith('/static/'):
            rel = parsed_path[len('/static/'):]
            path = os.path.join(STATIC_DIR, rel)
            if '..' in rel or rel.startswith('/') or not os.path.exists(path):
                code = 404
                content_type = 'application/json;charset=utf-8'
            else:
                content_type = mimetypes.guess_type(path)[0] or 'application/octet-stream'
        self.send_response(code)
        self.send_header('Content-Type', content_type)
        self.send_header('Access-Control-Allow-Origin','*')
        self.send_header('Cache-Control','no-store, no-cache, must-revalidate, max-age=0')
        self.end_headers()

    def do_POST(self):
      try:
        if self._rate_limited():
            return self._send({'error':'请求过于频繁，请稍后再试'},429)
        payload = self._read_json()
        if payload is None:
            return self._send({'error':'invalid json'},400)
        if self.path == '/api/chat':
            messages = payload.get('messages') or []
            if not isinstance(messages, list) or not messages:
                return self._send({'error':'messages required'},400)
            try:
                data = chat_completion(
                    messages,
                    api_key=payload.get('api_key') or None,
                    base_url=payload.get('base_url') or None,
                    model=payload.get('model') or None,
                    temperature=float(payload.get('temperature') or 0.45),
                    max_tokens=payload.get('max_tokens') or None,
                )
                return self._send(sanitize_chat_response(data))
            except Exception as e:
                return self._send({'error':str(e)},502)
        if self.path == '/api/tavily-search':
            query = (payload.get('query') or '').strip()
            if not query:
                return self._send({'results':[]})
            results = tavily_search(
                query,
                api_key=payload.get('api_key') or None,
                max_results=int(payload.get('max_results') or 3),
            )
            return self._send({'results':results})
        if self.path == '/api/model-search':
            query = (payload.get('query') or '').strip()
            if not query:
                return self._send({'results':[]})
            try:
                results = model_web_search(
                    query,
                    api_key=payload.get('api_key') or None,
                    base_url=payload.get('base_url') or None,
                    model=payload.get('model') or None,
                    provider=payload.get('provider') or None,
                    max_results=int(payload.get('max_results') or 4),
                )
                return self._send({'results':results})
            except Exception as e:
                return self._send({'error':str(e)},502)
        if self.path == '/api/policy-insight':
            province = (payload.get('province') or '').strip()
            if not province:
                return self._send({'error':'province required'},400)
            return self._send(policy_insight(
                province,
                api_key=payload.get('api_key') or None,
                web_api_key=payload.get('web_api_key') or None,
                web_base_url=payload.get('web_base_url') or None,
                web_model=payload.get('web_model') or None,
                web_provider=payload.get('web_provider') or None,
            ))
        if self.path == '/api/campus-insight':
            school = (payload.get('school') or '').strip()
            if not school:
                return self._send({'error':'school required'},400)
            return self._send(campus_life_insight(
                school,
                db_path=DB_PATH,
                major=payload.get('major') or None,
                province=payload.get('province') or None,
                api_key=payload.get('api_key') or None,
                web_api_key=payload.get('web_api_key') or None,
                web_base_url=payload.get('web_base_url') or None,
                web_model=payload.get('web_model') or None,
                web_provider=payload.get('web_provider') or None,
            ))
        if self.path == '/api/evidence-collect':
            candidate = payload.get('candidate') or {}
            profile = payload.get('profile') or {}
            if not (candidate.get('school') or candidate.get('school_name')):
                return self._send({'error':'candidate school required'},400)
            def evidence_search(query):
                return public_source_search(
                    query,
                    tavily_api_key=payload.get('api_key') or None,
                    web_api_key=payload.get('web_api_key') or None,
                    web_base_url=payload.get('web_base_url') or None,
                    web_model=payload.get('web_model') or None,
                    web_provider=payload.get('web_provider') or None,
                    max_results=4,
                )
            collector = CandidateEvidenceCollector(DB_PATH, evidence_search)
            return self._send(collector.collect(candidate, profile))
        if self.path == '/api/school-official-site':
            school = (payload.get('school') or '').strip()
            if not school:
                return self._send({'error':'school required'},400)
            return self._send(school_official_sites(
                school,
                api_key=payload.get('api_key') or None,
                web_api_key=payload.get('web_api_key') or None,
                web_base_url=payload.get('web_base_url') or None,
                web_model=payload.get('web_model') or None,
                web_provider=payload.get('web_provider') or None,
            ))
        if self.path == '/api/major-trend':
            major = (payload.get('major') or '').strip()
            if not major:
                return self._send({'error':'major required'},400)
            return self._send(major_policy_trend(
                major,
                profile=payload.get('profile') or {},
                api_key=payload.get('api_key') or None,
                web_api_key=payload.get('web_api_key') or None,
                web_base_url=payload.get('web_base_url') or None,
                web_model=payload.get('web_model') or None,
                web_provider=payload.get('web_provider') or None,
            ))
        if self.path == '/api/advisor-evidence':
            profile = payload.get('profile') or {}
            candidates = []
            seen_candidates = set()
            for item in payload.get('candidates') or []:
                school = str(item.get('school') or item.get('school_name') or '').strip()
                major = clean_admission_display_name(item.get('major') or item.get('major_name') or '', 80)
                identity = (school, major)
                if not school or identity in seen_candidates:
                    continue
                seen_candidates.add(identity)
                candidates.append({'school': school, 'major': major})
                if len(candidates) >= 3:
                    break
            sections = []
            unique_sources = []
            seen_urls = set()
            current_year = time.localtime().tm_year
            for candidate in candidates:
                query = (
                    f"{candidate['school']} {candidate['major']} {current_year} "
                    "本科招生计划 招生章程 选科要求 培养方案 site:edu.cn"
                )
                raw_results = public_source_search(
                    query,
                    tavily_api_key=payload.get('api_key') or None,
                    web_api_key=payload.get('web_api_key') or None,
                    web_base_url=payload.get('web_base_url') or None,
                    web_model=payload.get('web_model') or None,
                    web_provider=payload.get('web_provider') or None,
                    max_results=3,
                )
                results = []
                for result in raw_results[:3]:
                    url = str(result.get('url') or '').strip()
                    if not url or url in seen_urls:
                        continue
                    seen_urls.add(url)
                    host = urllib.parse.urlparse(url).netloc.lower()
                    source_type = '院校/官方来源' if ('.edu.cn' in host or host.endswith('.gov.cn')) else '公开网页'
                    row = {
                        'school': candidate['school'],
                        'major': candidate['major'],
                        'title': str(result.get('title') or '联网结果'),
                        'content': str(result.get('content') or '')[:500],
                        'url': url,
                        'source_type': source_type,
                    }
                    results.append(row)
                    unique_sources.append(row)
                sections.append({**candidate, 'query': query, 'results': results})
            return self._send({
                'profile': {
                    'province': profile.get('province') or '',
                    'subjects': profile.get('subjects') or '',
                    'rank': profile.get('rank') or 0,
                    'major': profile.get('major') or '',
                },
                'sections': sections,
                'sources': unique_sources,
                'source_count': len(unique_sources),
                'official_count': sum(1 for item in unique_sources if item['source_type'] == '院校/官方来源'),
                'candidate_count': len(candidates),
                'source_type': '咨询候选联网核验',
                'updated_at': time.strftime('%Y-%m-%d %H:%M:%S'),
            })
        if self.path == '/api/report':
            payload['_db_path'] = DB_PATH
            return self._send(build_report(payload))
        if self.path == '/api/report-pdf':
            report_text = str(payload.get('report') or '')
            if not report_text.strip():
                return self._send({'error':'report required'},400)
            tier = 'deep' if str(payload.get('report_tier') or '').lower() == 'deep' else 'basic'
            try:
                pdf_data = generate_report_pdf(
                    report_text,
                    profile=payload.get('profile') or {},
                    tier=tier,
                    draft=bool(payload.get('draft', True)),
                )
                return self._send_bytes(
                    pdf_data,
                    content_type='application/pdf',
                    filename=f'gaokao-risk-report-{tier}.pdf',
                    disposition='inline',
                )
            except Exception as e:
                return self._send({'error':f'PDF 生成失败：{e}'},500)
        return self._send({'error':'not found'},404)
      except Exception as _e:
        import traceback as _tb
        _tb.print_exc()
        try:
            return self._send({'error': f'server error: {_e}'}, 500)
        except Exception:
            pass

    def do_GET(self):
        path_only = urllib.parse.urlparse(self.path).path
        if path_only.startswith(('/api/', '/recommend', '/query', '/search')) and self._rate_limited():
            return self._send({'error':'请求过于频繁，请稍后再试'},429)
        if self.path == '/ping':
            return self._send({'ok':True,'db':HAS_DB,'app':APP_NAME})
        if self.path == '/api/config':
            return self._send(public_config())
        if self.path.startswith('/api/policy-search'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            return self._send(policy_for(qs.get('province',[''])[0]))
        if self.path.startswith('/api/adi-assessment'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            profile = {
                'family': qs.get('family',[''])[0],
                'goal': qs.get('goal',[''])[0],
            }
            return self._send(assess_major_adi(qs.get('major',[''])[0], profile))
        if self.path.startswith('/api/score-segment'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            province = qs.get('province', [''])[0]
            category = qs.get('category', [''])[0]
            try: score = int(qs.get('score', ['0'])[0])
            except: score = 0
            try: year = int(qs.get('year', ['0'])[0]) or None
            except: year = None
            segment = lookup_score_segment(DB_PATH, province, score, category, year)
            return self._send({
                'found': bool(segment),
                'segment': segment,
                'summary': score_segment_summary(DB_PATH),
            })
        if self.path.startswith('/api/school-official-site'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            school = (qs.get('school', [''])[0] or '').strip()
            api_key = (qs.get('api_key', [''])[0] or '').strip() or None
            if not school:
                return self._send({'error':'school required'},400)
            return self._send(school_official_sites(school, api_key=api_key))
        if self.path.startswith('/query') or self.path.startswith('/api/admission-query'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            rows = query_db(qs.get('province',[''])[0], qs.get('school',[''])[0], qs.get('major',[''])[0])
            return self._send({'db':rows,'count':len(rows) if rows else 0,'source_registry':source_metadata(DB_PATH)})
        if self.path.startswith('/recommend') or self.path.startswith('/api/recommend'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            prov = qs.get('province',[''])[0]
            major = qs.get('major',[''])[0]
            keyword = qs.get('keyword',[''])[0]
            avoid = qs.get('avoid',[''])[0]
            batch = qs.get('batch',[''])[0]
            category = qs.get('category',[''])[0]
            subjects = qs.get('subjects',[''])[0]
            region = qs.get('region',[''])[0]
            budget_level = qs.get('budget_level',[''])[0]
            accept_private = qs.get('accept_private',[''])[0]
            accept_cooperative = qs.get('accept_cooperative',[''])[0]
            core_goal = qs.get('core_goal',[''])[0]
            postgrad_intent = qs.get('postgrad_intent',[''])[0]
            allow_broad = qs.get('allow_broad',['0'])[0] == '1'
            try: rank = int(qs.get('rank',['0'])[0])
            except: rank = 0
            try: score = int(qs.get('score',['0'])[0])
            except: score = 0
            try: target_year = int(qs.get('year',['2026'])[0])
            except: target_year = 2026
            rank_source = None
            relaxed_keyword = False
            exact_keywords, expanded_keywords = expand_major_keywords(keyword)
            avoid_keywords = expand_constraint_keywords(avoid)
            if avoid_keywords and expanded_keywords:
                expanded_keywords = [
                    kw for kw in expanded_keywords
                    if not any(blocked in kw or kw in blocked for blocked in avoid_keywords)
                ]
            used_related_keywords = bool(set(expanded_keywords) - set(exact_keywords))
            if prov and (rank > 0 or score > 0):
                if not HAS_DB:
                    return self._send({'rank':rank,'score':score,'chong':[],'wen':[],'bao':[],'source_registry':source_metadata(DB_PATH)})
                if rank <= 0 and score > 0:
                    segment = lookup_score_segment(DB_PATH, prov, score, category)
                    if segment:
                        rank = int(segment.get('cumulative_rank') or 0)
                        rank_source = segment
                conn = sqlite3.connect(DB_PATH)
                coverage = province_coverage(conn, prov)
                local_data_context = local_admission_data_context(
                    DB_PATH,
                    prov,
                    category=category,
                    batch=batch,
                    keywords=exact_keywords or expanded_keywords,
                    rank=rank,
                    region=region,
                )
                def rec_row(r):
                    raw_major = r[1]
                    display_major = clean_admission_display_name(raw_major)
                    item = {
                        'school': r[0],
                        'major': display_major,
                        'major_raw': raw_major if display_major != raw_major else '',
                        'score': r[2],
                        'rank': r[3],
                        'year': r[4],
                        'admission_province': prov,
                        'batch': r[6] if len(r) > 6 else '',
                        'quota': r[7] if len(r) > 7 else None,
                        'category': r[8] if len(r) > 8 else '',
                        **admission_source_fields(r[4], r[5] if len(r) > 5 else None, DB_PATH),
                    }
                    parsed = AdmissionTextParser.parse(item)
                    item.update({key: parsed[key] for key in (
                        'major_main', 'included_majors', 'direction_tags', 'program_tags',
                        'restriction_tags', 'tuition_notes', 'is_major_category', 'is_special_program',
                    )})
                    for key in ('campus', 'tuition', 'subject_requirement', 'single_subject_requirement', 'physical_exam_requirement'):
                        if item.get(key) in (None, '', 0, '0') and parsed.get(key) not in (None, '', 0, '0'):
                            item[key] = parsed[key]
                    if parsed.get('language_requirement'):
                        item['foreign_language_requirement'] = parsed['language_requirement']
                    plan = conn.execute(
                        """
                        SELECT plan_count, tuition, campus, school_location, major_remark,
                               subject_requirement, single_subject_requirement,
                               physical_exam_requirement, foreign_language_requirement,
                               is_new_major, is_sino_foreign, is_private, source_url, source_year
                        FROM current_plan
                        WHERE province=? AND year=? AND school_name=? AND major_name=?
                        ORDER BY year DESC LIMIT 1
                        """,
                        (prov, target_year, r[0], r[1]),
                    ).fetchone()
                    if plan:
                        fields = (
                            'plan_count', 'tuition', 'campus', 'school_location', 'major_remark',
                            'subject_requirement', 'single_subject_requirement',
                            'physical_exam_requirement', 'foreign_language_requirement',
                            'is_new_major', 'is_sino_foreign', 'is_private',
                            'current_plan_source_url', 'current_plan_source_year',
                        )
                        item.update(dict(zip(fields, plan)))
                    school_profile = conn.execute(
                        """
                        SELECT province, city, public_or_private, school_level, school_tags,
                               campuses, official_website, admissions_website
                        FROM school_profile WHERE school_name=? LIMIT 1
                        """,
                        (r[0],),
                    ).fetchone()
                    if school_profile:
                        fields = (
                            'school_province', 'city', 'public_or_private', 'school_level',
                            'school_tags', 'campuses', 'official_website', 'admissions_website',
                        )
                        item.update(dict(zip(fields, school_profile)))
                    return item
                base = "province LIKE ? AND (score>0 OR rank>0)"
                bp = [f'%{prov}%']
                if batch and batch != '其他': base += " AND COALESCE(batch,'') LIKE ?"; bp.append(f'%{batch}%')
                if category: base += " AND COALESCE(category,'') LIKE ?"; bp.append(f'%{category.replace("类", "")}%')
                if major: base += " AND major_name LIKE ?"; bp.append(f'%{major}%')
                if expanded_keywords:
                    kw_conds = []
                    for kw in expanded_keywords:
                        kw_conds.append("major_name LIKE ?")
                        bp.append(f'%{kw}%')
                    base += " AND (" + " OR ".join(kw_conds) + ")"
                if avoid_keywords:
                    for kw in avoid_keywords:
                        base += " AND COALESCE(major_name,'') NOT LIKE ?"
                        bp.append(f'%{kw}%')
                    if any(kw in ('专科', '高职', '职业技术') for kw in avoid_keywords):
                        for kw in ('专科', '高职', '职业技术'):
                            base += " AND COALESCE(batch,'') NOT LIKE ?"
                            bp.append(f'%{kw}%')

                chong = []; wen = []; bao = []

                # Try rank-based first, fall back to score-based
                if rank > 0:
                    chong = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base} AND rank>0 AND rank<? AND rank>=? ORDER BY rank DESC LIMIT 50",
                        bp+[rank, max(1,int(rank*0.85))]).fetchall()]
                    wen = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base} AND rank>0 AND rank>=? AND rank<=? ORDER BY rank ASC LIMIT 50",
                        bp+[rank, int(rank*1.3)]).fetchall()]
                    bao = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base} AND rank>0 AND rank>? AND rank<=? ORDER BY rank ASC LIMIT 50",
                        bp+[int(rank*1.3), int(rank*1.6)]).fetchall()]

                # Only broaden explicitly. Silent broad fallback makes a changed major look unchanged.
                if not (chong or wen or bao) and keyword and allow_broad:
                    relaxed_keyword = True
                    broad_base = "province LIKE ?"
                    broad_params = [f'%{prov}%']
                    if batch and batch != '其他': broad_base += " AND COALESCE(batch,'') LIKE ?"; broad_params.append(f'%{batch}%')
                    if category: broad_base += " AND COALESCE(category,'') LIKE ?"; broad_params.append(f'%{category.replace("类", "")}%')
                    for blocked in avoid_keywords:
                        broad_base += " AND COALESCE(major_name,'') NOT LIKE ?"
                        broad_params.append(f'%{blocked}%')
                    chong = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {broad_base} AND rank>0 AND rank<? AND rank>=? ORDER BY rank DESC LIMIT 50",
                        broad_params+[rank, max(1,int(rank*0.85))]).fetchall()]
                    wen = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {broad_base} AND rank>0 AND rank>=? AND rank<=? ORDER BY rank ASC LIMIT 50",
                        broad_params+[rank, int(rank*1.3)]).fetchall()]
                    bao = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {broad_base} AND rank>0 AND rank>? AND rank<=? ORDER BY rank ASC LIMIT 50",
                        broad_params+[int(rank*1.3), int(rank*1.6)]).fetchall()]

                # If rank query returned nothing, try score-based
                if not (chong or wen or bao) and score > 0:
                    # First try with keyword
                    chong = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base} AND score>? AND score<=? ORDER BY score ASC LIMIT 80",
                        bp+[score, score+35]).fetchall()]
                    wen = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base} AND score>=? AND score<=? ORDER BY score ASC LIMIT 50",
                        bp+[score-25, score+35]).fetchall()]
                    bao = [rec_row(r) for r in
                        conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base} AND score>=? AND score<? ORDER BY score DESC LIMIT 50",
                        bp+[score-50, score-25]).fetchall()]
                    # Only broaden explicitly. Otherwise return empty and let the UI explain the keyword miss.
                    if not (chong or wen or bao) and allow_broad:
                        relaxed_keyword = True
                        base2 = "province LIKE ? AND score>0"
                        bp2 = [f'%{prov}%']
                        if batch and batch != '其他': base2 += " AND COALESCE(batch,'') LIKE ?"; bp2.append(f'%{batch}%')
                        if category: base2 += " AND COALESCE(category,'') LIKE ?"; bp2.append(f'%{category.replace("类", "")}%')
                        for blocked in avoid_keywords:
                            base2 += " AND COALESCE(major_name,'') NOT LIKE ?"
                            bp2.append(f'%{blocked}%')
                        chong = [rec_row(r) for r in
                            conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base2} AND score>? AND score<=? ORDER BY score ASC LIMIT 80",
                            bp2+[score, score+40]).fetchall()]
                        wen = [rec_row(r) for r in
                            conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base2} AND score>=? AND score<=? ORDER BY score ASC LIMIT 50",
                            bp2+[score-15, score+15]).fetchall()]
                        bao = [rec_row(r) for r in
                            conn.execute(f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {base2} AND score>=? AND score<? ORDER BY score DESC LIMIT 50",
                            bp2+[score-40, score-15]).fetchall()]
                initial_recall_count = len({
                    (item.get('school'), item.get('major'))
                    for item in (chong + wen + bao)
                })
                target_text = f"{keyword} {major}"
                if prov == '重庆' and 0 < rank <= 3000 and '保研' in core_goal and any(word in target_text for word in ('能源', '材料')) and initial_recall_count < 30:
                    recall_keywords = [
                        '能源与动力', '能源动力类', '新能源', '储能', '核工程', '材料类', '材料科学',
                        '材料物理', '材料化学', '高分子', '纳米', '功能材料', '新能源材料',
                        '工科试验班', '理科试验班', '电气工程', '化学工程', '资源循环', '智慧能源',
                    ]
                    recall_where = "province LIKE ? AND rank>0"
                    recall_params = [f'%{prov}%']
                    if batch and batch != '其他':
                        recall_where += " AND COALESCE(batch,'') LIKE ?"
                        recall_params.append(f'%{batch}%')
                    if category:
                        recall_where += " AND COALESCE(category,'') LIKE ?"
                        recall_params.append(f'%{category.replace("类", "")}%')
                    recall_where += " AND (" + " OR ".join("major_name LIKE ?" for _ in recall_keywords) + ")"
                    recall_params.extend(f'%{word}%' for word in recall_keywords)
                    recalled_rows = conn.execute(
                        f"SELECT school_name,major_name,score,rank,year,source_file,batch,quota,category FROM admission WHERE {recall_where} ORDER BY ABS(rank-?) ASC LIMIT 240",
                        recall_params + [rank],
                    ).fetchall()
                    existing = {(item.get('school'), item.get('major')) for item in (chong + wen + bao)}
                    for raw in recalled_rows:
                        recalled = rec_row(raw)
                        identity = (recalled.get('school'), recalled.get('major'))
                        if identity in existing:
                            continue
                        existing.add(identity)
                        historical_rank = int(recalled.get('rank') or 0)
                        if historical_rank < rank:
                            chong.append(recalled)
                        elif historical_rank <= int(rank * 1.3):
                            wen.append(recalled)
                        else:
                            bao.append(recalled)
                    initial_recall_count = len(existing)
                conn.close()
                has_recommendations = bool(chong or wen or bao)
                match_status = (
                    'broadened' if relaxed_keyword else
                    'related_match' if used_related_keywords and has_recommendations else
                    'keyword_match' if expanded_keywords and has_recommendations else
                    'no_keyword_match' if expanded_keywords else
                    'broad'
                )
                filter_profile = {
                    'province': prov,
                    'rank': rank,
                    'batch': batch,
                    'subjects': subjects,
                    'major': keyword or major,
                    'avoid': avoid,
                    'region': region,
                    'budget_level': budget_level,
                    'accept_private': accept_private,
                    'accept_cooperative': accept_cooperative,
                    'goal': core_goal,
                    'core_goal': core_goal,
                    'postgrad_intent': postgrad_intent,
                }
                recall_status = high_rank_candidate_pool_status(filter_profile, {'chong': chong, 'wen': wen, 'bao': bao})
                filtered = CandidateFilter(filter_profile, DB_PATH).apply({'chong': chong, 'wen': wen, 'bao': bao}).as_dict()
                if region:
                    def region_first(item):
                        historical_rank = int(item.get('rank') or 0)
                        rank_gap = abs(historical_rank - rank) if rank and historical_rank else 10**9
                        return (0 if item.get('is_preferred_region') else 1, rank_gap)
                    for pool_name in ('chong', 'wen', 'bao', 'pending_verification', 'backup'):
                        filtered[pool_name] = sorted(filtered[pool_name], key=region_first)
                provisional_buckets = {
                    'chong': list(filtered['chong']),
                    'wen': list(filtered['wen']),
                    'bao': list(filtered['bao']),
                }
                for pending_item in filtered['pending_verification']:
                    original_bucket = pending_item.get('original_bucket')
                    if original_bucket in provisional_buckets:
                        provisional_buckets[original_bucket].append(pending_item)
                chong = filtered['chong']
                wen = filtered['wen']
                bao = filtered['bao']
                focus_candidates = select_focus_candidates(filtered, 15)
                return self._send({
                    'rank':rank,
                    'score':score,
                    'rank_source': rank_source,
                    'query_keyword': keyword,
                    'exact_keywords': exact_keywords,
                    'expanded_keywords': expanded_keywords,
                    'avoid_keywords': avoid_keywords,
                    'relaxed_keyword': relaxed_keyword,
                    'match_status': match_status,
                    'chong':chong,
                    'wen':wen,
                    'bao':bao,
                    'pending_verification':filtered['pending_verification'],
                    'provisional_buckets': provisional_buckets,
                    'backup':filtered['backup'],
                    'excluded':filtered['excluded'],
                    'focus_candidates':focus_candidates,
                    'filter_summary':filtered['filter_summary'],
                    'initial_recall_count': initial_recall_count,
                    'candidate_pool_recall': recall_status,
                    'local_admission_context': local_data_context,
                    'source_registry':source_metadata(DB_PATH),
                    'province_coverage': coverage,
                    'score_segment_summary': score_segment_summary(DB_PATH),
                    'query_context': {
                        'province': prov,
                        'category': category,
                        'batch': batch,
                        'rank': rank,
                        'score': score,
                        'keyword': keyword,
                        'avoid': avoid,
                        'region': region,
                        'target_year': target_year,
                    },
                    'policy':policy_for(prov),
                })
            return self._send({'error':'need province and rank or score'},400)
        if self.path.startswith('/search'):
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            q = qs.get('q',[''])[0]
            if q: return self._send({'results':web_search(q)})
            return self._send({'results':[]})

        parsed_path = urllib.parse.urlparse(self.path).path
        if parsed_path.startswith('/static/'):
            rel = parsed_path[len('/static/'):]
            if '..' not in rel and not rel.startswith('/'):
                return self._send_file(os.path.join(STATIC_DIR, rel))

        # Serve the main UI page.
        index_path = os.path.join(STATIC_DIR, 'index.html')
        if os.path.exists(index_path):
            return self._send_file(index_path, content_type='text/html;charset=utf-8')
        return self._send({'error':'static/index.html not found'},404)

    def log_message(self, format, *args):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith(('/api/', '/recommend', '/query', '/search', '/ping')):
            print(f"[REQ] {self.command} {parsed.path}")

    def _send_file(self, path, content_type=None):
        if not os.path.exists(path) or not os.path.isfile(path):
            return self._send({'error':'not found'},404)
        ctype = content_type or mimetypes.guess_type(path)[0] or 'application/octet-stream'
        self.send_response(200)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control','no-store, no-cache, must-revalidate, max-age=0')
        self.end_headers()
        with open(path, 'rb') as f:
            shutil.copyfileobj(f, self.wfile)

def main():
    port = 8765
    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    print(f'{APP_NAME}: http://127.0.0.1:{port}/')
    print(f'数据库: {"已加载" if HAS_DB else "未找到"}')
    print(f'LLM服务端配置: {"已配置" if public_config()["llm_server_configured"] else "未配置，可在浏览器本地填写"}')
    try: server.serve_forever()
    except KeyboardInterrupt: server.shutdown(); print('\n已停止')

if __name__ == '__main__': main()
