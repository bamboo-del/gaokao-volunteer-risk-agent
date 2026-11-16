#!/usr/bin/env python3
"""Decision rules, candidate filtering, evidence persistence, and report review."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Callable, Iterable
from urllib.parse import urlparse


CHONGQING_2026_POLICY_URL = (
    "https://jw.cq.gov.cn/zwxx_209/gggs/202604/"
    "t20260430_15650391_wap.html"
)


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS policy_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    province TEXT NOT NULL,
    category TEXT NOT NULL,
    batch TEXT NOT NULL,
    volunteer_mode TEXT NOT NULL,
    volunteer_unit TEXT NOT NULL,
    volunteer_count INTEGER,
    has_major_adjustment INTEGER NOT NULL DEFAULT 0,
    source_url TEXT,
    source_year INTEGER,
    updated_at TEXT NOT NULL,
    UNIQUE(year, province, category, batch)
);

CREATE TABLE IF NOT EXISTS admission_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    province TEXT NOT NULL,
    category TEXT,
    batch TEXT,
    school_code TEXT,
    school_name TEXT NOT NULL,
    major_code TEXT,
    major_name TEXT,
    min_score INTEGER,
    min_rank INTEGER,
    avg_score REAL,
    avg_rank REAL,
    plan_count INTEGER,
    actual_admit_count INTEGER,
    campus TEXT,
    tuition REAL,
    subject_requirement TEXT,
    source_type TEXT,
    source_url TEXT,
    source_year INTEGER,
    confidence_level TEXT
);

CREATE TABLE IF NOT EXISTS current_plan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL,
    province TEXT NOT NULL,
    batch TEXT NOT NULL,
    school_code TEXT,
    school_name TEXT NOT NULL,
    major_code TEXT,
    major_name TEXT NOT NULL,
    plan_count INTEGER,
    tuition REAL,
    campus TEXT,
    school_location TEXT,
    major_remark TEXT,
    subject_requirement TEXT,
    single_subject_requirement TEXT,
    physical_exam_requirement TEXT,
    foreign_language_requirement TEXT,
    is_new_major INTEGER,
    is_sino_foreign INTEGER,
    is_private INTEGER,
    source_url TEXT,
    source_year INTEGER,
    UNIQUE(year, province, batch, school_name, major_name)
);

CREATE TABLE IF NOT EXISTS school_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school_code TEXT,
    school_name TEXT NOT NULL UNIQUE,
    province TEXT,
    city TEXT,
    public_or_private TEXT,
    school_level TEXT,
    school_tags TEXT,
    campuses TEXT,
    official_website TEXT,
    admissions_website TEXT
);

CREATE TABLE IF NOT EXISTS school_living_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_school_name TEXT NOT NULL,
    canonical_school_name TEXT NOT NULL,
    school_name_key TEXT NOT NULL,
    province TEXT,
    batch_level TEXT,
    public_or_private TEXT,
    gradient TEXT,
    major_recommendation TEXT,
    school_location TEXT,
    dorm_condition TEXT NOT NULL,
    campus_facilities TEXT,
    source_file TEXT NOT NULL,
    source_sheet TEXT NOT NULL,
    source_row_start INTEGER NOT NULL,
    source_row_end INTEGER NOT NULL,
    source_hash TEXT,
    imported_at TEXT NOT NULL,
    UNIQUE(source_file, source_sheet, source_row_start)
);

CREATE TABLE IF NOT EXISTS current_plan_2026 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    year INTEGER NOT NULL DEFAULT 2026,
    province TEXT NOT NULL,
    batch TEXT NOT NULL,
    school_code TEXT,
    school_name TEXT NOT NULL,
    major_code TEXT,
    major_name TEXT NOT NULL,
    plan_count INTEGER,
    tuition REAL,
    campus TEXT,
    school_location TEXT,
    subject_requirement TEXT,
    single_subject_requirement TEXT,
    physical_exam_requirement TEXT,
    foreign_language_requirement TEXT,
    major_remark TEXT,
    is_sino_foreign INTEGER NOT NULL DEFAULT 0,
    is_private INTEGER NOT NULL DEFAULT 0,
    source_url TEXT,
    source_level TEXT,
    source_year INTEGER,
    updated_at TEXT NOT NULL,
    UNIQUE(year, province, batch, school_name, major_name)
);

CREATE TABLE IF NOT EXISTS candidate_evidence (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    candidate_id TEXT NOT NULL,
    school_name TEXT NOT NULL,
    major_name TEXT,
    evidence_type TEXT NOT NULL,
    source_level TEXT NOT NULL,
    source_url TEXT NOT NULL,
    source_title TEXT,
    source_excerpt TEXT,
    supported_fields TEXT,
    publish_date TEXT,
    crawled_at TEXT NOT NULL,
    review_status TEXT NOT NULL DEFAULT 'pending',
    content_hash TEXT NOT NULL,
    UNIQUE(candidate_id, evidence_type, content_hash)
);

CREATE TABLE IF NOT EXISTS major_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    target_direction TEXT NOT NULL,
    major_name TEXT NOT NULL,
    match_type TEXT NOT NULL,
    explanation TEXT,
    typical_path TEXT,
    postgrad_need_level TEXT,
    ai_risk_level TEXT,
    high_intensity_level TEXT,
    UNIQUE(target_direction, major_name)
);

CREATE TABLE IF NOT EXISTS city_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city TEXT NOT NULL,
    province TEXT,
    region_group TEXT,
    living_cost_level TEXT,
    industry_fit_tags TEXT,
    internship_opportunity_level TEXT,
    transport_cost_from_chongqing TEXT,
    preferred_match_level TEXT,
    UNIQUE(city, province)
);

CREATE TABLE IF NOT EXISTS plan_change_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school_name TEXT NOT NULL,
    major_name TEXT NOT NULL,
    province TEXT NOT NULL,
    year INTEGER NOT NULL,
    plan_count INTEGER,
    previous_plan_count INTEGER,
    plan_change_rate REAL,
    trend_label TEXT,
    source_url TEXT,
    source_file TEXT,
    UNIQUE(school_name, major_name, province, year)
);

CREATE TABLE IF NOT EXISTS school_campus_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school_name TEXT NOT NULL,
    campus TEXT NOT NULL,
    city TEXT,
    district TEXT,
    transport_note TEXT,
    facility_note TEXT,
    source_url TEXT,
    source_level TEXT,
    updated_at TEXT,
    UNIQUE(school_name, campus)
);

CREATE TABLE IF NOT EXISTS postgrad_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school_name TEXT NOT NULL,
    major_name TEXT,
    recommendation_rate REAL,
    postgraduate_rate REAL,
    source_url TEXT,
    source_level TEXT,
    source_year INTEGER,
    updated_at TEXT,
    has_postgrad_recommendation_qualification INTEGER,
    school_recommendation_rate REAL,
    college_recommendation_rate REAL,
    major_recommendation_rate REAL,
    recommendation_destination TEXT,
    discipline_strength TEXT,
    category_diversion_affects_postgrad TEXT,
    UNIQUE(school_name, major_name, source_year)
);

CREATE TABLE IF NOT EXISTS report_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    report_tier TEXT NOT NULL,
    delivery_status TEXT NOT NULL,
    candidate_count INTEGER NOT NULL,
    main_pool_count INTEGER NOT NULL,
    pending_count INTEGER NOT NULL,
    deep_verified_count INTEGER NOT NULL,
    average_completeness REAL NOT NULL,
    review_json TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS major_profile (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    major_code TEXT,
    major_name TEXT NOT NULL UNIQUE,
    major_category TEXT,
    target_direction_tags TEXT,
    ai_risk_level TEXT,
    postgrad_need_level TEXT,
    civil_service_fit_level TEXT,
    high_intensity_level TEXT,
    typical_courses TEXT,
    typical_paths TEXT
);

CREATE TABLE IF NOT EXISTS evidence_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,
    school_name TEXT,
    major_name TEXT,
    source_type TEXT NOT NULL,
    source_grade TEXT NOT NULL,
    platform TEXT,
    title TEXT,
    url TEXT NOT NULL,
    publish_date TEXT,
    crawl_time TEXT NOT NULL,
    excerpt TEXT,
    content_hash TEXT NOT NULL,
    reliability_score REAL NOT NULL,
    used_in_report INTEGER NOT NULL DEFAULT 0,
    review_status TEXT NOT NULL DEFAULT 'pending',
    UNIQUE(content_hash)
);

CREATE TABLE IF NOT EXISTS folk_archive (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    school_name TEXT NOT NULL,
    major_name TEXT,
    platform TEXT,
    content_excerpt TEXT,
    publish_year INTEGER,
    author_identity TEXT,
    risk_tags TEXT,
    sentiment TEXT,
    confidence_level TEXT,
    source_link TEXT,
    collected_at TEXT,
    review_status TEXT
);

CREATE TABLE IF NOT EXISTS review_issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    case_id TEXT NOT NULL,
    section TEXT,
    issue_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT NOT NULL,
    auto_fix_suggestion TEXT,
    human_resolution TEXT,
    resolved INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS decision_migrations (
    name TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL,
    detail TEXT
);

CREATE INDEX IF NOT EXISTS idx_policy_lookup
    ON policy_rules(province, year, category, batch);
CREATE INDEX IF NOT EXISTS idx_current_plan_lookup
    ON current_plan(province, year, batch, school_name, major_name);
CREATE INDEX IF NOT EXISTS idx_school_living_lookup
    ON school_living_profile(canonical_school_name, school_name_key);
CREATE INDEX IF NOT EXISTS idx_current_plan_2026_lookup
    ON current_plan_2026(province, year, batch, school_name, major_name);
CREATE INDEX IF NOT EXISTS idx_candidate_evidence_lookup
    ON candidate_evidence(candidate_id, source_level, review_status);
CREATE INDEX IF NOT EXISTS idx_major_mapping_lookup
    ON major_mapping(target_direction, major_name, match_type);
CREATE INDEX IF NOT EXISTS idx_city_profile_lookup
    ON city_profile(city, province);
CREATE INDEX IF NOT EXISTS idx_plan_change_lookup
    ON plan_change_history(school_name, major_name, province, year);
CREATE INDEX IF NOT EXISTS idx_report_audit_case
    ON report_audit_log(case_id, report_tier, created_at);
CREATE INDEX IF NOT EXISTS idx_evidence_candidate
    ON evidence_sources(school_name, major_name, source_grade, review_status);
CREATE INDEX IF NOT EXISTS idx_review_case
    ON review_issues(case_id, severity, resolved);
"""


MAJOR_MAPPING_SEEDS = (
    ("机械", "机械设计制造及其自动化", "core", "机械方向核心专业，覆盖设计、制造、工艺与设备。", "制造业、装备、研发、工艺", "中高", "中", "中高"),
    ("机械", "机械工程", "core", "机械方向核心专业，基础宽、后续分流空间大。", "机械研发、制造、设备", "中高", "中", "中高"),
    ("机械", "机械电子工程", "core", "机械与控制、电子融合，属于机械核心延伸。", "机电系统、自动化设备、控制", "高", "中", "高"),
    ("机械", "智能制造工程", "adjacent", "制造、自动化与数据融合，属于机械相邻方向。", "智能工厂、工业软件、自动化", "高", "中", "高"),
    ("机械", "车辆工程", "adjacent", "机械在汽车与新能源交通场景的行业化方向。", "汽车、新能源车、轨道交通", "中高", "中", "中高"),
    ("机械", "机器人工程", "adjacent", "机械、控制与编程交叉，学校培养质量差异较大。", "机器人、控制、系统集成", "高", "中高", "高"),
    ("机械", "装甲车辆工程", "adjacent", "车辆工程的国防特色方向，就业口径较窄。", "军工车辆、装备制造", "中高", "中", "高"),
    ("机械", "自动化", "weak", "与机械在控制和装备场景交叉，但培养主线不同。", "控制、电气、自动化", "高", "中", "高"),
    ("机械", "电气工程及其自动化", "weak", "属于电气方向，只能作为跨方向备选。", "电力、电气设备、控制", "中高", "中", "高"),
    ("机械", "电子信息类", "weak", "属于电子信息方向，与机械仅有应用交叉。", "电子、通信、嵌入式", "高", "中高", "高"),
    ("计算机", "计算机科学与技术", "core", "计算机方向核心专业。", "软件、系统、算法、研发", "中高", "高", "高"),
    ("计算机", "软件工程", "core", "工程化软件开发核心方向。", "软件开发、测试、架构", "中高", "高", "高"),
    ("计算机", "网络工程", "core", "计算机网络与基础设施核心方向。", "网络、安全、运维", "中高", "中", "中高"),
    ("计算机", "信息安全", "adjacent", "计算机安全细分方向。", "安全、攻防、合规", "高", "中高", "高"),
    ("计算机", "数据科学与大数据技术", "adjacent", "计算机、统计与数据工程交叉。", "数据工程、分析、算法", "高", "高", "高"),
    ("计算机", "人工智能", "adjacent", "计算机算法与应用方向，读研价值较高。", "算法、模型、AI应用", "高", "高", "高"),
    ("电气", "电气工程及其自动化", "core", "电气方向核心专业。", "电网、电气设备、控制", "中高", "中", "高"),
    ("电气", "智能电网信息工程", "adjacent", "电气与信息化交叉方向。", "电网、能源互联网", "高", "中", "高"),
    ("电气", "能源与动力工程", "adjacent", "与电力能源场景相邻，但培养主线不同。", "能源、电厂、动力设备", "中高", "中", "中高"),
    ("自动化", "自动化", "core", "控制系统与自动化核心专业。", "控制、工业自动化、嵌入式", "高", "中", "高"),
    ("自动化", "测控技术与仪器", "adjacent", "测量、控制与仪器交叉方向。", "仪器、测控、自动化", "中高", "中", "高"),
    ("自动化", "机器人工程", "adjacent", "控制、机械与编程交叉。", "机器人、系统集成", "高", "中高", "高"),
    ("人工智能", "人工智能", "core", "人工智能方向核心专业。", "算法、模型、AI应用", "高", "高", "高"),
    ("人工智能", "智能科学与技术", "core", "智能系统与算法方向。", "算法、智能系统", "高", "高", "高"),
    ("人工智能", "数据科学与大数据技术", "adjacent", "数据工程与算法应用相邻方向。", "数据、算法、平台", "高", "高", "高"),
)


CITY_PROFILE_SEEDS = (
    ("重庆", "重庆", "西南核心", "中", "智能制造,汽车,电子信息,软件", "高", "低", "高"),
    ("成都", "四川", "西南核心", "中高", "电子信息,软件,航空航天,智能制造", "高", "低", "高"),
    ("上海", "上海", "长三角", "高", "金融,软件,智能制造,汽车,集成电路", "高", "高", "高"),
    ("杭州", "浙江", "长三角", "高", "软件,互联网,人工智能,智能制造", "高", "高", "高"),
    ("宁波", "浙江", "长三角", "中高", "制造,港航,汽车,新材料", "高", "高", "高"),
    ("南京", "江苏", "长三角", "中高", "软件,电子信息,智能制造,高校科研", "高", "中高", "高"),
    ("苏州", "江苏", "长三角", "高", "制造,电子信息,生物医药,外企", "高", "高", "高"),
    ("无锡", "江苏", "长三角", "中高", "集成电路,物联网,制造", "高", "中高", "高"),
    ("常州", "江苏", "长三角", "中", "新能源,装备制造,汽车", "高", "中", "高"),
    ("合肥", "安徽", "长三角", "中", "科研,新能源,显示,智能制造", "高", "中", "中高"),
    ("武汉", "湖北", "中部核心", "中", "高校科研,光电子,汽车,软件", "高", "低", "中高"),
    ("长沙", "湖南", "中部核心", "中", "工程机械,智能制造,软件", "高", "低", "中高"),
    ("广州", "广东", "珠三角", "高", "汽车,软件,商贸,智能制造", "高", "高", "高"),
    ("深圳", "广东", "珠三角", "高", "电子信息,软件,人工智能,新能源", "高", "高", "高"),
    ("佛山", "广东", "珠三角", "中高", "家电,装备制造,机器人", "高", "中高", "高"),
    ("东莞", "广东", "珠三角", "中高", "电子制造,机器人,智能制造", "高", "中高", "高"),
    ("北京", "北京", "京津冀", "高", "高校科研,软件,人工智能,央企", "高", "高", "中高"),
    ("天津", "天津", "京津冀", "中高", "航空航天,汽车,装备制造", "高", "中高", "中"),
    ("青岛", "山东", "山东半岛", "中高", "海洋,家电,制造,软件", "高", "中高", "中高"),
    ("济南", "山东", "山东半岛", "中", "软件,装备制造,科研", "中高", "中", "中"),
    ("西安", "陕西", "西北核心", "中", "航空航天,军工,电子信息,高校科研", "高", "中", "中"),
    ("郑州", "河南", "中部核心", "中", "交通物流,装备制造,电子信息", "中高", "低", "中"),
    ("南昌", "江西", "中部", "中", "航空,电子信息,汽车", "中", "中", "中"),
    ("厦门", "福建", "东南沿海", "高", "电子信息,软件,商贸", "高", "高", "高"),
    ("福州", "福建", "东南沿海", "中高", "软件,电子信息,新能源", "中高", "中高", "高"),
    ("大连", "辽宁", "东北沿海", "中高", "软件,船舶,装备制造", "中高", "高", "低"),
    ("沈阳", "辽宁", "东北", "中", "装备制造,航空,汽车", "中高", "中高", "低"),
    ("哈尔滨", "黑龙江", "东北", "中", "航空航天,军工,高校科研", "中高", "高", "低"),
    ("兰州", "甘肃", "西北", "中", "能源,化工,科研", "中", "中", "低"),
    ("昆明", "云南", "西南", "中", "旅游,生物,区域服务", "中", "中", "中"),
)


def ensure_decision_schema(db_path: str) -> None:
    """Create decision-support tables and seed verified policy facts."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(SCHEMA_SQL)
        plan_columns = {row[1] for row in conn.execute("PRAGMA table_info(plan_change_history)")}
        if "previous_plan_count" not in plan_columns:
            conn.execute("ALTER TABLE plan_change_history ADD COLUMN previous_plan_count INTEGER")
        postgrad_columns = {row[1] for row in conn.execute("PRAGMA table_info(postgrad_profile)")}
        for column, column_type in {
            "has_postgrad_recommendation_qualification": "INTEGER",
            "school_recommendation_rate": "REAL",
            "college_recommendation_rate": "REAL",
            "major_recommendation_rate": "REAL",
            "recommendation_destination": "TEXT",
            "discipline_strength": "TEXT",
            "category_diversion_affects_postgrad": "TEXT",
        }.items():
            if column not in postgrad_columns:
                conn.execute(f"ALTER TABLE postgrad_profile ADD COLUMN {column} {column_type}")
        plan_2026_columns = {row[1] for row in conn.execute("PRAGMA table_info(current_plan_2026)")}
        for column, column_type in {
            "single_subject_requirement": "TEXT",
            "major_remark": "TEXT",
        }.items():
            if column not in plan_2026_columns:
                conn.execute(f"ALTER TABLE current_plan_2026 ADD COLUMN {column} {column_type}")
        conn.execute(
            """
            INSERT INTO policy_rules (
                year, province, category, batch, volunteer_mode, volunteer_unit,
                volunteer_count, has_major_adjustment, source_url, source_year, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(year, province, category, batch) DO UPDATE SET
                volunteer_mode=excluded.volunteer_mode,
                volunteer_unit=excluded.volunteer_unit,
                volunteer_count=excluded.volunteer_count,
                has_major_adjustment=excluded.has_major_adjustment,
                source_url=excluded.source_url,
                source_year=excluded.source_year,
                updated_at=excluded.updated_at
            """,
            (
                2026, "重庆", "普通类", "本科批", "专业平行志愿",
                "1个专业（类）+1个学校", 96, 0,
                CHONGQING_2026_POLICY_URL, 2026, now,
            ),
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO major_mapping (
                target_direction, major_name, match_type, explanation, typical_path,
                postgrad_need_level, ai_risk_level, high_intensity_level
            ) VALUES (?,?,?,?,?,?,?,?)
            """,
            MAJOR_MAPPING_SEEDS,
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO city_profile (
                city, province, region_group, living_cost_level, industry_fit_tags,
                internship_opportunity_level, transport_cost_from_chongqing, preferred_match_level
            ) VALUES (?,?,?,?,?,?,?,?)
            """,
            CITY_PROFILE_SEEDS,
        )
        conn.commit()
    finally:
        conn.close()


SCHOOL_NAME_ALIASES = {
    "信阳师范学院": "信阳师范大学",
    "铁道警察学院": "郑州警察学院",
    "嘉兴学院": "嘉兴大学",
    "蚌埠医学院": "蚌埠医科大学",
    "重庆科技学院": "重庆科技大学",
    "湖南理工大学": "湖南理工学院",
    "佛山科学技术学院": "佛山大学",
    "云南艺术学院文华学院": "昆明传媒学院",
    "海南医学院": "海南医科大学",
}


def normalize_school_name_key(value: str) -> str:
    """Build a stable school-name key without erasing geographic qualifiers."""
    text = str(value or "").strip().translate(str.maketrans({"（": "(", "）": ")"}))
    text = re.sub(r"\[[^\]]*\]$", "", text)
    text = re.sub(r"(?:\d{2,3}专业组.*|专业组\d{2,3}.*)$", "", text)
    text = re.sub(r"[·•・\s]", "", text)
    return text


def school_name_lookup_keys(value: str) -> list[str]:
    """Return progressively broader keys for annotated workbook/candidate names."""
    current = normalize_school_name_key(value)
    keys = [current] if current else []
    trailing_tags = re.compile(
        r"(?:985|211|双一流|省属一本|省重点|行业特色|A类)"
        r"(?:[/、,，\s]*(?:985|211|双一流|省属一本|省重点|行业特色|A类))*$"
    )
    stripped = trailing_tags.sub("", current)
    if stripped and stripped not in keys:
        keys.append(stripped)
    current = stripped
    while current:
        shorter = re.sub(r"\([^()]*\)$", "", current)
        if shorter == current:
            shorter = re.sub(r"\([^()]*$", "", current)
        if shorter == current or not shorter:
            break
        current = shorter
        if current not in keys:
            keys.append(current)
    return keys


def canonical_school_alias(value: str) -> str:
    keys = school_name_lookup_keys(value)
    base = keys[-1] if keys else str(value or "").strip()
    return SCHOOL_NAME_ALIASES.get(base, base)


def local_school_living_profile(
    db_path: str, school: str, *, batch_level: str | None = None,
) -> dict[str, Any]:
    """Read dorm/campus-life facts from the local spreadsheet import only."""
    school = str(school or "").strip()
    if not db_path or not school:
        return {"found": False, "school": school, "variants": []}
    keys = school_name_lookup_keys(school)
    alias = canonical_school_alias(school)
    alias_keys = school_name_lookup_keys(alias)
    lookup_keys = list(dict.fromkeys([*keys, *alias_keys]))
    names = list(dict.fromkeys([school, alias]))
    placeholders_names = ",".join("?" for _ in names)
    placeholders_keys = ",".join("?" for _ in lookup_keys)
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            f"""
            SELECT * FROM school_living_profile
            WHERE canonical_school_name IN ({placeholders_names})
               OR school_name_key IN ({placeholders_keys})
            ORDER BY
                CASE WHEN batch_level=? THEN 0 ELSE 1 END,
                source_row_start ASC
            """,
            [*names, *lookup_keys, str(batch_level or "")],
        ).fetchall()
    except sqlite3.Error:
        rows = []
    finally:
        if conn is not None:
            conn.close()
    variants = [dict(row) for row in rows]
    if not variants:
        return {
            "found": False,
            "school": school,
            "canonical_school_name": alias,
            "variants": [],
            "source_type": "本地宿舍资料库",
            "message": "本地宿舍资料库暂未收录该校，不自动联网搜索宿舍信息。",
        }
    primary = variants[0]
    return {
        "found": True,
        "school": school,
        "canonical_school_name": primary.get("canonical_school_name") or alias,
        "dorm_condition": primary.get("dorm_condition") or "",
        "campus_facilities": primary.get("campus_facilities") or "",
        "school_location": primary.get("school_location") or "",
        "variants": variants,
        "source_type": "本地表格导入",
        "confidence_level": "本地资料：保留表格原始描述，入学当年仍以学校通知为准",
        "updated_at": primary.get("imported_at") or "",
        "message": f"本地库命中 {len(variants)} 条宿舍记录；宿舍信息不再联网搜索。",
    }


def backfill_trust_data(db_path: str) -> dict[str, int]:
    """One-time V0.3 backfill for plan history and the dedicated 2026 plan table."""
    ensure_decision_schema(db_path)
    conn = sqlite3.connect(db_path)
    try:
        done = conn.execute(
            "SELECT 1 FROM decision_migrations WHERE name='trust_backfill_v03'"
        ).fetchone()
        if done:
            return {
                "current_plan_2026": conn.execute("SELECT COUNT(*) FROM current_plan_2026").fetchone()[0],
                "plan_change_history": conn.execute("SELECT COUNT(*) FROM plan_change_history").fetchone()[0],
            }
        table_names = {
            row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
        if "current_plan" in table_names:
            conn.execute(
                """
                INSERT OR IGNORE INTO current_plan_2026 (
                    year, province, batch, school_code, school_name, major_code, major_name,
                    plan_count, tuition, campus, school_location, subject_requirement,
                    physical_exam_requirement, foreign_language_requirement,
                    is_sino_foreign, is_private, source_url, source_level, source_year, updated_at
                )
                SELECT year, province, batch, school_code, school_name, major_code, major_name,
                       plan_count, tuition, campus, school_location, subject_requirement,
                       physical_exam_requirement, foreign_language_requirement,
                       COALESCE(is_sino_foreign,0), COALESCE(is_private,0), source_url,
                       CASE WHEN source_url LIKE 'http%' THEN 'S' ELSE '待核验' END,
                       source_year, ?
                FROM current_plan WHERE year=2026
                """,
                (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),),
            )
        if "admission_plans" in table_names:
            conn.execute(
                """
                WITH yearly AS (
                    SELECT school_name, COALESCE(major_name,'' ) AS major_name, province, year,
                           MAX(quota) AS plan_count, MAX(source_file) AS source_file
                    FROM admission_plans
                    WHERE year BETWEEN 2023 AND 2026 AND quota IS NOT NULL AND quota>0
                    GROUP BY school_name, COALESCE(major_name,''), province, year
                ), compared AS (
                    SELECT *, LAG(plan_count) OVER (
                        PARTITION BY school_name, major_name, province ORDER BY year
                    ) AS previous_plan
                    FROM yearly
                )
                INSERT OR IGNORE INTO plan_change_history (
                    school_name, major_name, province, year, plan_count,
                    previous_plan_count, plan_change_rate, trend_label, source_url, source_file
                )
                SELECT school_name, major_name, province, year, plan_count,
                       previous_plan,
                       CASE WHEN previous_plan>0 THEN (plan_count-previous_plan)*1.0/previous_plan END,
                       CASE
                           WHEN plan_count<=2 THEN '小计划高波动'
                           WHEN previous_plan IS NULL THEN '历史样本不足'
                           WHEN (plan_count-previous_plan)*1.0/previous_plan<=-0.30 THEN '明显缩招'
                           WHEN (plan_count-previous_plan)*1.0/previous_plan>=0.30 THEN '明显扩招'
                           WHEN ABS((plan_count-previous_plan)*1.0/previous_plan)>=0.15 THEN '计划波动'
                           ELSE '相对稳定'
                       END,
                       '', source_file
                FROM compared
                """
            )
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        detail = json.dumps(
            {
                "current_plan_2026": conn.execute("SELECT COUNT(*) FROM current_plan_2026").fetchone()[0],
                "plan_change_history": conn.execute("SELECT COUNT(*) FROM plan_change_history").fetchone()[0],
            },
            ensure_ascii=False,
        )
        conn.execute(
            "INSERT INTO decision_migrations(name, applied_at, detail) VALUES(?,?,?)",
            ("trust_backfill_v03", now, detail),
        )
        conn.commit()
        return json.loads(detail)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def backfill_decision_data(db_path: str) -> dict[str, int]:
    """One-time migration of usable legacy history into the richer decision schema."""
    ensure_decision_schema(db_path)
    backfill_trust_data(db_path)
    conn = sqlite3.connect(db_path)
    try:
        done = conn.execute(
            "SELECT 1 FROM decision_migrations WHERE name='decision_backfill_v1'"
        ).fetchone()
        if done:
            return {
                "admission_history": conn.execute("SELECT COUNT(*) FROM admission_history").fetchone()[0],
                "current_plan": conn.execute("SELECT COUNT(*) FROM current_plan").fetchone()[0],
                "school_profile": conn.execute("SELECT COUNT(*) FROM school_profile").fetchone()[0],
                "major_profile": conn.execute("SELECT COUNT(*) FROM major_profile").fetchone()[0],
            }
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(
            """
            INSERT INTO admission_history (
                year, province, category, batch, school_name, major_name,
                min_score, min_rank, plan_count, source_type, source_year, confidence_level
            )
            SELECT year, province, category, batch, school_name, major_name,
                   score, rank, quota, '本地历史录取库', year, '中：需以官方来源复核'
            FROM admission
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO current_plan (
                year, province, batch, school_name, major_name, plan_count,
                major_remark, source_year
            )
            SELECT year, province, COALESCE(batch, ''), school_name,
                   COALESCE(major_name, ''), MAX(quota),
                   '历史招生计划来源文件：' || COALESCE(MAX(source_file), '未记录'), year
            FROM admission_plans
            GROUP BY year, province, COALESCE(batch, ''), school_name, COALESCE(major_name, '')
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO school_profile (school_name)
            SELECT DISTINCT school_name FROM admission WHERE school_name IS NOT NULL AND school_name<>''
            """
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO major_profile (major_name, target_direction_tags)
            SELECT DISTINCT major_name,
                CASE
                    WHEN major_name LIKE '%计算机%' OR major_name LIKE '%软件%' THEN '计算机'
                    WHEN major_name LIKE '%人工智能%' OR major_name LIKE '%智能科学%' THEN '人工智能'
                    WHEN major_name LIKE '%电气%' OR major_name LIKE '%电力%' THEN '电气'
                    WHEN major_name LIKE '%自动化%' OR major_name LIKE '%机器人工程%' THEN '自动化'
                    WHEN major_name LIKE '%机械%' OR major_name LIKE '%车辆工程%' THEN '机械'
                    ELSE ''
                END
            FROM admission WHERE major_name IS NOT NULL AND major_name<>''
            """
        )
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute(
            "INSERT INTO decision_migrations(name, applied_at, detail) VALUES(?,?,?)",
            ("decision_backfill_v1", now, "legacy admission/admission_plans migrated"),
        )
        conn.commit()
        return {
            "admission_history": conn.execute("SELECT COUNT(*) FROM admission_history").fetchone()[0],
            "current_plan": conn.execute("SELECT COUNT(*) FROM current_plan").fetchone()[0],
            "school_profile": conn.execute("SELECT COUNT(*) FROM school_profile").fetchone()[0],
            "major_profile": conn.execute("SELECT COUNT(*) FROM major_profile").fetchone()[0],
        }
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_policy_rule(
    db_path: str, province: str, year: int = 2026,
    category: str = "普通类", batch: str = "本科批",
) -> dict[str, Any] | None:
    if not db_path:
        return None
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT * FROM policy_rules
            WHERE province=? AND year=? AND category=? AND batch=?
            LIMIT 1
            """,
            (province, year, category, batch),
        ).fetchone()
        if not row:
            return None
        data = dict(row)
        data["has_major_adjustment"] = bool(data["has_major_adjustment"])
        return data
    except sqlite3.Error:
        return None
    finally:
        if conn is not None:
            conn.close()


TARGET_DIRECTIONS: dict[str, tuple[str, ...]] = {
    "计算机": ("计算机", "软件", "网络工程", "信息安全", "数据科学", "大数据"),
    "人工智能": ("人工智能", "智能科学", "机器学习", "数据科学"),
    "电气": ("电气", "电力", "智能电网", "能源与动力"),
    "自动化": ("自动化", "机器人工程", "测控", "智能制造"),
    "机械": ("机械", "车辆工程", "机器人工程", "智能制造"),
    "能源": ("能源", "能源动力", "新能源", "储能", "核工程", "低碳", "智慧能源"),
    "材料": ("材料", "材料类", "材料科学", "材料物理", "材料化学", "高分子", "纳米材料", "功能材料"),
}

NON_TARGET_MAIN_WORDS = (
    "财务管理", "会计", "金融", "法学", "医学", "护理", "教育", "师范",
    "材料", "化学", "环境", "土木", "工商管理", "市场营销",
)

NORTHEAST_WORDS = (
    "东北", "辽宁", "吉林", "黑龙江", "沈阳", "大连", "长春", "哈尔滨",
    "大庆", "齐齐哈尔", "牡丹江", "佳木斯", "延边",
)
NORTHWEST_REMOTE_WORDS = (
    "西北", "新疆", "西藏", "甘肃", "宁夏", "青海", "内蒙古", "兰州",
    "银川", "乌鲁木齐", "石河子", "喀什", "呼和浩特",
)
EAST_SOUTH_PREFERENCES = ("江浙沪", "东部", "东南", "南方", "沿海", "长三角", "珠三角")
REGION_PROVINCE_GROUPS = {
    "长三角": ("上海", "江苏", "浙江", "安徽"),
    "江浙沪": ("上海", "江苏", "浙江"),
    "珠三角": ("广东",),
    "京津冀": ("北京", "天津", "河北"),
}


def _terms(value: Any) -> list[str]:
    return [item for item in re.split(r"[,，、/;；\s+]+", str(value or "")) if item]


def _contains(text: str, words: Iterable[str]) -> bool:
    return any(word and word in text for word in words)


def _region_province_match(region: str, school_province: str) -> bool:
    if not region or not school_province:
        return False
    return any(
        trigger in region and school_province in provinces
        for trigger, provinces in REGION_PROVINCE_GROUPS.items()
    ) or school_province in _terms(region)


def _candidate_text(candidate: dict[str, Any]) -> str:
    return " ".join(
        str(candidate.get(key) or "")
        for key in ("school", "school_name", "major", "major_name", "batch", "school_location", "school_province", "city", "major_remark")
    )


def _target_aliases(target: str) -> tuple[str, ...]:
    aliases: list[str] = []
    for direction, words in TARGET_DIRECTIONS.items():
        if direction in target or _contains(target, words):
            aliases.extend(words)
    return tuple(dict.fromkeys(aliases or _terms(target)))


def high_rank_candidate_pool_status(
    profile: dict[str, Any], buckets: dict[str, list[dict[str, Any]]], minimum: int = 30,
) -> dict[str, Any]:
    target = str(profile.get("major") or profile.get("target_major") or "")
    goal = str(profile.get("core_goal") or profile.get("goal") or "")
    required = (
        profile.get("province") == "重庆"
        and 0 < int(profile.get("rank") or 0) <= 3000
        and "保研" in goal
        and any(word in target for word in ("能源", "材料"))
    )
    identities = {
        (
            str(item.get("school") or item.get("school_name") or ""),
            str(item.get("major") or item.get("major_name") or ""),
        )
        for bucket in ("chong", "wen", "bao", "pending_verification", "backup")
        for item in buckets.get(bucket) or []
    }
    count = len(identities)
    return {
        "minimum_required": minimum if required else 0,
        "candidate_count": count,
        "meets_minimum": (not required) or count >= minimum,
        "recall_required": required,
        "shortfall": max(minimum - count, 0) if required else 0,
    }


MAJOR_MATCH_LABELS = {
    "core_match": "核心匹配",
    "adjacent_match": "相邻匹配",
    "weak_match": "弱相关",
    "off_target": "不匹配",
    "special_program": "特殊项目（非目标主专业）",
}


class AdmissionTextParser:
    """Parse admission-major text without treating project packaging as the main major."""

    CATEGORY_WORDS = ("材料类", "能源动力类", "电气类", "工科试验班", "理科试验班", "试验班", "拔尖班", "卓越班")
    PROGRAM_WORDS = ("拔尖人才计划", "卓越人才班", "院士特色班", "精英人才项目", "国际化人才创新班", "卓越班", "拔尖班")

    @classmethod
    def parse(cls, raw: dict[str, Any] | str) -> dict[str, Any]:
        source = raw if isinstance(raw, dict) else {}
        major_raw = str(
            source.get("major") or source.get("major_name") or source.get("raw_major") or raw or ""
        ).strip()
        extra_text = " ".join(str(source.get(key) or "") for key in (
            "major_remark", "remark", "description", "raw_text", "school_location",
            "subject_requirement", "foreign_language_requirement", "physical_exam_requirement",
        ))
        text = re.sub(r"\s+", " ", f"{major_raw} {extra_text}").strip()
        main_match = re.match(r"^\s*([^（(｜|；;，,]{1,80})", major_raw)
        major_main = (main_match.group(1) if main_match else major_raw).strip(" -—")

        included: list[str] = []
        existing_included = source.get("included_majors")
        if isinstance(existing_included, (list, tuple)):
            included.extend(str(item).strip() for item in existing_included if str(item).strip())
        for match in re.finditer(r"包含专业\s*[:：]\s*([^；;。\n（）()]{2,240})", text):
            included.extend(
                item.strip() for item in re.split(r"[、,，;；/]+", match.group(1)) if item.strip()
            )

        parentheses = [item.strip() for item in re.findall(r"[（(]([^）)]{1,160})[）)]", major_raw)]
        program_tags = [word for word in cls.PROGRAM_WORDS if word in text]
        direction_tags = [
            item for item in parentheses
            if not any(word in item for word in cls.PROGRAM_WORDS)
            and not item.startswith(("包含专业", "办学地点"))
        ]
        restriction_tags = []
        language_requirement = ""
        physical_exam_requirement = ""
        language_match = re.search(r"只招[^，。；;]{0,12}(?:英语|日语|俄语)[^，。；;]{0,10}考生", text)
        if language_match:
            language_requirement = language_match.group(0)
            restriction_tags.append(language_requirement)
        physical_patterns = (
            r"(?:色弱、?色盲|色盲、?色弱)[^，。；;]{0,12}(?:限报|不予录取)",
            r"单色识别不全[^，。；;]{0,12}(?:限报|不予录取)",
        )
        physical_hits = [m.group(0) for pattern in physical_patterns for m in re.finditer(pattern, text)]
        if physical_hits:
            physical_exam_requirement = "；".join(dict.fromkeys(physical_hits))
            restriction_tags.extend(physical_hits)

        campus = str(source.get("campus") or "").strip()
        if not campus:
            campus_match = re.search(r"办学地点\s*[:：]\s*([^，,；;。\s]{2,24})", text)
            if campus_match:
                campus = campus_match.group(1)
            else:
                campus_match = re.search(r"([\u4e00-\u9fff]{2,18}(?:校区|校本部))", text)
                if campus_match:
                    campus = campus_match.group(1)
        campus = re.sub(r"[）)】\]。，,；;]+$", "", campus).replace("校本纸", "校本部").strip()

        fee_matches = [int(value) for value in re.findall(r"(\d{4,6})\s*元\s*/\s*年", text)]
        tuition = source.get("tuition") or (fee_matches[0] if fee_matches else None)
        tuition_notes = ""
        tuition_note_match = re.search(r"[^。；;]{0,40}\d{4,6}\s*元\s*/\s*年[^。；;]{0,50}", text)
        if tuition_note_match:
            tuition_notes = tuition_note_match.group(0).strip(" ，,；;")

        subject_requirement = str(source.get("subject_requirement") or "").strip()
        if not subject_requirement and any(word in text for word in ("选科", "选考科目", "首选科目", "再选科目")):
            subjects = [name for name in ("物理", "化学", "生物", "政治", "历史", "地理") if name in text]
            subject_requirement = "+".join(subjects[:3])

        single_subject_requirement = str(source.get("single_subject_requirement") or "").strip()
        single_match = re.search(r"(?:数学|英语|语文|外语)[^，。；;]{0,12}(?:不低于|达到|须达)\s*\d+\s*分", text)
        if single_match:
            single_subject_requirement = single_match.group(0)

        is_major_category = any(word in major_main for word in cls.CATEGORY_WORDS)
        is_special_program = bool(program_tags) or any(word in major_raw for word in ("创新班", "特色班", "人才班", "项目"))
        return {
            "school_name": str(source.get("school") or source.get("school_name") or ""),
            "major_raw": major_raw,
            "major_main": major_main,
            "major_category": major_main if is_major_category else "",
            "included_majors": list(dict.fromkeys(included)),
            "direction_tags": list(dict.fromkeys(direction_tags)),
            "program_tags": list(dict.fromkeys(program_tags)),
            "restriction_tags": list(dict.fromkeys(restriction_tags)),
            "campus": campus,
            "tuition": tuition,
            "tuition_notes": tuition_notes,
            "subject_requirement": subject_requirement,
            "language_requirement": language_requirement or str(source.get("foreign_language_requirement") or ""),
            "physical_exam_requirement": physical_exam_requirement or str(source.get("physical_exam_requirement") or ""),
            "single_subject_requirement": single_subject_requirement,
            "major_remark": str(source.get("major_remark") or ""),
            "is_major_category": is_major_category,
            "is_special_program": is_special_program,
        }


def clean_admission_display_name(value: Any, max_length: int = 120) -> str:
    """Clean import artifacts for UI display while callers retain the raw field."""
    text = str(value or "").strip().replace("校本纸", "校本部")
    previous = None
    while text != previous:
        previous = text
        text = text.replace("（（", "（").replace("））", "）").replace("((", "(").replace("))", ")")
    text = re.sub(r"\s+", " ", text).strip()
    if max_length > 3 and len(text) > max_length:
        text = text[: max_length - 1].rstrip("，,、；;（(") + "…"
    return text


class MajorDiversionRisk:
    REQUIRED_VERIFICATION = (
        "大类内包含专业", "大类分流时间", "分流规则", "是否自由选择",
        "是否按绩点排名", "是否承诺目标专业", "是否影响保研竞争",
    )

    @classmethod
    def assess(cls, parsed: dict[str, Any]) -> dict[str, Any]:
        if not parsed.get("is_major_category"):
            return {
                "is_major_category": False, "diversion_risk_level": "low",
                "diversion_basis": "单一主专业，未触发大类分流核验。", "required_verification": [],
            }
        text = " ".join([
            str(parsed.get("major_raw") or ""), str(parsed.get("major_remark") or ""),
            " ".join(parsed.get("direction_tags") or []),
        ])
        if any(word in text for word in ("专业任选", "自由选择", "承诺专业")):
            level, basis = "low", "文本明确出现大类内专业任选/自由选择，仍需以正式分流办法复核。"
        elif any(word in text for word in ("按绩点", "择优分流", "排名分流")):
            level, basis = "high", "文本显示分流受绩点或排名约束。"
        elif parsed.get("included_majors"):
            level, basis = "medium", "已识别大类内包含专业，但分流时间和选择规则尚未核验。"
        else:
            level, basis = "unknown", "识别为大类/试验班，但未取得包含专业与分流规则。"
        return {
            "is_major_category": True, "diversion_risk_level": level,
            "diversion_basis": basis, "required_verification": list(cls.REQUIRED_VERIFICATION),
        }


class MajorMatcher:
    ENERGY_CORE = (
        "能源与动力工程", "新能源科学与工程", "储能科学与工程", "核工程与核技术", "新能源材料与器件",
    )
    MATERIAL_CORE = (
        "材料科学与工程", "材料物理", "材料化学", "高分子材料与工程", "纳米材料与技术",
        "纳米科学与工程", "功能材料", "新能源材料与器件", "材料成型及控制工程", "材料类",
    )
    ENERGY_CATEGORY_CORE = ("能源动力类",)
    ADJACENT = (
        "化学工程与工艺", "能源化学", "资源循环科学与工程", "环境工程", "电气工程及其自动化",
        "智慧能源工程", "低碳能源",
    )
    WEAK = ("机械类", "机械工程", "自动化类", "自动化", "工科试验班", "理科试验班")
    OFF_TARGET_MAIN = ("英语", "商务英语", "翻译", "财务管理", "法学", "医学", "教育学", "工商管理", "市场营销")

    def __init__(self, target: str):
        self.target = str(target or "")

    def match(self, parsed: dict[str, Any]) -> dict[str, Any]:
        main = str(parsed.get("major_main") or "")
        included = list(parsed.get("included_majors") or [])
        directions = list(parsed.get("direction_tags") or [])
        program_tags = list(parsed.get("program_tags") or [])
        combined = " ".join([main, *included, *directions])
        target_energy = "能源" in self.target or any(word in self.target for word in ("新能源", "储能", "核工程"))
        target_material = "材料" in self.target or any(word in self.target for word in ("高分子", "纳米", "功能材料"))

        if any(main == word or main.startswith(word) for word in self.OFF_TARGET_MAIN):
            packaged = (target_energy and any(word in " ".join([*directions, *program_tags, parsed.get("major_raw") or ""]) for word in ("能源", "电力"))) or (
                target_material and "材料" in " ".join([*directions, *program_tags, parsed.get("major_raw") or ""])
            )
            match_type = "special_program" if packaged else "off_target"
            return self._result(match_type, parsed, "主专业决定培养主线；括号内项目名称不能把语言/管理专业改判为能源或材料工科。")

        core_terms: tuple[str, ...] = ()
        if target_energy:
            core_terms += self.ENERGY_CORE + self.ENERGY_CATEGORY_CORE
        if target_material:
            core_terms += self.MATERIAL_CORE
        if core_terms and any(word in combined for word in core_terms):
            return self._result("core", parsed, "主专业或大类包含专业命中能源/材料核心培养方向。")
        if (target_energy or target_material) and any(word in combined for word in self.ADJACENT):
            return self._result("adjacent", parsed, "培养方向与能源/材料存在明确课程或产业交叉。")
        if (target_energy or target_material) and any(word in combined for word in self.WEAK):
            return self._result("weak", parsed, "属于相邻工科或未明确包含目标专业的试验班。")
        return self._result("off_target", parsed, "主专业及已解析包含专业均未命中目标方向。")

    @staticmethod
    def _result(match_type: str, parsed: dict[str, Any], explanation: str) -> dict[str, Any]:
        legacy = {
            "core": "core_match", "adjacent": "adjacent_match", "weak": "weak_match",
            "off_target": "off_target", "special_program": "special_program",
        }[match_type]
        diversion = MajorDiversionRisk.assess(parsed)
        label = MAJOR_MATCH_LABELS[legacy]
        if match_type == "core" and diversion["is_major_category"]:
            label = "核心匹配（大类分流待核验）"
        return {
            **parsed, **diversion, "match_type": match_type,
            "major_match_type": legacy, "major_match_label": label,
            "major_match_explanation": explanation,
            "typical_path": "核验培养方案、大类分流规则与深造出口" if diversion["is_major_category"] else "核验培养方案与深造出口",
        }


def _target_directions(target: str) -> list[str]:
    directions = []
    for direction, words in TARGET_DIRECTIONS.items():
        if direction in target or _contains(target, words):
            directions.append(direction)
    return list(dict.fromkeys(directions))


def major_match_profile(target: str, major: Any, db_path: str | None = None) -> dict[str, Any]:
    """Classify a candidate major as core, adjacent, weak, or off-target."""
    target = str(target or "").strip()
    parsed = AdmissionTextParser.parse(major)
    major_text = " ".join([
        str(parsed.get("major_main") or ""),
        " ".join(parsed.get("included_majors") or []),
        " ".join(parsed.get("direction_tags") or []),
    ]).strip()
    diversion = MajorDiversionRisk.assess(parsed)
    if not target:
        return {
            **parsed, **diversion, "match_type": "core",
            "major_match_type": "core_match", "major_match_label": "未限定方向",
            "major_match_explanation": "用户未限定目标专业方向。", "typical_path": "待补充目标方向",
        }
    directions = _target_directions(target)
    if any(direction in ("能源", "材料") for direction in directions):
        result = MajorMatcher(target).match(parsed)
        result["target_direction"] = "、".join(direction for direction in directions if direction in ("能源", "材料"))
        return result

    main = str(parsed.get("major_main") or "")
    aliases = _target_aliases(target)
    if any(main == word or main.startswith(word) for word in MajorMatcher.OFF_TARGET_MAIN):
        packaged = aliases and _contains(str(parsed.get("major_raw") or ""), aliases)
        match_type = "special_program" if packaged else "off_target"
        result = MajorMatcher._result(
            match_type, parsed,
            "主专业是语言/管理等非目标培养主线，项目包装不能替代主专业判断。",
        )
        result["target_direction"] = directions[0] if directions else target
        return result
    rows: list[tuple[str, str, str, str, str]] = []
    if db_path and directions:
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            placeholders = ",".join("?" for _ in directions)
            rows = conn.execute(
                f"""
                SELECT target_direction, major_name, match_type, explanation, typical_path
                FROM major_mapping WHERE target_direction IN ({placeholders})
                """,
                directions,
            ).fetchall()
        except sqlite3.Error:
            rows = []
        finally:
            if conn is not None:
                conn.close()
    if not rows:
        rows = [seed[:5] for seed in MAJOR_MAPPING_SEEDS if seed[0] in directions]
    rank = {"core": 3, "adjacent": 2, "weak": 1}
    matches = [row for row in rows if str(row[1]) and str(row[1]) in major_text]
    if matches:
        best = max(matches, key=lambda row: (rank.get(str(row[2]), 0), len(str(row[1]))))
        match_type = f"{best[2]}_match"
        return {
            **parsed, **diversion, "match_type": str(best[2]),
            "major_match_type": match_type,
            "major_match_label": MAJOR_MATCH_LABELS[match_type],
            "major_match_explanation": best[3] or "按本地专业关系表判定。",
            "typical_path": best[4] or "待核验培养方案与就业路径",
            "target_direction": best[0],
        }
    if aliases and _contains(major_text, aliases) and not _contains(main, NON_TARGET_MAIN_WORDS):
        return {
            **parsed, **diversion, "match_type": "core",
            "major_match_type": "core_match", "major_match_label": MAJOR_MATCH_LABELS["core_match"],
            "major_match_explanation": "专业名称直接命中用户目标方向关键词。",
            "typical_path": "需结合培养方案继续核对", "target_direction": directions[0] if directions else target,
        }
    return {
        **parsed, **diversion, "match_type": "off_target",
        "major_match_type": "off_target", "major_match_label": MAJOR_MATCH_LABELS["off_target"],
        "major_match_explanation": "专业未命中目标方向的核心、相邻或弱相关映射。",
        "typical_path": "不进入主候选", "target_direction": directions[0] if directions else target,
    }


def calculate_rank_margin(historical_rank: Any, user_rank: Any) -> dict[str, Any]:
    try:
        historical = int(float(historical_rank or 0))
        user = int(float(user_rank or 0))
    except (TypeError, ValueError):
        historical, user = 0, 0
    if historical <= 0 or user <= 0:
        return {"rank_gap": None, "rank_gap_ratio": None, "rank_band": "unknown", "rank_band_label": "位次待核验"}
    gap = historical - user
    ratio = gap / user
    if ratio >= 0.20:
        band = "safe"
    elif ratio >= 0.05:
        band = "stable"
    elif ratio >= -0.10:
        band = "borderline"
    elif ratio >= -0.20:
        band = "reach"
    else:
        band = "high_risk"
    labels = {
        "safe": "安全边际较足", "stable": "相对稳妥", "borderline": "临界区间",
        "reach": "冲刺区间", "high_risk": "高风险冲刺", "unknown": "位次待核验",
    }
    return {
        "rank_gap": gap,
        "rank_gap_ratio": round(ratio, 4),
        "rank_band": band,
        "rank_band_label": labels[band],
    }


def _level_score(value: str, *, reverse_cost: bool = False) -> float:
    scores = {"低": 90, "中": 70, "中高": 55, "高": 35}
    if reverse_cost:
        return scores.get(value, 60)
    return {"低": 40, "中": 60, "中高": 75, "高": 90}.get(value, 60)


def calculate_city_score(candidate: dict[str, Any], profile: dict[str, Any], db_path: str | None = None) -> dict[str, Any]:
    city = str(candidate.get("city") or candidate.get("school_location") or "").strip()
    school_province = str(candidate.get("school_province") or "").strip()
    location_text = " ".join(str(candidate.get(key) or "") for key in ("school", "school_name", "city", "school_location", "school_province"))
    stored: dict[str, Any] = {}
    if db_path and city:
        conn = None
        try:
            conn = sqlite3.connect(db_path)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                "SELECT * FROM city_profile WHERE city=? OR ? LIKE '%'||city||'%' ORDER BY CASE WHEN city=? THEN 0 ELSE 1 END LIMIT 1",
                (city, city, city),
            ).fetchone()
            stored = dict(row) if row else {}
        except sqlite3.Error:
            stored = {}
        finally:
            if conn is not None:
                conn.close()
    region = str(profile.get("region") or "")
    prefers_east_south = _contains(region, EAST_SOUTH_PREFERENCES)
    explicitly_accepts_remote = _contains(region, ("东北", "西北", "全国", "地域不限", "都可以"))
    region_conflict = bool(
        prefers_east_south and not explicitly_accepts_remote
        and _contains(location_text, NORTHEAST_WORDS + NORTHWEST_REMOTE_WORDS)
    )
    region_group = str(stored.get("region_group") or "")
    preferred_region = bool(
        not region or _contains(location_text + region_group, _terms(region))
        or _region_province_match(region, school_province)
        or (prefers_east_south and _contains(region_group, ("长三角", "珠三角", "东南沿海")))
    )
    region_score = 25 if region_conflict else (95 if preferred_region else 60)
    target_words = _target_aliases(str(profile.get("major") or ""))
    industry_tags = str(stored.get("industry_fit_tags") or "")
    industry_score = 85 if target_words and _contains(industry_tags, target_words) else (70 if industry_tags else 55)
    postgrad_score = 85 if _contains(city + industry_tags, ("高校", "科研", "北京", "上海", "南京", "武汉", "西安", "成都")) else 60
    living_score = _level_score(str(stored.get("living_cost_level") or "中"), reverse_cost=True)
    if str(profile.get("budget_level") or "") == "HIGH":
        living_score = max(living_score, 65)
    internship_score = _level_score(str(stored.get("internship_opportunity_level") or "中"))
    transport_score = _level_score(str(stored.get("transport_cost_from_chongqing") or "中"), reverse_cost=True)
    score = round(
        region_score * 0.25 + industry_score * 0.25 + postgrad_score * 0.15
        + living_score * 0.15 + internship_score * 0.15 + transport_score * 0.05
    )
    benefits = []
    costs = []
    if industry_score >= 75:
        benefits.append("产业与专业方向匹配")
    if internship_score >= 75:
        benefits.append("实习机会较集中")
    if postgrad_score >= 75:
        benefits.append("高校与读研资源较集中")
    if living_score < 55:
        costs.append("生活成本较高")
    if transport_score < 55:
        costs.append("从重庆往返成本较高")
    if region_conflict:
        costs.append("与用户地域偏好冲突")
    return {
        "city": city,
        "city_score": score,
        "region_conflict": region_conflict,
        "is_preferred_region": preferred_region,
        "city_score_components": {
            "region_preference": round(region_score), "industry_fit": round(industry_score),
            "postgrad_resources": round(postgrad_score), "living_cost": round(living_score),
            "internship": round(internship_score), "family_transport": round(transport_score),
        },
        "city_benefit_summary": "；".join(benefits) or "城市收益需补充本地产业和校区信息",
        "city_cost_summary": "；".join(costs) or "未发现明显地域或成本冲突",
        "city_profile_source": "本地城市规则表" if stored else "规则估算",
        "school_province": school_province or stored.get("province") or "",
    }


CRITICAL_EVIDENCE_FIELDS = ("plan_count", "campus", "tuition", "subject_requirement")

EVIDENCE_FIELD_SUPPORT: dict[str, set[str]] = {
    "official_plan": {"plan_count", "subject_requirement", "language_requirement", "physical_exam_requirement", "single_subject_requirement"},
    "historical_admission": {"historical_rank", "historical_score"},
    "admission_charter": {"charter", "tuition", "campus", "admission_rules"},
    "curriculum": {"major_profile", "courses", "training_plan", "major_introduction"},
    "tuition_campus": {"tuition", "campus"},
    "transfer_policy": {"transfer_policy"},
    "employment_report": {"employment", "postgrad", "recommendation_rate", "recommendation_destination"},
}


def normalize_supported_fields(evidence_type: str, fields: Iterable[str] | None) -> tuple[list[str], list[str]]:
    allowed = EVIDENCE_FIELD_SUPPORT.get(str(evidence_type or ""), set())
    requested = [str(field) for field in (fields or []) if str(field)]
    valid = list(dict.fromkeys(field for field in requested if field in allowed))
    invalid = list(dict.fromkeys(field for field in requested if field not in allowed))
    return valid, invalid


def deduplicate_evidence(evidence: Iterable[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    output: list[dict[str, Any]] = []
    invalid_reasons: list[str] = []
    seen: set[tuple[str, str, tuple[str, ...]]] = set()
    for raw in evidence or []:
        source = dict(raw)
        evidence_type = str(source.get("evidence_type") or source.get("source_type") or "")
        fields = source.get("supported_fields") or []
        if isinstance(fields, str):
            try:
                parsed_fields = json.loads(fields)
                fields = parsed_fields if isinstance(parsed_fields, list) else [fields]
            except json.JSONDecodeError:
                fields = [fields]
        valid_fields, invalid_fields = normalize_supported_fields(evidence_type, fields)
        if invalid_fields:
            invalid_reasons.append(f"{evidence_type} 不支持字段：{'、'.join(invalid_fields)}")
        source["evidence_type"] = evidence_type
        source["supported_fields"] = valid_fields
        url = str(source.get("url") or source.get("source_url") or "").strip().lower().rstrip("/")
        key = (url, evidence_type, tuple(sorted(valid_fields)))
        if key in seen:
            continue
        seen.add(key)
        output.append(source)
    return output, list(dict.fromkeys(invalid_reasons))


def calculate_evidence_completeness(candidate: dict[str, Any], evidence: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    evidence, invalid_reasons = deduplicate_evidence(evidence or candidate.get("evidence") or [])
    missing = [field for field in CRITICAL_EVIDENCE_FIELDS if candidate.get(field) in (None, "", 0, "0")]
    official_count = sum(1 for source in evidence if source.get("source_grade") == "S" or source.get("source_level") == "S")
    school_count = sum(1 for source in evidence if source.get("source_grade") == "A" or source.get("source_level") == "A")
    folk_count = sum(1 for source in evidence if source.get("source_grade") == "C" or source.get("source_level") == "C")
    score = 0.0
    score += 0.15 if candidate.get("rank") not in (None, "", 0, "0") else 0
    score += sum(0.15 for field in CRITICAL_EVIDENCE_FIELDS if field not in missing)
    score += 0.05 if candidate.get("city") or candidate.get("school_location") or candidate.get("campus") else 0
    score += min(official_count + school_count, 2) / 2 * 0.15
    source_url = candidate.get("current_plan_source_url") or candidate.get("source_url") or ""
    score += 0.05 if str(source_url).startswith(("http://", "https://")) else 0
    completeness = round(min(score, 1.0), 2)
    filled_count = len(CRITICAL_EVIDENCE_FIELDS) - len(missing)
    field_coverage_score = round(filled_count / len(CRITICAL_EVIDENCE_FIELDS), 2)
    trusted = [source for source in evidence if source.get("source_grade") in ("S", "A") or source.get("source_level") in ("S", "A")]
    has_plan = any(
        source.get("evidence_type") == "official_plan"
        and bool(set(source.get("supported_fields") or []) & {"plan_count", "subject_requirement"})
        for source in trusted
    )
    has_school_major = any(source.get("evidence_type") in ("admission_charter", "curriculum") for source in trusted)
    has_outcome = any(source.get("evidence_type") == "employment_report" for source in trusted)
    chain_reasons = []
    if not has_plan:
        chain_reasons.append("缺招生计划/选科证据")
    if not has_school_major:
        chain_reasons.append("缺招生章程或专业页面")
    if not has_outcome:
        chain_reasons.append("缺保研/升学/就业证据")
    if filled_count < 3:
        chain_reasons.append("关键字段不足3项")
    chain_reasons.extend(invalid_reasons)
    evidence_chain_valid = not chain_reasons
    can_main = completeness >= 0.75 and not missing
    can_deep = can_main and evidence_chain_valid
    return {
        "evidence": evidence,
        "evidence_completeness": completeness,
        "unique_source_count": len(evidence),
        "field_coverage_score": field_coverage_score,
        "evidence_chain_valid": evidence_chain_valid,
        "invalid_evidence_reason": "；".join(chain_reasons),
        "missing_fields": missing,
        "missing_verification_fields": missing,
        "official_evidence_count": official_count,
        "school_evidence_count": school_count,
        "folk_evidence_count": folk_count,
        "trusted_evidence_count": official_count + school_count,
        "can_enter_main_table": can_main,
        "can_enter_deep_report": can_deep,
    }


def build_candidate_risk_profile(candidate: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
    missing = candidate.get("missing_fields") or []
    rank_band = candidate.get("rank_band") or "unknown"
    plan_trend = str(candidate.get("plan_trend") or "")
    if missing:
        primary = f"关键字段缺失：{'、'.join(missing)}"
        blocking = "是"
        action = f"补齐 {'、'.join(missing)} 后重新计算分档"
    elif rank_band in ("reach", "high_risk"):
        primary = "位次安全边际不足"
        blocking = "是" if rank_band == "high_risk" else "否"
        action = "核对当年计划数，并增加后续 B/A 档承接"
    elif candidate.get("region_conflict"):
        primary = "地域偏好与城市成本冲突"
        blocking = "是"
        action = "移入地域冲突备选池，除非用户明确覆盖"
    elif "缩招" in plan_trend or "高波动" in plan_trend:
        primary = f"计划风险：{plan_trend}"
        blocking = "否"
        action = "核对 2026 计划数并下调风险预期"
    else:
        primary = "当年计划与专业事实仍需最终复核"
        blocking = "否"
        action = "对照当年官方计划书确认专业代码、校区、学费和选科"
    summary = (
        f"{candidate.get('rank_band_label') or '位次待核验'}；"
        f"专业关系{candidate.get('major_match_label') or '待判定'}；{primary}。"
    )
    return {
        "risk_summary": summary,
        "primary_risk": primary,
        "blocking_issue": blocking,
        "next_verification_action": action,
    }


def _subjects_match(requirement: str, selected: str) -> bool:
    requirement = str(requirement or "").strip()
    if not requirement:
        return True
    selected_set = set(_terms(selected))
    if not selected_set:
        return False
    if "不限" in requirement:
        return True
    required = {name for name in ("物理", "化学", "生物", "政治", "历史", "地理") if name in requirement}
    if "或" in requirement:
        return not required or bool(required & selected_set)
    return required.issubset(selected_set)


@dataclass
class CandidateFilterResult:
    chong: list[dict[str, Any]]
    wen: list[dict[str, Any]]
    bao: list[dict[str, Any]]
    pending_verification: list[dict[str, Any]]
    backup: list[dict[str, Any]]
    excluded: list[dict[str, Any]]

    def as_dict(self) -> dict[str, Any]:
        return {
            "chong": self.chong, "wen": self.wen, "bao": self.bao,
            "pending_verification": self.pending_verification,
            "backup": self.backup, "excluded": self.excluded,
            "filter_summary": {
                "main_count": len(self.chong) + len(self.wen) + len(self.bao),
                "pending_count": len(self.pending_verification),
                "backup_count": len(self.backup), "excluded_count": len(self.excluded),
            },
        }


class CandidateFilter:
    """Apply hard constraints, evidence gates, rank margin, major fit, and city fit."""

    def __init__(self, profile: dict[str, Any], db_path: str | None = None):
        self.profile = profile or {}
        self.db_path = db_path or ""
        self.target = str(self.profile.get("major") or self.profile.get("target_major") or "")
        self.target_aliases = _target_aliases(self.target)
        self.avoid_terms = _terms(self.profile.get("avoid"))
        self.region = str(self.profile.get("region") or "")

    def _excluded(self, item: dict[str, Any], reason: str, stage: str) -> dict[str, Any]:
        return {
            **item, "filter_status": "excluded", "candidate_status": "excluded",
            "filter_stage": stage, "filter_reason": reason, "can_enter_main_table": False,
            "can_enter_deep_report": False,
        }

    def evaluate(self, item: dict[str, Any], original_bucket: str) -> tuple[str, dict[str, Any]]:
        item = dict(item)
        parsed = AdmissionTextParser.parse(item)
        for field in (
            "campus", "tuition", "subject_requirement", "single_subject_requirement",
            "physical_exam_requirement", "major_remark",
        ):
            if field == "campus" and parsed.get(field) not in (None, "", 0, "0"):
                item[field] = parsed[field]
            elif item.get(field) in (None, "", 0, "0") and parsed.get(field) not in (None, "", 0, "0"):
                item[field] = parsed[field]
        if item.get("foreign_language_requirement") in (None, "") and parsed.get("language_requirement"):
            item["foreign_language_requirement"] = parsed["language_requirement"]
        item.update({
            key: parsed[key] for key in (
                "major_main", "included_majors", "direction_tags", "program_tags", "restriction_tags",
                "tuition_notes", "is_major_category", "is_special_program",
            )
        })
        text = _candidate_text(item)
        major = str(item.get("major") or item.get("major_name") or "")
        missing = []

        admission_province = str(item.get("admission_province") or item.get("province") or "")
        profile_province = str(self.profile.get("province") or "")
        if admission_province and profile_province and profile_province not in admission_province:
            return "excluded", self._excluded(item, "生源省份不匹配", "铁筛")
        profile_batch = str(self.profile.get("batch") or "")
        item_batch = str(item.get("batch") or "")
        if profile_batch and item_batch and profile_batch not in item_batch and item_batch not in profile_batch:
            return "excluded", self._excluded(item, "批次不匹配", "铁筛")
        if not _subjects_match(str(item.get("subject_requirement") or ""), str(self.profile.get("subjects") or "")):
            return "excluded", self._excluded(item, "选科要求不匹配", "铁筛")
        for requirement_key, profile_key, label in (
            ("single_subject_requirement", "single_subject_status", "单科"),
            ("physical_exam_requirement", "physical_exam_status", "体检"),
            ("foreign_language_requirement", "foreign_language_status", "语种"),
        ):
            req = str(item.get(requirement_key) or "")
            status = str(self.profile.get(profile_key) or "")
            if req and status and status in ("不满足", "不符合"):
                return "excluded", self._excluded(item, f"{label}硬要求不匹配：{req}", "铁筛")
            if req and not status:
                missing.append(requirement_key)

        if self.avoid_terms and _contains(text, self.avoid_terms):
            return "excluded", self._excluded(item, "命中用户明确排斥项", "硬筛")
        if str(self.profile.get("accept_private") or "") == "不接受" and (
            item.get("is_private") in (1, True, "1") or _contains(text, ("民办", "职业本科", "独立学院"))
        ):
            return "excluded", self._excluded(item, "用户不接受民办/职业本科", "硬筛")
        if str(self.profile.get("accept_cooperative") or "") == "不接受" and (
            item.get("is_sino_foreign") in (1, True, "1")
            or _contains(text, ("中外合作", "合作办学", "国际班", "中美合作", "中英合作", "中澳合作", "中加合作", "中德合作", "中法合作", "中俄合作", "中日合作"))
        ):
            return "excluded", self._excluded(item, "用户不接受中外合作", "硬筛")
        tuition = float(item.get("tuition") or 0)
        if str(self.profile.get("budget_level") or "") == "LOW" and (
            tuition >= 20000
            or _contains(text, ("高收费", "中外合作", "中美合作", "中英合作", "中澳合作", "中加合作", "中德合作", "中法合作", "中俄合作", "中日合作"))
        ):
            return "excluded", self._excluded(item, "谨慎型预算与高学费候选冲突", "硬筛")

        school = str(item.get("school") or item.get("school_name") or "")
        evidence = candidate_evidence(self.db_path, school, major) if self.db_path else list(item.get("evidence") or [])
        major_profile = major_match_profile(self.target, item, self.db_path)
        rank_profile = calculate_rank_margin(item.get("rank"), self.profile.get("rank") or item.get("user_rank"))
        city_profile = calculate_city_score(item, self.profile, self.db_path)
        evidence_profile = calculate_evidence_completeness(item, evidence)
        item.update(major_profile)
        item.update(rank_profile)
        item.update(city_profile)
        item.update(evidence_profile)
        postgrad_ranker = PostgradPriorityRanker(self.profile, self.db_path)
        if postgrad_ranker.active:
            item.update(postgrad_ranker.score(item))
        item["evidence"] = evidence
        item["candidate_id"] = candidate_identifier(item, self.profile)
        item["target_match"] = major_profile["major_match_type"] in ("core_match", "adjacent_match")
        item["original_bucket"] = original_bucket

        if major_profile["major_match_type"] == "off_target":
            return "excluded", self._excluded(item, "专业与目标方向不匹配", "专业匹配")
        if major_profile["major_match_type"] == "special_program":
            item.update({
                "filter_status": "backup", "candidate_status": "special_program_pool",
                "filter_stage": "专业匹配", "filter_reason": "主专业不属于目标技术主线，仅作为特殊项目备选",
                "can_enter_main_table": False, "can_enter_deep_report": False,
            })
            item.update(build_candidate_risk_profile(item, self.profile))
            return "backup", item
        if major_profile["major_match_type"] == "weak_match":
            item.update({
                "filter_status": "backup", "candidate_status": "backup_pool",
                "filter_stage": "专业匹配", "filter_reason": "弱相关专业，只能作为跨方向备选",
                "can_enter_main_table": False, "can_enter_deep_report": False,
            })
            item.update(build_candidate_risk_profile(item, self.profile))
            return "backup", item
        if item.get("region_conflict"):
            item.update({
                "filter_status": "backup", "candidate_status": "backup_pool",
                "filter_stage": "地域与城市收益", "filter_reason": "地域冲突型候选：安全也不自然进入 A/B 主表",
                "can_enter_main_table": False, "can_enter_deep_report": False,
            })
            item.update(build_candidate_risk_profile(item, self.profile))
            return "backup", item
        if item.get("rank_band") == "high_risk":
            item.update({
                "filter_status": "backup", "candidate_status": "backup_pool",
                "filter_stage": "位次安全边际", "filter_reason": "位次差低于 -20%，不建议进入主表",
                "can_enter_main_table": False, "can_enter_deep_report": False,
            })
            item.update(build_candidate_risk_profile(item, self.profile))
            return "backup", item

        bucket_threshold = {"bao": 0.75, "wen": 0.65, "chong": 0.60}.get(original_bucket, 0.75)
        critical_missing = list(evidence_profile["missing_fields"])
        if critical_missing or evidence_profile["evidence_completeness"] < bucket_threshold:
            item.update({
                "filter_status": "pending", "candidate_status": "pending_verification",
                "filter_stage": "证据完整度",
                "filter_reason": (
                    f"证据完整度 {evidence_profile['evidence_completeness']:.0%}，"
                    f"缺少 {'、'.join(critical_missing) if critical_missing else '可信来源'}"
                ),
                "can_enter_main_table": False, "can_enter_deep_report": False,
            })
            item.update(build_candidate_risk_profile(item, self.profile))
            return "pending", item

        if original_bucket == "bao" and item.get("rank_band") not in ("safe", "stable"):
            item.update({
                "filter_status": "backup", "candidate_status": "backup_pool",
                "filter_stage": "A档安全条件", "filter_reason": "A-备选：字段完整但位次安全边际不足",
                "can_enter_main_table": False, "can_enter_deep_report": False,
            })
            item.update(build_candidate_risk_profile(item, self.profile))
            return "backup", item

        item.update({
            "filter_status": "main", "candidate_status": "main_pool", "filter_stage": "可信度门槛通过",
            "filter_reason": "通过硬约束、专业关系、地域、位次边际和证据完整度检查",
            "can_enter_main_table": True,
        })
        item["can_enter_deep_report"] = bool(
            evidence_profile["can_enter_deep_report"] and item.get("blocking_issue") not in ("是", True)
        )
        item.update(build_candidate_risk_profile(item, self.profile))
        return "main", item

    def apply(self, buckets: dict[str, list[dict[str, Any]]]) -> CandidateFilterResult:
        main = {"chong": [], "wen": [], "bao": []}
        pending: list[dict[str, Any]] = []
        backup: list[dict[str, Any]] = []
        excluded: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()
        for bucket in ("chong", "wen", "bao"):
            for item in sorted(buckets.get(bucket) or [], key=lambda row: int(row.get("year") or 0), reverse=True):
                identity = (
                    str(item.get("school") or item.get("school_name") or ""),
                    str(item.get("major") or item.get("major_name") or ""),
                )
                if identity in seen:
                    continue
                seen.add(identity)
                status, evaluated = self.evaluate(item, bucket)
                if status == "excluded":
                    excluded.append(evaluated)
                elif status == "pending":
                    pending.append(evaluated)
                elif status == "backup":
                    backup.append(evaluated)
                else:
                    main[bucket].append(evaluated)
        if PostgradPriorityRanker(self.profile, self.db_path).active:
            key = lambda row: float(row.get("postgrad_priority_score") or 0)
            for rows in (main["chong"], main["wen"], main["bao"], pending, backup):
                rows.sort(key=key, reverse=True)
        return CandidateFilterResult(main["chong"], main["wen"], main["bao"], pending, backup, excluded)


def candidate_identifier(candidate: dict[str, Any], profile: dict[str, Any] | None = None) -> str:
    profile = profile or {}
    payload = "|".join(
        str(value or "") for value in (
            candidate.get("school") or candidate.get("school_name"),
            candidate.get("major") or candidate.get("major_name"),
            profile.get("province") or candidate.get("admission_province") or candidate.get("province"),
            profile.get("year") or candidate.get("year"),
        )
    )
    digest = int(hashlib.sha256(payload.encode("utf-8")).hexdigest()[:10], 16) % 10000
    province = str(profile.get("province") or candidate.get("admission_province") or candidate.get("province") or "")
    province_code = {"重庆": "CQ", "北京": "BJ", "上海": "SH", "天津": "TJ"}.get(province, "CN")
    year = int(profile.get("year") or candidate.get("year") or 2026)
    return f"CAND-{year}-{province_code}-{digest:04d}"


def plan_change_profile(db_path: str, school: str, major: str, province: str) -> dict[str, Any]:
    if not db_path:
        return {"plan_history": [], "plan_trend": "历史样本不足", "plan_change_rate": None}
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT year, plan_count, plan_change_rate, trend_label, source_url, source_file
            FROM plan_change_history
            WHERE school_name=? AND major_name=? AND province=?
            ORDER BY year
            """,
            (school, major, province),
        ).fetchall()
    except sqlite3.Error:
        rows = []
    finally:
        if conn is not None:
            conn.close()
    history = [dict(row) for row in rows]
    if not history:
        return {"plan_history": [], "plan_trend": "历史样本不足", "plan_change_rate": None}
    latest = history[-1]
    counts = [int(row.get("plan_count") or 0) for row in history if row.get("plan_count")]
    if counts and counts[-1] <= 2:
        trend = "小计划高波动"
    elif len(counts) < 2:
        trend = "历史样本不足"
    elif latest.get("plan_change_rate") is not None and float(latest["plan_change_rate"]) <= -0.30:
        trend = "明显缩招"
    elif len(counts) >= 3 and max(counts) > 0 and (max(counts) - min(counts)) / max(counts) >= 0.30:
        trend = "连续三年计划不稳定"
    else:
        trend = str(latest.get("trend_label") or "相对稳定")
    return {
        "plan_history": history,
        "plan_change_rate": latest.get("plan_change_rate"),
        "plan_trend": trend,
        "plan_count_2023": next((row["plan_count"] for row in history if row["year"] == 2023), None),
        "plan_count_2024": next((row["plan_count"] for row in history if row["year"] == 2024), None),
        "plan_count_2025": next((row["plan_count"] for row in history if row["year"] == 2025), None),
        "plan_count_2026": next((row["plan_count"] for row in history if row["year"] == 2026), None),
    }


class PostgradPriorityRanker:
    """Rank candidates for a stated 保研 goal without inventing recommendation-rate data."""

    def __init__(self, profile: dict[str, Any], db_path: str | None = None):
        self.profile = profile or {}
        self.db_path = db_path or ""

    @property
    def active(self) -> bool:
        goal = f"{self.profile.get('core_goal') or ''} {self.profile.get('goal') or ''}"
        return "保研" in goal

    def _stored(self, school: str, major: str) -> dict[str, Any]:
        if not self.db_path:
            return {}
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            row = conn.execute(
                """
                SELECT * FROM postgrad_profile
                WHERE school_name=? AND (major_name=? OR major_name='' OR major_name IS NULL)
                ORDER BY CASE WHEN major_name=? THEN 0 ELSE 1 END, source_year DESC LIMIT 1
                """,
                (school, major, major),
            ).fetchone()
            return dict(row) if row else {}
        except sqlite3.Error:
            return {}
        finally:
            if conn is not None:
                conn.close()

    @staticmethod
    def _rate_score(value: Any) -> float:
        try:
            rate = float(value)
        except (TypeError, ValueError):
            return 50.0
        if 0 <= rate <= 1:
            rate *= 100
        return max(0.0, min(100.0, rate * 3.2))

    def score(self, candidate: dict[str, Any]) -> dict[str, Any]:
        school = str(candidate.get("school") or candidate.get("school_name") or "")
        major = str(candidate.get("major") or candidate.get("major_name") or "")
        stored = self._stored(school, major)
        level_text = f"{candidate.get('school_level') or ''} {candidate.get('school_tags') or ''}"
        school_level_score = 92 if "985" in level_text else 82 if "211" in level_text or "双一流" in level_text else 60
        rate_value = next((stored.get(key) for key in (
            "major_recommendation_rate", "college_recommendation_rate", "school_recommendation_rate", "recommendation_rate",
        ) if stored.get(key) not in (None, "")), None)
        rate_score = self._rate_score(rate_value)
        strength_text = str(stored.get("discipline_strength") or candidate.get("discipline_strength") or "")
        discipline_score = 90 if any(word in strength_text for word in ("A+", "A类", "国家重点", "一流学科")) else 75 if strength_text else 50
        match_score = {"core_match": 95, "adjacent_match": 75, "weak_match": 50, "special_program": 20, "off_target": 10}.get(
            str(candidate.get("major_match_type") or ""), 50
        )
        city_score = float(candidate.get("city_score") or 50)
        diversion_score = {"low": 90, "medium": 65, "high": 25, "unknown": 45}.get(
            str(candidate.get("diversion_risk_level") or "low"), 45
        )
        total = round(
            school_level_score * 0.25 + rate_score * 0.25 + discipline_score * 0.20
            + match_score * 0.15 + city_score * 0.10 + diversion_score * 0.05,
            1,
        )
        has_rate_data = rate_value not in (None, "")
        qualification = stored.get("has_postgrad_recommendation_qualification")
        return {
            "postgrad_priority_score": total,
            "postgrad_data_status": "已取得保研/推免字段" if has_rate_data or qualification is not None else "保研数据待核验",
            "has_postgrad_recommendation_qualification": (
                bool(qualification) if qualification is not None else "保研数据待核验"
            ),
            "school_recommendation_rate": stored.get("school_recommendation_rate") if stored.get("school_recommendation_rate") is not None else "保研数据待核验",
            "college_recommendation_rate": stored.get("college_recommendation_rate") if stored.get("college_recommendation_rate") is not None else "保研数据待核验",
            "major_recommendation_rate": stored.get("major_recommendation_rate") if stored.get("major_recommendation_rate") is not None else "保研数据待核验",
            "recommendation_destination": stored.get("recommendation_destination") or "保研数据待核验",
            "discipline_strength": strength_text or "保研数据待核验",
            "category_diversion_affects_postgrad": stored.get("category_diversion_affects_postgrad") or (
                "待核验大类分流是否影响保研竞争" if candidate.get("is_major_category") else "非大类候选"
            ),
            "postgrad_score_components": {
                "school_level": school_level_score, "recommendation_rate": round(rate_score, 1),
                "discipline_strength": discipline_score, "major_match": match_score,
                "city_cost": round(city_score, 1), "diversion_risk": diversion_score,
            },
        }


def select_focus_candidates(filtered: dict[str, Any], limit: int = 15) -> list[dict[str, Any]]:
    """Pick B, C, A, then pending candidates for evidence collection."""
    candidates: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for bucket in ("wen", "chong", "bao", "pending_verification"):
        for raw in filtered.get(bucket) or []:
            item = dict(raw)
            identity = (
                str(item.get("school") or item.get("school_name") or ""),
                str(item.get("major") or item.get("major_name") or ""),
            )
            if identity in seen:
                continue
            seen.add(identity)
            bucket_name = item.get("original_bucket") or bucket
            priority = {"wen": 30, "chong": 25, "bao": 20}.get(str(bucket_name), 10)
            priority += {"core_match": 20, "adjacent_match": 14, "weak_match": 2}.get(str(item.get("major_match_type")), 0)
            priority += float(item.get("evidence_completeness") or 0) * 25
            priority += min(int(item.get("trusted_evidence_count") or 0), 2) * 30
            priority += {"stable": 12, "borderline": 10, "safe": 8, "reach": 5}.get(str(item.get("rank_band")), 0)
            priority += float(item.get("city_score") or 0) / 10
            priority += float(item.get("postgrad_priority_score") or 0) * 0.45
            item["focus_priority_score"] = round(priority, 2)
            item["candidate_id"] = item.get("candidate_id") or candidate_identifier(item)
            candidates.append(item)
    candidates.sort(key=lambda item: item.get("focus_priority_score", 0), reverse=True)
    return candidates[: max(0, min(int(limit), 15))]


SOURCE_GRADES = {
    "S": {"score": 1.0, "label": "省考试院/教育主管部门/阳光高考/高校官网"},
    "A": {"score": 0.85, "label": "学院官网/就业质量报告"},
    "B": {"score": 0.65, "label": "官方媒体/权威教育平台"},
    "C": {"score": 0.35, "label": "贴吧/小红书/抖音/知乎等民间信号"},
    "D": {"score": 0.15, "label": "商业志愿平台/自媒体，仅作线索"},
}


def classify_source(item: dict[str, Any]) -> tuple[str, str, float]:
    url = str(item.get("url") or "").lower()
    title = str(item.get("title") or "").lower()
    host = urlparse(url).netloc.lower()
    text = f"{host} {title}"
    if _contains(text, ("gov.cn", "chsi.com.cn", "阳光高考", "教育考试院", "教育委员会", "教育厅")):
        return "government_official", "S", 1.0
    if host.endswith(".edu.cn") or _contains(text, ("招生网", "本科招生")):
        if _contains(text, ("学院", "就业质量", "就业报告")):
            return "school_department", "A", 0.85
        return "school_official", "S", 0.95
    if _contains(text, ("人民网", "新华网", "中国教育报", "央视", "教育在线")):
        return "authoritative_media", "B", 0.65
    if _contains(text, ("zhihu", "tieba", "xiaohongshu", "douyin", "bilibili", "知乎", "贴吧", "小红书", "抖音")):
        return "folk", "C", 0.35
    if _contains(text, ("志愿", "高考网", "自媒体", "百家号", "搜狐号")):
        return "commercial", "D", 0.15
    return "unknown", "D", 0.1


class WebEvidenceCollector:
    """Collect candidate-bound evidence and persist a de-duplicated audit trail."""

    QUERY_SPECS = (
        ("official_plan", "{school} {major} {province} {year} 招生计划", ("plan_count", "subject_requirement", "language_requirement", "physical_exam_requirement", "single_subject_requirement")),
        ("historical_admission", "{school} {major} {province} {history_year} 录取分数 位次", ("historical_rank", "historical_score")),
        ("admission_charter", "{school} {year} 本科招生章程", ("charter", "tuition", "campus", "admission_rules")),
        ("curriculum", "{school} {major} 培养方案", ("major_profile", "courses")),
        ("tuition_campus", "{school} {major} 学费 校区", ("tuition", "campus")),
        ("transfer_policy", "{school} 转专业 办法 {year}", ("transfer_policy",)),
        ("employment_report", "{school} 就业质量报告 {history_year}", ("employment", "postgrad")),
    )
    QUERY_TEMPLATES = tuple(spec[1] for spec in QUERY_SPECS)

    def __init__(self, db_path: str, search: Callable[[str], list[dict[str, Any]]]):
        self.db_path = db_path
        self.search = search

    def queries_for(self, candidate: dict[str, Any], profile: dict[str, Any]) -> list[str]:
        return [item["query"] for item in self.query_specs_for(candidate, profile)]

    def query_specs_for(self, candidate: dict[str, Any], profile: dict[str, Any]) -> list[dict[str, Any]]:
        values = {
            "school": candidate.get("school") or candidate.get("school_name") or "",
            "major": candidate.get("major") or candidate.get("major_name") or "",
            "province": profile.get("province") or candidate.get("province") or "",
            "year": int(profile.get("year") or 2026),
            "history_year": int(profile.get("history_year") or 2025),
        }
        return [
            {
                "evidence_type": evidence_type,
                "query": template.format(**values).strip(),
                "supported_fields": list(supported_fields),
            }
            for evidence_type, template, supported_fields in self.QUERY_SPECS
        ]

    def _persist(
        self, candidate: dict[str, Any], profile: dict[str, Any], item: dict[str, Any],
        *, evidence_type: str, supported_fields: list[str],
    ) -> dict[str, Any] | None:
        url = str(item.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            return None
        supported_fields, invalid_fields = normalize_supported_fields(evidence_type, supported_fields)
        source_type, grade, score = classify_source(item)
        title = str(item.get("title") or "公开来源").strip()
        excerpt = str(item.get("content") or item.get("excerpt") or "").strip()[:1200]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        platform = urlparse(url).netloc
        candidate_id = candidate.get("candidate_id") or candidate_identifier(candidate, profile)
        content_hash = hashlib.sha256(
            f"{candidate_id}|{url.lower().rstrip('/')}|{evidence_type}|{json.dumps(sorted(supported_fields), ensure_ascii=False)}".encode("utf-8")
        ).hexdigest()
        row = {
            "entity_type": "candidate", "school_name": candidate.get("school") or candidate.get("school_name") or "",
            "major_name": candidate.get("major") or candidate.get("major_name") or "",
            "source_type": source_type, "source_grade": grade, "platform": platform,
            "title": title, "url": url, "publish_date": item.get("publish_date") or "",
            "crawl_time": now, "excerpt": excerpt, "content_hash": content_hash,
            "reliability_score": score, "used_in_report": 0,
            "review_status": "verified" if grade in ("S", "A") else "pending",
            "candidate_id": candidate_id, "evidence_type": evidence_type,
            "supported_fields": supported_fields, "source_level": grade,
            "invalid_supported_fields": invalid_fields,
        }
        conn = sqlite3.connect(self.db_path)
        try:
            cursor = conn.execute(
                """
                INSERT OR IGNORE INTO evidence_sources (
                    entity_type, school_name, major_name, source_type, source_grade, platform,
                    title, url, publish_date, crawl_time, excerpt, content_hash,
                    reliability_score, used_in_report, review_status
                ) VALUES (:entity_type, :school_name, :major_name, :source_type, :source_grade, :platform,
                          :title, :url, :publish_date, :crawl_time, :excerpt, :content_hash,
                          :reliability_score, :used_in_report, :review_status)
                """,
                row,
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO candidate_evidence (
                    candidate_id, school_name, major_name, evidence_type, source_level,
                    source_url, source_title, source_excerpt, supported_fields,
                    publish_date, crawled_at, review_status, content_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    candidate_id, row["school_name"], row["major_name"], evidence_type, grade,
                    url, title, excerpt, json.dumps(supported_fields, ensure_ascii=False),
                    row["publish_date"], now, row["review_status"], content_hash,
                ),
            )
            if grade == "C" and cursor.rowcount:
                year_match = re.search(r"20\d{2}", str(item.get("publish_date") or title))
                conn.execute(
                    """
                    INSERT INTO folk_archive (
                        school_name, major_name, platform, content_excerpt, publish_year,
                        author_identity, risk_tags, sentiment, confidence_level,
                        source_link, collected_at, review_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row["school_name"], row["major_name"], platform, excerpt,
                        int(year_match.group(0)) if year_match else None,
                        "身份未核验", "民间风险信号", "未判定", "低",
                        url, now, "pending",
                    ),
                )
            conn.commit()
        finally:
            conn.close()
        return row

    @staticmethod
    def _extract_structured_fields(sources: list[dict[str, Any]]) -> dict[str, Any]:
        """Extract only explicit values from S/A snippets; leave everything else unknown."""
        official = [source for source in sources if source.get("source_grade") in ("S", "A")]
        result: dict[str, Any] = {}
        for source in official:
            supported = set(source.get("supported_fields") or [])
            text = f"{source.get('title') or ''} {source.get('excerpt') or ''}"
            parsed = AdmissionTextParser.parse(text)
            if "plan_count" in supported and "plan_count" not in result:
                plan_match = re.search(r"(?:招生计划|计划数|计划招收|招收)[^0-9]{0,16}(\d{1,4})\s*(?:人|名)?", text)
                if plan_match and 0 < int(plan_match.group(1)) <= 5000:
                    result["plan_count"] = int(plan_match.group(1))
            if "tuition" in supported and parsed.get("tuition") and "tuition" not in result:
                result["tuition"] = parsed["tuition"]
                result["tuition_notes"] = parsed.get("tuition_notes") or ""
            if "campus" in supported and parsed.get("campus") and "campus" not in result:
                result["campus"] = parsed["campus"]
            if "subject_requirement" in supported and parsed.get("subject_requirement") and "subject_requirement" not in result:
                result["subject_requirement"] = parsed["subject_requirement"]
            for field in ("language_requirement", "physical_exam_requirement", "single_subject_requirement"):
                if field in supported and parsed.get(field) and field not in result:
                    result[field] = parsed[field]
        all_text = " ".join(f"{source.get('title') or ''} {source.get('excerpt') or ''}" for source in official)
        result["is_sino_foreign"] = 1 if _contains(all_text, ("中外合作", "合作办学", "国际班", "中美合作", "中英合作", "中澳合作", "中加合作", "中德合作", "中法合作", "中俄合作", "中日合作")) else 0
        result["is_private"] = 1 if "民办" in all_text else 0
        if official:
            result["source_url"] = official[0].get("url") or ""
            result["source_level"] = official[0].get("source_grade") or "A"
            result["source_year"] = datetime.now().year
        return result

    def _upsert_current_plan(
        self, candidate: dict[str, Any], profile: dict[str, Any], sources: list[dict[str, Any]],
    ) -> dict[str, Any]:
        fields = self._extract_structured_fields(sources)
        meaningful = any(fields.get(key) not in (None, "") for key in (
            "plan_count", "tuition", "campus", "subject_requirement",
            "single_subject_requirement", "physical_exam_requirement", "language_requirement",
        ))
        if not meaningful:
            return fields
        values = {
            "year": int(profile.get("year") or 2026),
            "province": profile.get("province") or candidate.get("province") or "",
            "batch": profile.get("batch") or candidate.get("batch") or "本科批",
            "school_name": candidate.get("school") or candidate.get("school_name") or "",
            "major_name": candidate.get("major") or candidate.get("major_name") or "",
            "plan_count": fields.get("plan_count"),
            "tuition": fields.get("tuition"),
            "campus": fields.get("campus"),
            "subject_requirement": fields.get("subject_requirement"),
            "single_subject_requirement": fields.get("single_subject_requirement"),
            "physical_exam_requirement": fields.get("physical_exam_requirement"),
            "foreign_language_requirement": fields.get("language_requirement"),
            "major_remark": candidate.get("major_remark") or "",
            "is_sino_foreign": fields.get("is_sino_foreign", 0),
            "is_private": fields.get("is_private", 0),
            "source_url": fields.get("source_url") or "",
            "source_level": fields.get("source_level") or "A",
            "source_year": fields.get("source_year") or int(profile.get("year") or 2026),
        }
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO current_plan (
                    year, province, batch, school_name, major_name, plan_count, tuition,
                    campus, subject_requirement, single_subject_requirement,
                    physical_exam_requirement, foreign_language_requirement, major_remark,
                    is_sino_foreign, is_private,
                    source_url, source_year
                ) VALUES (
                    :year, :province, :batch, :school_name, :major_name, :plan_count, :tuition,
                    :campus, :subject_requirement, :single_subject_requirement,
                    :physical_exam_requirement, :foreign_language_requirement, :major_remark,
                    :is_sino_foreign, :is_private,
                    :source_url, :source_year
                )
                ON CONFLICT(year, province, batch, school_name, major_name) DO UPDATE SET
                    plan_count=COALESCE(excluded.plan_count, current_plan.plan_count),
                    tuition=COALESCE(excluded.tuition, current_plan.tuition),
                    campus=COALESCE(excluded.campus, current_plan.campus),
                    subject_requirement=COALESCE(excluded.subject_requirement, current_plan.subject_requirement),
                    single_subject_requirement=COALESCE(excluded.single_subject_requirement, current_plan.single_subject_requirement),
                    physical_exam_requirement=COALESCE(excluded.physical_exam_requirement, current_plan.physical_exam_requirement),
                    foreign_language_requirement=COALESCE(excluded.foreign_language_requirement, current_plan.foreign_language_requirement),
                    major_remark=CASE WHEN excluded.major_remark<>'' THEN excluded.major_remark ELSE current_plan.major_remark END,
                    is_sino_foreign=MAX(current_plan.is_sino_foreign, excluded.is_sino_foreign),
                    is_private=MAX(current_plan.is_private, excluded.is_private),
                    source_url=CASE WHEN excluded.source_url<>'' THEN excluded.source_url ELSE current_plan.source_url END,
                    source_year=MAX(current_plan.source_year, excluded.source_year)
                """,
                values,
            )
            if values["year"] == 2026:
                conn.execute(
                    """
                    INSERT INTO current_plan_2026 (
                        year, province, batch, school_name, major_name, plan_count, tuition,
                        campus, subject_requirement, single_subject_requirement,
                        physical_exam_requirement, foreign_language_requirement, major_remark,
                        is_sino_foreign, is_private,
                        source_url, source_level, source_year, updated_at
                    ) VALUES (
                        :year, :province, :batch, :school_name, :major_name, :plan_count, :tuition,
                        :campus, :subject_requirement, :single_subject_requirement,
                        :physical_exam_requirement, :foreign_language_requirement, :major_remark,
                        :is_sino_foreign, :is_private,
                        :source_url, :source_level, :source_year, :updated_at
                    )
                    ON CONFLICT(year, province, batch, school_name, major_name) DO UPDATE SET
                        plan_count=COALESCE(excluded.plan_count, current_plan_2026.plan_count),
                        tuition=COALESCE(excluded.tuition, current_plan_2026.tuition),
                        campus=COALESCE(excluded.campus, current_plan_2026.campus),
                        subject_requirement=COALESCE(excluded.subject_requirement, current_plan_2026.subject_requirement),
                        single_subject_requirement=COALESCE(excluded.single_subject_requirement, current_plan_2026.single_subject_requirement),
                        physical_exam_requirement=COALESCE(excluded.physical_exam_requirement, current_plan_2026.physical_exam_requirement),
                        foreign_language_requirement=COALESCE(excluded.foreign_language_requirement, current_plan_2026.foreign_language_requirement),
                        major_remark=CASE WHEN excluded.major_remark<>'' THEN excluded.major_remark ELSE current_plan_2026.major_remark END,
                        source_url=CASE WHEN excluded.source_url<>'' THEN excluded.source_url ELSE current_plan_2026.source_url END,
                        source_level=CASE WHEN excluded.source_url<>'' THEN excluded.source_level ELSE current_plan_2026.source_level END,
                        source_year=MAX(current_plan_2026.source_year, excluded.source_year),
                        updated_at=excluded.updated_at
                    """,
                    {**values, "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
                )
            conn.commit()
        finally:
            conn.close()
        return fields

    def collect(self, candidate: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
        stored: list[dict[str, Any]] = []
        specs = self.query_specs_for(candidate, profile)
        queries = [spec["query"] for spec in specs]
        for spec in specs:
            for item in self.search(spec["query"]) or []:
                row = self._persist(
                    candidate, profile, item,
                    evidence_type=spec["evidence_type"], supported_fields=spec["supported_fields"],
                )
                if row:
                    stored.append(row)
        stored, invalid_reasons = deduplicate_evidence(stored)
        official = [row for row in stored if row["source_grade"] == "S"]
        school_sources = [row for row in stored if row["source_grade"] == "A"]
        folk_sources = [row for row in stored if row["source_grade"] == "C"]
        extracted = self._upsert_current_plan(candidate, profile, stored)
        school = candidate.get("school") or candidate.get("school_name") or ""
        local_living = local_school_living_profile(
            self.db_path,
            school,
            batch_level=profile.get("batch") or candidate.get("batch") or None,
        )
        return {
            "school": school,
            "major": candidate.get("major") or candidate.get("major_name"),
            "candidate_id": candidate.get("candidate_id") or candidate_identifier(candidate, profile),
            "queries": queries, "query_specs": specs, "evidence": stored,
            "official_count": len(official), "school_evidence_count": len(school_sources),
            "folk_evidence_count": len(folk_sources),
            "unique_source_count": len(stored),
            "invalid_evidence_reason": "；".join(invalid_reasons),
            "status": "verified" if len(official) + len(school_sources) >= 2 else "pending",
            "structured_fields": extracted,
            "local_living_profile": local_living,
        }


class CandidateEvidenceCollector(WebEvidenceCollector):
    """V0.3 name for candidate-bound, typed evidence collection."""

    @staticmethod
    def select_focus(filtered: dict[str, Any], limit: int = 15) -> list[dict[str, Any]]:
        return select_focus_candidates(filtered, limit)


def candidate_evidence(db_path: str, school: str, major: str) -> list[dict[str, Any]]:
    if not db_path:
        return []
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        typed_rows = conn.execute(
            """
            SELECT * FROM candidate_evidence
            WHERE school_name=? AND (major_name=? OR major_name='' OR major_name IS NULL)
            ORDER BY CASE source_level WHEN 'S' THEN 1 WHEN 'A' THEN 2 WHEN 'B' THEN 3 WHEN 'C' THEN 4 ELSE 5 END,
                     crawled_at DESC
            """,
            (school, major),
        ).fetchall()
        typed = []
        typed_urls = set()
        for row in typed_rows:
            data = dict(row)
            try:
                supported_fields = json.loads(data.get("supported_fields") or "[]")
            except json.JSONDecodeError:
                supported_fields = []
            typed_urls.add(data.get("source_url"))
            typed.append({
                **data,
                "source_grade": data.get("source_level"),
                "source_type": data.get("evidence_type"),
                "title": data.get("source_title"),
                "url": data.get("source_url"),
                "excerpt": data.get("source_excerpt"),
                "crawl_time": data.get("crawled_at"),
                "supported_fields": supported_fields,
            })
        legacy_rows = conn.execute(
            """
            SELECT * FROM evidence_sources
            WHERE school_name=? AND (major_name=? OR major_name='' OR major_name IS NULL)
            ORDER BY reliability_score DESC, crawl_time DESC
            """,
            (school, major),
        ).fetchall()
        legacy = [dict(row) for row in legacy_rows if row["url"] not in typed_urls]
        unique, _invalid = deduplicate_evidence(typed + legacy)
        return unique
    except sqlite3.Error:
        return []
    finally:
        if conn is not None:
            conn.close()


def mark_evidence_used(db_path: str, evidence_ids: Iterable[int]) -> None:
    ids = sorted({int(value) for value in evidence_ids if value})
    if not db_path or not ids:
        return
    conn = sqlite3.connect(db_path)
    try:
        placeholders = ",".join("?" for _ in ids)
        conn.execute(
            f"UPDATE evidence_sources SET used_in_report=1 WHERE id IN ({placeholders})",
            ids,
        )
        conn.commit()
    finally:
        conn.close()


ABSOLUTE_CLAIMS = ("稳录", "保录", "一定", "保证", "精准预测")
CHAT_MARKERS = ("系统助手：", "好的，我先帮你", "模型思考", "assistant:", "<think>")


class ReportReviewChecklist:
    """Blocking delivery review with persistent, human-auditable issues."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path

    def review(
        self, report: str, profile: dict[str, Any], candidates: list[dict[str, Any]],
        *, tier: str, evidence_count: int, deep_verified_count: int,
        total_candidate_count: int | None = None, average_completeness: float = 0.0,
    ) -> dict[str, Any]:
        issues: list[dict[str, str]] = []

        def add(issue_type: str, description: str, suggestion: str, severity: str = "block") -> None:
            issues.append({
                "section": "report", "issue_type": issue_type, "severity": severity,
                "description": description, "auto_fix_suggestion": suggestion,
            })

        is_cq_bachelor = profile.get("province") == "重庆" and profile.get("batch") == "本科批"
        if is_cq_bachelor and "院校专业组" in report:
            add("policy_mismatch", "重庆本科批报告出现院校专业组表述", "改为96个专业平行志愿")
        if is_cq_bachelor and _contains(report, ("服从调剂", "调剂边界")):
            add("policy_mismatch", "重庆本科批把专业调剂作为核心逻辑", "改为专业可接受性边界")
        if _contains(report, ABSOLUTE_CLAIMS):
            add("absolute_claim", "报告出现绝对化承诺词", "删除稳录、保录、一定、保证、精准预测")
        if _contains(report, CHAT_MARKERS):
            add("chat_leak", "报告含聊天记录或模型过程文本", "删除全部对话与中间过程")
        if tier == "deep" and deep_verified_count < 10:
            add("missing_source", f"深度版仅有 {deep_verified_count} 个满足完整深度证据链的重点候选", "降级或标记深度核验未完成")
        count = int(total_candidate_count if total_candidate_count is not None else len(candidates))
        if tier == "basic" and not 15 <= count <= 25:
            add("candidate_count", f"基础版候选数量 {count} 未达到 15–25 个", "补充满足硬约束的候选后重新生成")
        if tier == "deep" and not 30 <= count <= 60:
            add("candidate_count", f"深度版候选数量 {count} 未达到 30–60 个", "补充满足硬约束的候选后重新生成")
        if evidence_count == 0 and "正式结论" in report:
            add("missing_source", "来源数量为0仍输出正式结论", "改为待核验，不形成正式结论")
        if "安全边际率" not in report:
            add("missing_rank_margin", "报告没有显示位次安全边际率", "为每个候选补充位次差和安全边际率")
        if "候选字段完整度统计" not in report:
            add("missing_completeness_stats", "报告缺少候选字段完整度统计", "补充计划数、校区、学费、选科和官方来源覆盖率", "warning")
        if "提交前核验清单" not in report:
            add("missing_submission_checklist", "报告缺少提交前核验清单", "补充提交前六项硬核验动作")
        if not all(label in report for label in ("路径适配分", "证据可信分", "交付就绪分")):
            add("score_not_separated", "路径适配分与证据可信分未拆分", "分别输出路径、证据和交付三个分数")
        if "保研" in str(profile.get("goal") or "") and "保研优先核验模块" not in report:
            add("missing_postgrad_module", "核心目标为保研，但报告缺少保研核验模块", "补充推免资格、推免率、去向和学科实力")
        if re.search(r"(?:^|[｜|\s])(wen|chong|bao)(?:$|[｜|\s])", report, re.IGNORECASE):
            add("debug_candidate_id", "报告出现 wen/chong/bao 调试字段", "候选 ID 改为 CAND-年份-省份-序号")
        if "校本纸" in report:
            add("text_quality", "报告出现明显错别字“校本纸”", "修正为校本部并重新生成")

        target_aliases = _target_aliases(str(profile.get("major") or ""))
        prefers_east_south = _contains(str(profile.get("region") or ""), EAST_SOUTH_PREFERENCES)
        for candidate in candidates:
            major = str(candidate.get("major") or candidate.get("major_name") or "")
            candidate_id = str(candidate.get("candidate_id") or "")
            if candidate_id.lower() in ("wen", "chong", "bao"):
                add("debug_candidate_id", f"候选 ID 出现调试字段：{candidate_id}", "重新生成规范候选 ID")
            if major.count("（") != major.count("）") or major.count("(") != major.count(")"):
                add("text_quality", f"专业名称括号未闭合：{major}", "保留原文并阻止交付，人工核对完整专业名称")
            if "（（" in major or "((" in major:
                add("text_quality_warning", f"专业名称出现重复括号：{major}", "清洗重复括号", "warning")
            if len(major) > 80:
                add("major_name_too_long", f"专业名称超过80字：{major[:40]}…", "正文简化显示，原文移至附录", "warning")
            if major.endswith(("（", "(", "…", "...")):
                add("text_quality", f"专业名称疑似截断：{major}", "核对招生计划原文后重新生成")
            target_text = str(profile.get("major") or "")
            filter_reason = str(candidate.get("filter_reason") or "")
            if "专业与目标方向不匹配" in filter_reason and (
                ("材料" in target_text and "材料" in major) or ("能源" in target_text and "能源动力" in major)
            ):
                add("major_match_false_negative", f"目标方向中的核心专业被误排除：{major}", "修复主专业与包含专业解析后重新筛选")
            main_major = str(candidate.get("major_main") or AdmissionTextParser.parse(candidate).get("major_main") or "")
            if any(main_major.startswith(word) for word in MajorMatcher.OFF_TARGET_MAIN) and candidate.get("major_match_type") == "core_match":
                add("major_match_false_positive", f"非目标主专业被误标为核心：{major}", "按主专业优先，降为特殊项目或不匹配")
            evidence_raw = candidate.get("evidence") or []
            evidence_unique, evidence_invalid = deduplicate_evidence(evidence_raw)
            if len(evidence_unique) < len(evidence_raw):
                add("duplicate_evidence", f"同一候选存在重复 URL/证据类型计数：{candidate.get('school')} {major}", "按 URL + evidence_type + supported_fields 去重")
            if evidence_invalid or candidate.get("invalid_evidence_reason") and "不支持字段" in str(candidate.get("invalid_evidence_reason")):
                add("unsupported_evidence_fields", f"证据类型支持字段错误：{candidate.get('school')} {major}", "按证据类型白名单重新计算字段覆盖")
            if candidate.get("bucket") == "B" and (
                candidate.get("major_match_type") == "off_target"
                or (not candidate.get("major_match_type") and target_aliases and not _contains(major, target_aliases))
            ):
                add("candidate_mismatch", f"主攻档混入非目标专业：{major}", "移入备选池")
            if candidate.get("major_match_type") == "off_target" and candidate.get("bucket") in ("A", "B", "C"):
                add("candidate_mismatch", f"主表混入不匹配专业：{major}", "直接排除")
            if prefers_east_south and candidate.get("region_conflict") and candidate.get("bucket") in ("A", "B"):
                add("region_mismatch", f"主推荐包含地域冲突院校：{candidate.get('school')}", "移入地域冲突备选池")
            if candidate.get("bucket") in ("A", "B") and float(candidate.get("evidence_completeness") or 0) < 0.75:
                add(
                    "evidence_completeness",
                    f"{candidate.get('bucket')}档候选证据完整度低于75%：{candidate.get('school')} {major}",
                    "移入待核验池",
                )
            if candidate.get("is_deep_focus") and candidate.get("missing_verification_fields"):
                add("missing_candidate_fields", f"重点候选缺字段：{candidate.get('school')} {candidate.get('major')}", "补齐计划数、校区、学费、选科要求")
            if candidate.get("is_deep_focus") and any(
                field in (candidate.get("missing_fields") or candidate.get("missing_verification_fields") or [])
                for field in ("plan_count", "subject_requirement")
            ):
                add("deep_missing_core_fields", f"深度重点候选缺计划数或选科：{candidate.get('school')} {major}", "降级为待核验")
            evidence = candidate.get("evidence") or []
            has_folk = any(source.get("source_grade") == "C" for source in evidence)
            has_official = any(source.get("source_grade") in ("S", "A") for source in evidence)
            if candidate.get("is_deep_focus") and has_folk and not has_official:
                add("folk_as_fact", f"重点候选仅由民间平台单条/同级线索支撑：{candidate.get('school')} {major}", "降级为民间风险信号并补充 S/A 级来源")

        case_id = hashlib.sha256(
            f"{datetime.now().isoformat()}|{profile.get('province')}|{profile.get('rank')}".encode("utf-8")
        ).hexdigest()[:16]
        if self.db_path and issues:
            conn = None
            try:
                conn = sqlite3.connect(self.db_path)
                for issue in issues:
                    conn.execute(
                        """
                        INSERT INTO review_issues (
                            case_id, section, issue_type, severity, description,
                            auto_fix_suggestion, human_resolution, resolved, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, '', 0, ?)
                        """,
                        (
                            case_id, issue["section"], issue["issue_type"], issue["severity"],
                            issue["description"], issue["auto_fix_suggestion"],
                            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        ),
                    )
                conn.commit()
            except sqlite3.Error:
                pass
            finally:
                if conn is not None:
                    conn.close()
        return {
            "case_id": case_id, "deliverable": not any(i["severity"] == "block" for i in issues),
            "issues": issues, "candidate_count": count,
            "average_completeness": round(float(average_completeness or 0), 2),
        }


def json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)
