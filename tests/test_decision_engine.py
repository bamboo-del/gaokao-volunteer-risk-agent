import os
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from advisor_modules import APP_NAME, build_report, local_admission_data_context
from pdf_export import generate_report_pdf
from score_segments import ensure_score_segment_table, lookup_score_segment
from decision_engine import (
    AdmissionTextParser,
    CandidateFilter,
    PostgradPriorityRanker,
    ReportReviewChecklist,
    WebEvidenceCollector,
    calculate_city_score,
    clean_admission_display_name,
    calculate_evidence_completeness,
    calculate_rank_margin,
    classify_source,
    ensure_decision_schema,
    get_policy_rule,
    high_rank_candidate_pool_status,
    local_school_living_profile,
    major_match_profile,
    normalize_supported_fields,
)


def candidate(school, major, rank=30000, **extra):
    return {
        "school": school,
        "major": major,
        "province": "重庆",
        "batch": "本科批",
        "year": 2025,
        "rank": rank,
        "score": 600,
        "quota": 20,
        **extra,
    }


COMPLETE_FIELDS = {
    "plan_count": 20,
    "campus": "主校区",
    "tuition": 5200,
    "subject_requirement": "物理+化学",
}


def enough_recommendations():
    return {
        "bao": [candidate(f"东部底线大学{i}", "计算机科学与技术", 36000 + i) for i in range(8)],
        "wen": [candidate(f"东部主攻大学{i}", "软件工程", 28000 + i) for i in range(12)],
        "chong": [candidate(f"东部冲刺大学{i}", "人工智能", 22000 + i) for i in range(6)],
    }


class DecisionEngineTests(unittest.TestCase):
    def setUp(self):
        fd, self.db_path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        ensure_decision_schema(self.db_path)
        self.profile = {
            "province": "重庆",
            "year": 2026,
            "category": "普通类",
            "batch": "本科批",
            "subjects": "物理、化学、生物",
            "rank": 30000,
            "major": "计算机、电气、自动化、机械、人工智能",
            "region": "江浙沪、东南沿海",
            "budget_level": "LOW",
            "accept_private": "不接受",
            "accept_cooperative": "不接受",
            "postgrad_intent": "可以考虑",
            "civil_service_intent": "保留体制内路径",
        }

    def tearDown(self):
        os.unlink(self.db_path)

    def test_chongqing_policy_rule(self):
        rule = get_policy_rule(self.db_path, "重庆", 2026, "普通类", "本科批")
        self.assertIsNotNone(rule)
        self.assertEqual(rule["volunteer_mode"], "专业平行志愿")
        self.assertEqual(rule["volunteer_unit"], "1个专业（类）+1个学校")
        self.assertEqual(rule["volunteer_count"], 96)
        self.assertFalse(rule["has_major_adjustment"])

    def test_remove_major_group_wording(self):
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "basic",
            "profile": self.profile,
            "recommendations": enough_recommendations(),
        })
        self.assertNotIn("院校专业组", data["report"])
        self.assertNotIn("服从调剂", data["report"])
        self.assertIn("96 个专业平行志愿", data["report"])
        self.assertIn("专业可接受性边界", data["report"])

    def test_candidate_filter_target_major(self):
        rows = [
            candidate("目标大学1", "计算机科学与技术", **COMPLETE_FIELDS),
            candidate("目标大学2", "电气工程及其自动化", **COMPLETE_FIELDS),
            candidate("错配大学1", "财务管理"),
            candidate("错配大学2", "材料类"),
            candidate("错配大学3", "法学"),
            candidate("错配大学4", "临床医学"),
            candidate("错配大学5", "小学教育"),
        ]
        result = CandidateFilter(self.profile).apply({"wen": rows}).as_dict()
        main_majors = {row["major"] for row in result["wen"]}
        self.assertEqual(main_majors, {"计算机科学与技术", "电气工程及其自动化"})
        excluded_majors = {row["major"] for row in result["excluded"]}
        self.assertTrue({"财务管理", "材料类", "法学", "临床医学", "小学教育"}.issubset(excluded_majors))

    def test_candidate_filter_iron_and_hard_filters(self):
        profile = {**self.profile, "physical_exam_status": "不满足"}
        rows = [
            candidate("错省大学", "计算机科学与技术", province="河南"),
            candidate("错批大学", "计算机科学与技术", batch="专科批"),
            candidate("错科大学", "计算机科学与技术", subject_requirement="历史+政治"),
            candidate("体检限制大学", "计算机科学与技术", physical_exam_requirement="色盲限报"),
            candidate("民办大学", "计算机科学与技术", is_private=1),
            candidate("合作大学", "计算机科学与技术（中外合作办学）", is_sino_foreign=1),
            candidate("高学费大学", "计算机科学与技术", tuition=35000),
            candidate("合格大学", "计算机科学与技术", **COMPLETE_FIELDS),
        ]
        result = CandidateFilter(profile).apply({"wen": rows}).as_dict()
        self.assertEqual([row["school"] for row in result["wen"]], ["合格大学"])
        reasons = "；".join(row["filter_reason"] for row in result["excluded"])
        for expected in ("生源省份不匹配", "批次不匹配", "选科要求不匹配", "体检硬要求不匹配", "用户不接受民办", "用户不接受中外合作", "谨慎型预算"):
            self.assertIn(expected, reasons)

    def test_region_conflict(self):
        rows = [
            candidate("东北石油大学", "自动化"),
            candidate("哈尔滨工业大学", "计算机科学与技术"),
            candidate("杭州电子科技大学", "计算机科学与技术", **COMPLETE_FIELDS),
        ]
        result = CandidateFilter(self.profile).apply({"wen": rows}).as_dict()
        main_schools = {row["school"] for row in result["wen"]}
        self.assertEqual(main_schools, {"杭州电子科技大学"})
        backup_schools = {row["school"] for row in result["backup"]}
        self.assertIn("东北石油大学", backup_schools)
        self.assertIn("哈尔滨工业大学", backup_schools)
        self.assertTrue(all(row.get("region_conflict") for row in result["backup"]))

    def test_deep_report_requires_evidence(self):
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "deep",
            "profile": self.profile,
            "recommendations": {
                "bao": [candidate(f"底线大学{i}", "计算机科学与技术", 36000 + i) for i in range(15)],
                "wen": [candidate(f"主攻大学{i}", "软件工程", 28000 + i) for i in range(22)],
                "chong": [candidate(f"冲刺大学{i}", "人工智能", 22000 + i) for i in range(13)],
            },
        })
        self.assertEqual(data["delivery_status"], "blocked")
        self.assertFalse(data["deep_verification_complete"])
        self.assertIn("深度核验未完成", data["report"])
        self.assertNotIn("深度版六项增量核验", data["report"])
        self.assertEqual(data["deep_verified_count"], 0)

    def test_no_chat_log_in_report(self):
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "basic",
            "profile": self.profile,
            "recommendations": enough_recommendations(),
            "conversation": [
                {"role": "assistant", "content": "好的，我先帮你分析。"},
                {"role": "user", "content": "系统助手：不要出现在报告里"},
            ],
        })
        self.assertNotIn("系统助手：", data["report"])
        self.assertNotIn("好的，我先帮你", data["report"])
        self.assertNotIn("决策补充记录", data["report"])

    def test_required_tables_exist(self):
        expected = {
            "policy_rules", "admission_history", "current_plan", "school_profile",
            "school_living_profile", "major_profile", "evidence_sources", "folk_archive", "review_issues",
            "current_plan_2026", "candidate_evidence", "major_mapping", "city_profile",
            "plan_change_history", "school_campus_profile", "postgrad_profile", "report_audit_log",
        }
        conn = sqlite3.connect(self.db_path)
        try:
            names = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            conn.close()
        self.assertTrue(expected.issubset(names))

    def test_required_table_fields_exist(self):
        expected_fields = {
            "policy_rules": {"year", "province", "category", "batch", "volunteer_mode", "volunteer_unit", "volunteer_count", "has_major_adjustment", "source_url", "source_year", "updated_at"},
            "admission_history": {"school_code", "major_code", "avg_score", "avg_rank", "plan_count", "actual_admit_count", "campus", "tuition", "subject_requirement", "source_type", "source_url", "source_year", "confidence_level"},
            "current_plan": {"year", "province", "batch", "school_code", "school_name", "major_code", "major_name", "plan_count", "tuition", "campus", "school_location", "major_remark", "subject_requirement", "single_subject_requirement", "physical_exam_requirement", "foreign_language_requirement", "is_new_major", "is_sino_foreign", "is_private", "source_url", "source_year"},
            "school_living_profile": {"source_school_name", "canonical_school_name", "school_name_key", "province", "batch_level", "public_or_private", "gradient", "major_recommendation", "school_location", "dorm_condition", "campus_facilities", "source_file", "source_sheet", "source_row_start", "source_row_end", "source_hash", "imported_at"},
            "evidence_sources": {"entity_type", "school_name", "major_name", "source_type", "platform", "title", "url", "publish_date", "crawl_time", "excerpt", "content_hash", "reliability_score", "used_in_report", "review_status"},
            "folk_archive": {"school_name", "major_name", "platform", "content_excerpt", "publish_year", "author_identity", "risk_tags", "sentiment", "confidence_level", "source_link", "collected_at", "review_status"},
            "review_issues": {"case_id", "section", "issue_type", "severity", "description", "auto_fix_suggestion", "human_resolution", "resolved"},
            "current_plan_2026": {"year", "province", "batch", "school_code", "school_name", "major_code", "major_name", "plan_count", "tuition", "campus", "subject_requirement", "source_url", "source_year"},
            "candidate_evidence": {"candidate_id", "school_name", "major_name", "evidence_type", "source_level", "supported_fields", "source_title", "source_url", "source_excerpt", "review_status"},
            "major_mapping": {"target_direction", "major_name", "match_type", "explanation", "typical_path"},
            "city_profile": {"city", "province", "region_group", "industry_fit_tags", "living_cost_level", "internship_opportunity_level", "transport_cost_from_chongqing"},
            "plan_change_history": {"year", "province", "school_name", "major_name", "plan_count", "previous_plan_count", "plan_change_rate", "trend_label"},
            "report_audit_log": {"report_tier", "delivery_status", "candidate_count", "main_pool_count", "pending_count", "deep_verified_count", "average_completeness", "review_json"},
        }
        conn = sqlite3.connect(self.db_path)
        try:
            for table, expected in expected_fields.items():
                actual = {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
                self.assertTrue(expected.issubset(actual), f"{table} missing {expected - actual}")
        finally:
            conn.close()

    def test_candidate_evidence_queries_and_persistence(self):
        queries = []

        def fake_search(query):
            queries.append(query)
            return [{
                "title": f"重庆市教育委员会 招生计划 {len(queries)}",
                "url": f"https://jw.cq.gov.cn/evidence/{len(queries)}.html",
                "content": query,
            }]

        collector = WebEvidenceCollector(self.db_path, fake_search)
        result = collector.collect(candidate("测试大学", "计算机科学与技术"), self.profile)
        self.assertEqual(len(queries), 7)
        self.assertIn("测试大学 计算机科学与技术 重庆 2026 招生计划", queries)
        self.assertIn("测试大学 计算机科学与技术 重庆 2025 录取分数 位次", queries)
        self.assertTrue(all("宿舍" not in query for query in queries))
        self.assertEqual(result["status"], "verified")
        self.assertEqual(result["official_count"], 7)
        conn = sqlite3.connect(self.db_path)
        try:
            rows = conn.execute("SELECT source_grade, used_in_report, review_status FROM evidence_sources").fetchall()
            typed_count = conn.execute("SELECT COUNT(*) FROM candidate_evidence").fetchone()[0]
        finally:
            conn.close()
        self.assertEqual(len(rows), 7)
        self.assertEqual(typed_count, 7)
        self.assertTrue(all(row[0] == "S" for row in rows))
        self.assertTrue(all(row[2] == "verified" for row in rows))

    def test_local_dorm_lookup_does_not_need_web_evidence(self):
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO school_living_profile (
                    source_school_name, canonical_school_name, school_name_key,
                    province, batch_level, public_or_private, gradient,
                    major_recommendation, school_location, dorm_condition, campus_facilities,
                    source_file, source_sheet, source_row_start, source_row_end,
                    source_hash, imported_at
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    "测试大学（双一流）", "测试大学", "测试大学", "重庆", "本科批", "公办", "第一梯队",
                    "计算机", "重庆", "4人间，空调、独立卫浴", "图书馆、体育馆",
                    "source.xlsx", "Sheet1", 2, 2, "hash", "2026-06-22 09:00:00",
                ),
            )
            conn.commit()
        finally:
            conn.close()
        result = local_school_living_profile(self.db_path, "测试大学01专业组")
        self.assertTrue(result["found"])
        self.assertEqual(result["dorm_condition"], "4人间，空调、独立卫浴")
        self.assertEqual(result["campus_facilities"], "图书馆、体育馆")

    def test_source_grades(self):
        self.assertEqual(classify_source({"url": "https://www.cq.gov.cn/a", "title": "政策"})[1], "S")
        self.assertEqual(classify_source({"url": "https://cs.example.edu.cn/a", "title": "计算机学院培养方案"})[1], "A")
        self.assertEqual(classify_source({"url": "https://www.zhihu.com/question/1", "title": "学生反馈"})[1], "C")

    def test_project_name_and_basic_candidate_count(self):
        self.assertEqual(APP_NAME, "高考志愿风险决策智能体")
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "basic",
            "profile": self.profile,
            "recommendations": enough_recommendations(),
        })
        self.assertEqual(data["candidate_count"], 10)
        self.assertEqual({key: len(value) for key, value in data["selected_candidates"].items()}, {"A": 0, "B": 0, "C": 0})
        self.assertEqual(len(data["pending_candidates"]), 10)
        for phrase in ("位次差", "最大风险", "下一步", "冲突"):
            self.assertIn(phrase, data["report"])

    def test_deep_report_ready_with_ten_complete_evidence_chains(self):
        complete = {
            "plan_count": 20,
            "campus": "主校区",
            "tuition": 5200,
            "subject_requirement": "物理+化学",
        }
        recommendations = {
            "bao": [candidate(f"深度底线大学{i}", "计算机科学与技术", 36000 + i, **complete) for i in range(12)],
            "wen": [candidate(f"深度主攻大学{i}", "软件工程", 28000 + i, **complete) for i in range(18)],
            "chong": [candidate(f"深度冲刺大学{i}", "人工智能", 27000 + i, **complete) for i in range(10)],
        }
        conn = sqlite3.connect(self.db_path)
        try:
            for index in range(10):
                school = f"深度底线大学{index}"
                for source_index, (evidence_type, source_level, supported_fields) in enumerate((
                    ("official_plan", "S", ["plan_count", "subject_requirement"]),
                    ("admission_charter", "S", ["tuition", "campus", "charter"]),
                    ("employment_report", "A", ["postgrad", "employment"]),
                )):
                    conn.execute(
                        """
                        INSERT INTO candidate_evidence (
                            candidate_id, school_name, major_name, evidence_type, source_level,
                            source_url, source_title, source_excerpt, supported_fields,
                            publish_date, crawled_at, review_status, content_hash
                        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                        """,
                        (
                            f"CAND-2026-CQ-{index:04d}", school, "计算机科学与技术", evidence_type, source_level,
                            f"https://example.edu.cn/{index}/{source_index}",
                            f"证据来源{source_index + 1}", "计划、章程、专业与升学去向",
                            json.dumps(supported_fields, ensure_ascii=False),
                            "2026-06-01", "2026-06-21", "verified", f"hash-{index}-{source_index}",
                        ),
                    )
            conn.commit()
        finally:
            conn.close()
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "deep",
            "profile": self.profile,
            "recommendations": recommendations,
        })
        self.assertEqual(data["candidate_count"], 40)
        self.assertEqual(data["deep_verified_count"], 10)
        self.assertTrue(data["deep_verification_complete"])
        self.assertEqual(data["delivery_status"], "ready", data["review"]["issues"])
        self.assertIn("深度版增量核验", data["report"])
        self.assertNotIn("深度核验未完成", data["report"])

    def test_review_checklist_blocks_named_delivery_failures(self):
        report = "重庆本科批 院校专业组 服从调剂 稳录 系统助手： 正式结论"
        candidates = [{
            "school": "东北测试大学",
            "major": "财务管理",
            "bucket": "B",
            "region_conflict": True,
            "is_deep_focus": True,
            "missing_verification_fields": ["plan_count", "campus", "tuition", "subject_requirement"],
            "evidence": [{"source_grade": "C", "url": "https://www.zhihu.com/a"}],
        }]
        review = ReportReviewChecklist().review(
            report,
            self.profile,
            candidates,
            tier="deep",
            evidence_count=0,
            deep_verified_count=0,
        )
        issue_types = {issue["issue_type"] for issue in review["issues"]}
        self.assertFalse(review["deliverable"])
        self.assertTrue({
            "policy_mismatch", "absolute_claim", "chat_leak", "missing_source",
            "candidate_count", "candidate_mismatch", "region_mismatch",
            "missing_candidate_fields", "folk_as_fact",
        }.issubset(issue_types))

    def test_candidate_evidence_completeness(self):
        incomplete = calculate_evidence_completeness(candidate("测试大学", "机械工程"))
        complete = calculate_evidence_completeness(candidate("测试大学", "机械工程", **COMPLETE_FIELDS))
        self.assertEqual(set(incomplete["missing_fields"]), {"plan_count", "campus", "tuition", "subject_requirement"})
        self.assertLess(incomplete["evidence_completeness"], 0.75)
        self.assertGreaterEqual(complete["evidence_completeness"], 0.75)
        self.assertTrue(complete["can_enter_main_table"])

    def test_rank_gap_calculation(self):
        safe = calculate_rank_margin(36000, 30000)
        risky = calculate_rank_margin(23000, 30000)
        self.assertEqual(safe["rank_gap"], 6000)
        self.assertEqual(safe["rank_gap_ratio"], 0.2)
        self.assertEqual(safe["rank_band"], "safe")
        self.assertEqual(risky["rank_band"], "high_risk")

    def test_major_match_type_for_mechanical(self):
        core = major_match_profile("机械", "机械工程", self.db_path)
        adjacent = major_match_profile("机械", "机器人工程", self.db_path)
        off_target = major_match_profile("机械", "财务管理", self.db_path)
        self.assertEqual(core["major_match_type"], "core_match")
        self.assertEqual(adjacent["major_match_type"], "adjacent_match")
        self.assertEqual(off_target["major_match_type"], "off_target")

    def test_region_conflict_blocks_ab_main_table(self):
        result = CandidateFilter(self.profile).apply({
            "bao": [candidate("东北安全大学", "机械工程", 42000, **COMPLETE_FIELDS)],
            "wen": [candidate("哈尔滨匹配大学", "机械工程", 34000, **COMPLETE_FIELDS)],
        }).as_dict()
        self.assertFalse(result["bao"])
        self.assertFalse(result["wen"])
        self.assertEqual(len(result["backup"]), 2)
        self.assertTrue(all(not row["can_enter_main_table"] for row in result["backup"]))

    def test_deep_report_requires_10_verified_candidates(self):
        recommendations = {
            "bao": [candidate(f"深度大学{i}", "计算机科学与技术", 38000 + i, **COMPLETE_FIELDS) for i in range(9)]
        }
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "deep",
            "profile": self.profile,
            "recommendations": recommendations,
        })
        self.assertEqual(data["delivery_status"], "blocked")
        self.assertLess(data["deep_verified_count"], 10)

    def test_missing_plan_count_blocks_deep_candidate(self):
        fields = {**COMPLETE_FIELDS}
        fields.pop("plan_count")
        item = candidate("缺计划大学", "机械工程", 36000, **fields)
        evidence = [{"source_grade": "S"}, {"source_grade": "A"}]
        quality = calculate_evidence_completeness(item, evidence)
        self.assertIn("plan_count", quality["missing_fields"])
        self.assertFalse(quality["can_enter_deep_report"])

    def test_report_contains_candidate_quality_summary(self):
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "basic",
            "profile": self.profile,
            "recommendations": enough_recommendations(),
        })
        self.assertIn("候选池质量", data["report"])
        self.assertIn("证据完整度", data["report"])
        self.assertIn("待核验池", data["report"])

    def test_report_contains_submission_checklist(self):
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "basic",
            "profile": self.profile,
            "recommendations": enough_recommendations(),
        })
        self.assertIn("提交前核验清单", data["report"])
        self.assertIn("专业代码", data["report"])

    def test_frontend_chat_preserves_context_and_serializes_requests(self):
        app_js = (Path(__file__).parents[1] / "static" / "app.js").read_text(encoding="utf-8")
        self.assertIn("recentConversationForLLM(limit = 24, maxChars = 18000)", app_js)
        self.assertIn("这是连续追问，不是新咨询", app_js)
        self.assertIn("const canReuseCurrentAnalysis = contextualFollowUp", app_js)
        self.assertIn("if (state.chatBusy) return", app_js)
        self.assertIn("guardLocalAdmissionClaim", app_js)
        self.assertIn('bucketText("pending_verification"', app_js)
        self.assertIn("local_admission_context available=true", app_js)

    def test_local_2025_admission_context_is_explicit_and_region_aware(self):
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE admission (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                province TEXT, year INTEGER, category TEXT, batch TEXT,
                school_name TEXT, major_name TEXT, score INTEGER, rank INTEGER,
                quota INTEGER, source_file TEXT
            )
        """)
        conn.executemany("""
            INSERT INTO admission (
                province, year, category, batch, school_name, major_name,
                score, rank, source_file
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            ("重庆", 2025, "物理类", "本科批", "浙江工业大学", "机械工程", 550, 31800, "重庆2025专业录取.xlsx"),
            ("重庆", 2025, "物理类", "本科批", "西南示例大学", "材料科学与工程", 548, 33000, "重庆2025专业录取.xlsx"),
            ("重庆", 2024, "物理类", "本科批", "旧年示例大学", "机械工程", 545, 34000, "重庆2024专业录取.xlsx"),
        ])
        conn.execute(
            "UPDATE school_profile SET province='浙江' WHERE school_name='浙江工业大学'"
        )
        if not conn.execute("SELECT 1 FROM school_profile WHERE school_name='浙江工业大学'").fetchone():
            conn.execute(
                "INSERT INTO school_profile (school_name, province) VALUES ('浙江工业大学', '浙江')"
            )
        conn.commit()
        conn.close()

        context = local_admission_data_context(
            self.db_path,
            "重庆",
            category="物理类",
            batch="本科批",
            keywords=["机械"],
            rank=31799,
            region="长三角",
        )
        self.assertTrue(context["available"])
        self.assertEqual(context["latest_year"], 2025)
        self.assertEqual(context["major_rows"], 2)
        self.assertEqual(context["matching_major_rows"], 1)
        self.assertEqual(context["target_region_rows"], 1)
        self.assertEqual(context["matching_target_region_rows"], 1)
        self.assertEqual(context["samples"][0]["school_name"], "浙江工业大学")

    def test_long_delta_region_matches_school_province(self):
        scored = calculate_city_score(
            {"school": "浙江工业大学", "school_province": "浙江"},
            {"region": "长三角", "major": "机械"},
            self.db_path,
        )
        self.assertTrue(scored["is_preferred_region"])
        self.assertGreaterEqual(scored["city_score_components"]["region_preference"], 90)

    def test_material_major_not_excluded_when_target_material(self):
        profile = {**self.profile, "major": "能源、材料"}
        result = CandidateFilter(profile, self.db_path).apply({
            "wen": [candidate("华中科技大学", "材料类", 32000, **COMPLETE_FIELDS)]
        }).as_dict()
        self.assertFalse(any(item["major"] == "材料类" for item in result["excluded"]))
        item = (result["wen"] + result["pending_verification"])[0]
        self.assertEqual(item["major_match_type"], "core_match")

    def test_energy_major_not_excluded_when_target_energy(self):
        profile = {**self.profile, "major": "能源"}
        result = CandidateFilter(profile, self.db_path).apply({
            "wen": [candidate("天津大学", "能源动力类", 32000, **COMPLETE_FIELDS)]
        }).as_dict()
        self.assertFalse(result["excluded"])
        item = (result["wen"] + result["pending_verification"])[0]
        self.assertEqual(item["major_match_type"], "core_match")

    def test_cooperative_aliases_are_excluded_when_not_accepted(self):
        profile = {**self.profile, "major": "经济学", "accept_cooperative": "不接受"}
        result = CandidateFilter(profile, self.db_path).apply({
            "wen": [candidate("上海师范大学", "经济学（中美合作）", 8463, **COMPLETE_FIELDS)]
        }).as_dict()
        self.assertTrue(result["excluded"])
        self.assertIn("中外合作", result["excluded"][0]["filter_reason"])
        server_py = (Path(__file__).parents[1] / "server.py").read_text(encoding="utf-8")
        self.assertIn("中美合作", server_py)

    def test_english_energy_program_not_core_match(self):
        profile = major_match_profile("能源、材料", "英语（能源电力国际化人才创新班）", self.db_path)
        self.assertEqual(profile["major_main"], "英语")
        self.assertEqual(profile["major_match_type"], "special_program")
        self.assertNotEqual(profile["match_type"], "core")

    def test_major_category_included_majors_parser(self):
        parsed = AdmissionTextParser.parse({
            "major": "工科试验班（低碳与智慧能源卓越）",
            "raw_text": "包含专业：能源与动力工程、材料科学与工程；大类内专业任选",
        })
        self.assertEqual(parsed["major_main"], "工科试验班")
        self.assertIn("能源与动力工程", parsed["included_majors"])
        self.assertIn("材料科学与工程", parsed["included_majors"])
        self.assertTrue(parsed["is_major_category"])

    def test_evidence_deduplication_by_url_and_type(self):
        def fake_search(query):
            item = {"title": "测试大学官方页面", "url": "https://example.edu.cn/same", "content": query}
            return [item, dict(item)]
        result = WebEvidenceCollector(self.db_path, fake_search).collect(
            candidate("测试大学", "材料科学与工程"), self.profile,
        )
        self.assertEqual(result["unique_source_count"], 7)
        self.assertEqual(len(result["evidence"]), 7)

    def test_supported_fields_match_evidence_type(self):
        valid, invalid = normalize_supported_fields("transfer_policy", ["transfer_policy", "plan_count", "campus"])
        self.assertEqual(valid, ["transfer_policy"])
        self.assertEqual(set(invalid), {"plan_count", "campus"})

    def test_admission_text_parser_extracts_campus_tuition_requirements(self):
        parsed = AdmissionTextParser.parse({
            "major": "工科试验班（卓越人才班）",
            "raw_text": (
                "包含专业：能源与动力工程、材料科学与工程；办学地点：广州；"
                "第一、二学年6850元/年，第三、四学年16000元/年；"
                "只招英语语种考生；色弱、色盲考生限报；单色识别不全考生限报"
            ),
        })
        self.assertEqual(parsed["campus"], "广州")
        self.assertEqual(parsed["tuition"], 6850)
        self.assertIn("16000", parsed["tuition_notes"])
        self.assertIn("英语", parsed["language_requirement"])
        self.assertIn("色盲", parsed["physical_exam_requirement"])
        self.assertIn("单色识别不全", parsed["physical_exam_requirement"])

    def test_postgrad_priority_ranker_when_core_goal_is_postgrad_recommendation(self):
        conn = sqlite3.connect(self.db_path)
        try:
            conn.execute(
                """
                INSERT INTO postgrad_profile (
                    school_name, major_name, recommendation_rate, source_year,
                    has_postgrad_recommendation_qualification, school_recommendation_rate,
                    college_recommendation_rate, major_recommendation_rate,
                    recommendation_destination, discipline_strength, category_diversion_affects_postgrad
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?)
                """,
                ("材料强校", "材料科学与工程", 0.18, 2025, 1, 0.18, 0.22, 0.25, "双一流高校", "A类学科", "不影响"),
            )
            conn.commit()
        finally:
            conn.close()
        profile = {**self.profile, "goal": "保研", "core_goal": "保研"}
        ranker = PostgradPriorityRanker(profile, self.db_path)
        scored = ranker.score({
            "school": "材料强校", "major": "材料科学与工程", "school_level": "211 双一流",
            "major_match_type": "core_match", "city_score": 80, "diversion_risk_level": "low",
        })
        self.assertTrue(ranker.active)
        self.assertGreater(scored["postgrad_priority_score"], 70)
        self.assertEqual(scored["major_recommendation_rate"], 0.25)

    def test_path_score_separated_from_evidence_score(self):
        data = build_report({
            "_db_path": self.db_path,
            "report_tier": "basic",
            "profile": {**self.profile, "rank": 1803, "goal": "保研", "major": "能源、材料"},
            "recommendations": {"wen": [candidate("测试大学", "材料类", 2200)]},
        })
        self.assertIn("path_fit_score", data)
        self.assertIn("evidence_confidence_score", data)
        self.assertIn("delivery_readiness_score", data)
        self.assertGreater(data["path_fit_score"], data["evidence_confidence_score"])
        self.assertIn("方向可讨论，但证据不足，禁止交付", data["report"])

    def test_report_blocks_debug_candidate_id(self):
        review = ReportReviewChecklist().review(
            "路径适配分 70；证据可信分 30；交付就绪分 20；安全边际率；候选字段完整度统计；提交前核验清单",
            self.profile,
            [{"school": "测试大学", "major": "机械工程", "candidate_id": "wen"}],
            tier="basic", evidence_count=1, deep_verified_count=0, total_candidate_count=15,
        )
        self.assertIn("debug_candidate_id", {item["issue_type"] for item in review["issues"]})

    def test_report_blocks_unclosed_parentheses(self):
        review = ReportReviewChecklist().review(
            "路径适配分 70；证据可信分 30；交付就绪分 20；安全边际率；候选字段完整度统计；提交前核验清单",
            self.profile,
            [{"school": "测试大学", "major": "工科试验班（卓越人才班"}],
            tier="basic", evidence_count=1, deep_verified_count=0, total_candidate_count=15,
        )
        self.assertIn("text_quality", {item["issue_type"] for item in review["issues"]})

    def test_high_rank_candidate_pool_recall_at_least_30(self):
        profile = {"province": "重庆", "rank": 1803, "major": "能源、材料", "goal": "保研"}
        buckets = {"wen": [candidate(f"能源材料大学{i}", "材料科学与工程", 2000 + i) for i in range(30)]}
        status = high_rank_candidate_pool_status(profile, buckets)
        self.assertTrue(status["recall_required"])
        self.assertTrue(status["meets_minimum"])
        self.assertEqual(status["candidate_count"], 30)

    def test_frontend_show_all_candidates_opens_dialog(self):
        app_js = (Path(__file__).parents[1] / "static" / "app.js").read_text(encoding="utf-8")
        index_html = (Path(__file__).parents[1] / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn("function openAllCandidatesDialog()", app_js)
        self.assertIn('dialog.showModal()', app_js)
        self.assertIn('id="allCandidatesDialog"', index_html)

    def test_report_tiers_have_distinct_scope_and_candidate_depth(self):
        basic = build_report({
            "_db_path": self.db_path,
            "report_tier": "basic",
            "profile": self.profile,
            "recommendations": enough_recommendations(),
        })
        deep = build_report({
            "_db_path": self.db_path,
            "report_tier": "deep",
            "profile": self.profile,
            "recommendations": enough_recommendations(),
        })
        self.assertNotEqual(basic["report"], deep["report"])
        self.assertLess(basic["candidate_count"], deep["candidate_count"])
        self.assertNotIn("## 重点候选证据链", basic["report"])
        self.assertIn("## 重点候选证据链", deep["report"])
        self.assertNotIn("## 专业路径解释", basic["report"])
        self.assertIn("## 专业路径解释", deep["report"])

    def test_frontend_pdf_uses_preview_and_direct_download(self):
        app_js = (Path(__file__).parents[1] / "static" / "app.js").read_text(encoding="utf-8")
        index_html = (Path(__file__).parents[1] / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn("frame.srcdoc = printableReportHtml", app_js)
        self.assertIn("async function downloadReportPdf()", app_js)
        self.assertIn('fetch("/api/report-pdf"', app_js)
        self.assertIn("URL.createObjectURL(blob)", app_js)
        self.assertIn("核验草稿｜尚未通过交付审核", app_js)
        self.assertIn('id="reportPdfDialog"', index_html)
        preview_function = app_js.split("async function printReportPdf()", 1)[1].split("function safeReportFilename()", 1)[0]
        self.assertNotIn(".print()", preview_function)

    def test_pdf_generator_returns_real_pdf_bytes(self):
        pdf = generate_report_pdf(
            "# 测试报告\n\n## 核心结论\n- 重庆 96 个专业平行志愿。\n- 材料与能源方向继续核验。",
            profile={"province": "重庆", "score": 649, "rank": 1803, "major": "能源、材料"},
            tier="basic",
            draft=True,
        )
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertGreater(len(pdf), 1500)

    def test_score_segment_top_bucket_supports_higher_score(self):
        conn = sqlite3.connect(self.db_path)
        try:
            ensure_score_segment_table(conn)
            conn.execute(
                """
                INSERT INTO score_segments (
                    province, year, category, score, same_score_count, cumulative_rank,
                    source_file, source_url, source_type, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                ("重庆", 2026, "物理类", 684, 157, 157, "source.txt", "https://example.com", "公开来源", "2026-06-24"),
            )
            conn.commit()
        finally:
            conn.close()
        segment = lookup_score_segment(self.db_path, "重庆", 700, "物理类", 2026)
        self.assertIsNotNone(segment)
        self.assertEqual(segment["score"], 684)
        self.assertEqual(segment["cumulative_rank"], 157)

    def test_admission_display_name_cleans_import_artifacts(self):
        cleaned = clean_admission_display_name("智能制造工程（（办学地点：校本纸））")
        self.assertEqual(cleaned, "智能制造工程（办学地点：校本部）")

    def test_recommendation_backend_enforces_category_and_returns_query_context(self):
        server_py = (Path(__file__).parents[1] / "server.py").read_text(encoding="utf-8")
        self.assertIn('COALESCE(category,\'\') LIKE ?', server_py)
        self.assertIn("'category': r[8]", server_py)
        self.assertIn("'query_context': {", server_py)
        self.assertIn("'provisional_buckets': provisional_buckets", server_py)

    def test_consultation_and_recommendation_share_candidate_signature(self):
        app_js = (Path(__file__).parents[1] / "static" / "app.js").read_text(encoding="utf-8")
        index_html = (Path(__file__).parents[1] / "static" / "index.html").read_text(encoding="utf-8")
        self.assertIn("function recommendationSignature()", app_js)
        self.assertIn("function recommendationBridgeText", app_js)
        self.assertIn("function recommendationBucketRows", app_js)
        self.assertIn("function guardRecommendationNarrative", app_js)
        self.assertIn("function consultationCandidateFormatRule", app_js)
        self.assertIn("function repairNamelessCandidateBlocks", app_js)
        self.assertIn("候选输出硬格式", app_js)
        self.assertIn("系统已自动补齐", app_js)
        self.assertIn('fetch("/api/advisor-evidence"', app_js)
        self.assertIn("state.advisorAnalysisSignature = recommendationSignature()", app_js)
        self.assertIn('id="recommendSyncBar"', index_html)


if __name__ == "__main__":
    unittest.main()
