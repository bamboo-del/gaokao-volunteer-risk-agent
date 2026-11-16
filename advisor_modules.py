#!/usr/bin/env python3
"""Core modules for the gaokao advisor HTTP app.

The project intentionally keeps runtime dependencies to the Python standard
library so it can be distributed as a local/U-disk package.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any

from decision_engine import (
    CandidateFilter,
    ReportReviewChecklist,
    SOURCE_GRADES,
    calculate_city_score,
    calculate_evidence_completeness,
    calculate_rank_margin,
    candidate_identifier,
    candidate_evidence,
    get_policy_rule,
    local_school_living_profile,
    major_match_profile,
    mark_evidence_used,
    plan_change_profile,
    select_focus_candidates,
)


APP_NAME = "高考志愿风险决策智能体"
PACKY_BASE_URL = "https://www.packyapi.com/v1"
DISCLAIMER = (
    "本系统仅提供志愿填报辅助分析，不构成录取承诺或商业报考结论。"
    "最终填报应以各省教育考试院、招生院校官网和当年官方招生政策为准。"
)

DIMENSION_LABELS = {
    "paths": "路径宽度",
    "reach": "可达性",
    "correct": "纠偏能力",
    "recover": "损失可控",
}

PROVINCE_POLICIES: dict[str, dict[str, Any]] = {
    "浙江": {"mode": "专业+院校", "volunteer_count": 80, "batch_note": "普通类平行志愿通常按专业+院校填报。"},
    "山东": {"mode": "专业+院校", "volunteer_count": 96, "batch_note": "普通类常规批通常按专业+院校填报。"},
    "河北": {"mode": "专业+院校", "volunteer_count": 96, "batch_note": "本科批通常按专业+院校填报。"},
    "重庆": {
        "mode": "专业平行志愿",
        "volunteer_unit": "1个专业（类）+1个学校",
        "volunteer_count": 96,
        "has_major_adjustment": False,
        "batch_note": "2026年普通类本科批设置96个专业平行志愿，每个志愿为1个专业（类）+1个学校。",
        "source_url": "https://jw.cq.gov.cn/zwxx_209/gggs/202604/t20260430_15650391_wap.html",
    },
    "辽宁": {"mode": "专业+院校", "volunteer_count": 112, "batch_note": "本科批通常按专业+院校填报。"},
}

_GROUP_PROVINCES = {
    "江苏": 40,
    "广东": 45,
    "湖北": 45,
    "湖南": 45,
    "福建": 40,
    "北京": 30,
    "天津": 50,
    "上海": 24,
    "海南": 24,
    "河南": 48,
    "四川": 45,
    "陕西": 45,
    "山西": 45,
    "云南": 40,
    "贵州": 45,
    "内蒙古": 45,
    "安徽": 45,
    "江西": 45,
    "黑龙江": 40,
    "吉林": 40,
    "广西": 40,
    "甘肃": 45,
    "新疆": 45,
    "宁夏": 45,
    "青海": 45,
    "西藏": 45,
}
for _province, _count in _GROUP_PROVINCES.items():
    PROVINCE_POLICIES[_province] = {
        "mode": "院校专业组",
        "volunteer_count": _count,
        "batch_note": "通常按院校专业组填报，需同时关注专业组内专业、选科限制和调剂风险。",
    }

MAJOR_RULES: list[tuple[tuple[str, ...], dict[str, Any]]] = [
    (
        ("计算机", "软件", "人工智能", "大数据", "物联网"),
        {
            "name": "计算机与软件类",
            "dimensions": {"paths": 5, "reach": 4, "correct": 5, "recover": 5},
            "path": "本科阶段需要持续补强数学、编程和项目实践，适合能长期自学的学生。",
            "demand": "产业需求仍在，但岗位明显分层，普通院校学生要尽早做项目和实习。",
            "risk": "避免只看专业名称，需核查培养方案、转专业政策和学校所在城市实习机会。",
        },
    ),
    (
        ("电气", "电子", "通信", "自动化"),
        {
            "name": "电气电子与自动化类",
            "dimensions": {"paths": 4, "reach": 4, "correct": 3, "recover": 4},
            "path": "课程硬、就业面宽，适合物理基础较好且能接受工科训练的学生。",
            "demand": "电网、制造、新能源、通信设备和工业自动化都有需求。",
            "risk": "不同学校行业资源差异很大，需优先看学科底子和本地就业网络。",
        },
    ),
    (
        ("临床", "口腔", "医学"),
        {
            "name": "医学类",
            "dimensions": {"paths": 2, "reach": 3, "correct": 1, "recover": 2},
            "path": "培养周期长，通常需要读研或规培，适合能接受长期投入的学生。",
            "demand": "刚性需求存在，但地区、医院层级和学历门槛影响很大。",
            "risk": "不要只看稳定，需确认家庭承受周期、本人是否能接受高强度学习和临床压力。",
        },
    ),
    (
        ("师范", "汉语言", "数学", "英语", "思政"),
        {
            "name": "师范与基础学科类",
            "dimensions": {"paths": 3, "reach": 4, "correct": 3, "recover": 4},
            "path": "适合目标明确、接受考编或继续深造的学生。",
            "demand": "区域差异较大，需看本省教师招聘、学科缺口和学校师范背景。",
            "risk": "不要把师范等同于一定有编制，需提前核查当地招录条件。",
        },
    ),
    (
        ("法学",),
        {
            "name": "法学类",
            "dimensions": {"paths": 2, "reach": 2, "correct": 1, "recover": 2},
            "path": "适合表达、阅读、写作和抗压能力强的学生。",
            "demand": "考公、律所、企业合规均可走，但竞争强、学历和证书要求高。",
            "risk": "家庭资源弱且不愿深造时要谨慎，不能只凭热门印象选择。",
        },
    ),
    (
        ("土木", "材料", "化工", "生物", "环境", "护理"),
        {
            "name": "就业分化较明显专业",
            "dimensions": {"paths": 2, "reach": 2, "correct": 2, "recover": 2},
            "path": "不是不能学，但更依赖学校层次、行业周期、读研深造和个人承受力。",
            "demand": "部分细分方向仍有机会，但本科直接就业体验差异较大。",
            "risk": "普通家庭应重点核查就业地区、岗位环境、薪资区间和是否必须继续深造。",
        },
    ),
]


def load_dotenv(path: str) -> None:
    """Load KEY=VALUE pairs without requiring python-dotenv."""

    if not os.path.exists(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


def _chat_url(base_url: str) -> str:
    base = (base_url or PACKY_BASE_URL).rstrip("/")
    if re.search(r"/chat/completions$", base, flags=re.IGNORECASE):
        return base
    if re.search(r"api\.deepseek\.com$", base, flags=re.IGNORECASE):
        return base + "/chat/completions"
    if re.search(r"(?:/v\d+|/api/v\d+|/compatible-mode/v1)$", base, flags=re.IGNORECASE):
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


def _friendly_llm_http_error(code: int, detail: str, model: str) -> str:
    lower_detail = detail.lower()
    if (
        "model_not_found" in lower_detail
        or "no available channel" in lower_detail
        or "无可用渠道" in detail
        or "模型" in detail and "无可用" in detail
    ):
        return (
            f"模型名不可用或当前账号没有该模型渠道：{model}。"
            "请到当前模型服务商后台复制“模型名/Model ID”字段，"
            "不要手填猜测模型名；如果后台没有这个模型，请换成后台显示可用的模型后再保存测试。"
        )
    if code in (401, 403):
        return "API Key 无效或没有权限。请重新复制当前模型服务商后台的 Key，并确认账号余额和权限。"
    if code == 429:
        return "API 调用过于频繁或额度不足。请稍后重试，或检查当前模型服务商的额度。"
    return f"LLM API HTTP {code}: {detail[:500]}"


def public_config() -> dict[str, Any]:
    base_url = os.getenv("LLM_BASE_URL", PACKY_BASE_URL)
    model = os.getenv("LLM_MODEL", "")
    return {
        "app_name": APP_NAME,
        "llm_server_configured": bool(os.getenv("LLM_API_KEY")),
        "llm_base_url": base_url,
        "llm_model": model,
        "web_server_configured": bool(os.getenv("WEB_API_KEY")),
        "web_base_url": os.getenv("WEB_BASE_URL", ""),
        "web_model": os.getenv("WEB_MODEL", ""),
        "tavily_server_configured": bool(os.getenv("TAVILY_API_KEY")),
        "disclaimer": DISCLAIMER,
    }


def chat_completion(
    messages: list[dict[str, str]],
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    temperature: float = 0.45,
    max_tokens: int | None = None,
    extra_body: dict[str, Any] | None = None,
    timeout: int = 90,
) -> dict[str, Any]:
    resolved_key = api_key or os.getenv("LLM_API_KEY", "")
    if not resolved_key:
        raise ValueError("LLM_API_KEY is not configured")
    resolved_model = model or os.getenv("LLM_MODEL", "")
    if not resolved_model:
        raise ValueError("LLM_MODEL is not configured")

    payload: dict[str, Any] = {
        "model": resolved_model,
        "messages": messages,
        "temperature": temperature,
    }
    if max_tokens:
        payload["max_tokens"] = max_tokens
    if extra_body:
        payload.update(extra_body)

    req = urllib.request.Request(
        _chat_url(base_url or os.getenv("LLM_BASE_URL", PACKY_BASE_URL)),
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + resolved_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(_friendly_llm_http_error(exc.code, detail, resolved_model)) from exc


def tavily_search(query: str, *, api_key: str | None = None, max_results: int = 3) -> list[dict[str, str]]:
    resolved_key = api_key or os.getenv("TAVILY_API_KEY", "")
    if not resolved_key:
        return []

    payload = {
        "api_key": resolved_key,
        "query": query,
        "search_depth": "basic",
        "include_answer": True,
        "max_results": max(1, min(max_results, 8)),
    }
    req = urllib.request.Request(
        "https://api.tavily.com/search",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + resolved_key,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return []

    results: list[dict[str, str]] = []
    if data.get("answer"):
        results.append(
            {
                "title": "Tavily 汇总",
                "url": "",
                "content": str(data["answer"]),
                "source_type": "联网搜索",
                "confidence_level": "中",
            }
        )
    for item in data.get("results", []) or []:
        results.append(
            {
                "title": str(item.get("title") or "联网结果"),
                "url": str(item.get("url") or ""),
                "content": str(item.get("content") or "")[:800],
                "source_type": "联网搜索",
                "confidence_level": "中",
            }
        )
    return results


def _message_content(data: dict[str, Any]) -> str:
    try:
        choices = data.get("choices") or (data.get("output") or {}).get("choices") or []
        return str(choices[0].get("message", {}).get("content", "") or "")
    except (AttributeError, IndexError, TypeError):
        return ""


def _embedded_search_results(value: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "search_results" and isinstance(child, list):
                found.extend(item for item in child if isinstance(item, dict))
            elif key == "citations" and isinstance(child, list):
                for item in child:
                    if isinstance(item, str):
                        found.append({"url": item, "title": "联网引用来源"})
                    elif isinstance(item, dict):
                        found.append(item)
            else:
                found.extend(_embedded_search_results(child))
    elif isinstance(value, list):
        for item in value:
            found.extend(_embedded_search_results(item))
    return found


def model_web_search(
    query: str,
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    provider: str | None = None,
    max_results: int = 4,
) -> list[dict[str, str]]:
    """通过独立的联网模型获取可追溯来源。"""
    resolved_key = (api_key or os.getenv("WEB_API_KEY", "")).strip()
    resolved_base = (base_url or os.getenv("WEB_BASE_URL", "")).strip()
    resolved_model = (model or os.getenv("WEB_MODEL", "")).strip()
    if not query or not resolved_key or not resolved_base or not resolved_model:
        return []

    provider_id = (provider or os.getenv("WEB_PROVIDER", "custom")).strip().lower()
    if provider_id == "qwen":
        native_base = resolved_base.rstrip("/")
        if native_base.endswith("/compatible-mode/v1"):
            native_base = native_base[: -len("/compatible-mode/v1")]
        if native_base.endswith("/api/v1"):
            native_url = native_base + "/services/aigc/text-generation/generation"
        else:
            native_url = native_base + "/api/v1/services/aigc/text-generation/generation"
        native_payload = {
            "model": resolved_model,
            "input": {"messages": [{"role": "user", "content": query}]},
            "parameters": {
                "enable_search": True,
                "search_options": {
                    "forced_search": True,
                    "enable_source": True,
                    "enable_citation": True,
                    "citation_format": "[ref_<number>]",
                    "search_strategy": "max",
                },
                "result_format": "message",
            },
        }
        req = urllib.request.Request(
            native_url,
            data=json.dumps(native_payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + resolved_key},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(_friendly_llm_http_error(exc.code, detail, resolved_model)) from exc
    else:
        data = chat_completion(
            [
                {
                    "role": "system",
                    "content": "你是联网来源检索器。必须使用互联网搜索，优先官方网站、政府网站和院校官网，并保留可访问的来源链接。",
                },
                {"role": "user", "content": query},
            ],
            api_key=resolved_key,
            base_url=resolved_base,
            model=resolved_model,
            temperature=0.1,
            max_tokens=1200,
            extra_body={"enable_search": True},
            timeout=60,
        )
    answer = _message_content(data).strip()
    candidates = _embedded_search_results(data)
    for title, url in re.findall(r"\[([^\]]{1,160})\]\((https?://[^\s)]+)\)", answer):
        candidates.append({"title": title, "url": url})
    if not candidates:
        for url in re.findall(r"https?://[^\s<>\]\)\"']+", answer):
            candidates.append({"title": "联网引用来源", "url": url})

    results: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in candidates:
        url = str(item.get("url") or item.get("link") or "").strip()
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or url in seen:
            continue
        seen.add(url)
        results.append(
            {
                "title": str(item.get("title") or item.get("name") or parsed.netloc).strip(),
                "content": str(item.get("content") or item.get("snippet") or item.get("summary") or answer[:320]).strip(),
                "url": url,
            }
        )
        if len(results) >= max(1, min(max_results, 8)):
            break
    return results


def public_source_search(
    query: str,
    *,
    tavily_api_key: str | None = None,
    web_api_key: str | None = None,
    web_base_url: str | None = None,
    web_model: str | None = None,
    web_provider: str | None = None,
    max_results: int = 4,
) -> list[dict[str, str]]:
    if web_api_key or web_base_url or web_model or os.getenv("WEB_API_KEY"):
        try:
            results = model_web_search(
                query,
                api_key=web_api_key,
                base_url=web_base_url,
                model=web_model,
                provider=web_provider,
                max_results=max_results,
            )
            if results:
                return results
        except Exception:
            pass
    return tavily_search(query, api_key=tavily_api_key, max_results=max_results)


def _classify_school_source(item: dict[str, str]) -> str:
    text = f"{item.get('title', '')} {item.get('url', '')}".lower()
    if any(k in text for k in ("edu.cn", "招生", "本科招生", "就业质量", "官方", "学校官网")):
        return "官方/学校来源"
    if any(k in text for k in ("zhihu", "tieba", "bilibili", "xiaohongshu", "weibo", "知乎", "贴吧", "小红书", "微博")):
        return "学生口碑/社媒"
    return "公开网页"


_SCHOOL_OFFICIAL_NEGATIVE_HOSTS = (
    "baidu.com",
    "bing.com",
    "sogou.com",
    "so.com",
    "eol.cn",
    "gaokao.cn",
    "gk100.com",
    "zhihu.com",
    "baike.baidu.com",
    "sohu.com",
    "qq.com",
    "163.com",
    "thepaper.cn",
    "toutiao.com",
    "bilibili.com",
    "xiaohongshu.com",
    "weibo.com",
)
_SCHOOL_ADMISSION_HINTS = ("招生", "本科招生", "招生网", "招生信息", "zsb", "bkzs", "admission", "zs.", "join")
_SCHOOL_OFFICIAL_HINTS = ("官网", "学校官网", "大学官网", "学院官网", "官方")


def _school_site_fallback_url(school: str) -> str:
    query = urllib.parse.quote(f"{school} 本科招生网 官网")
    return f"https://www.baidu.com/s?wd={query}"


def _school_site_score(item: dict[str, str], school: str) -> int:
    title = str(item.get("title") or "")
    url = str(item.get("url") or "")
    content = str(item.get("content") or "")
    parsed = urllib.parse.urlparse(url)
    host = parsed.netloc.lower()
    path = parsed.path.lower()
    text = f"{title} {url} {content}".lower()
    school_l = school.lower()

    if not url or not host:
        return -100
    if any(host.endswith(h) or h in host for h in _SCHOOL_OFFICIAL_NEGATIVE_HOSTS):
        return -80

    score = 0
    if ".edu.cn" in host or host.endswith(".edu"):
        score += 45
    if school and school in title:
        score += 24
    elif school_l and school_l in text:
        score += 12
    if any(hint in text or hint in path or hint in host for hint in _SCHOOL_ADMISSION_HINTS):
        score += 26
    if any(hint in text for hint in _SCHOOL_OFFICIAL_HINTS):
        score += 14
    if parsed.scheme == "https":
        score += 4
    if len(path.strip("/").split("/")) <= 2:
        score += 3
    return score


def school_official_sites(
    school: str,
    *,
    api_key: str | None = None,
    web_api_key: str | None = None,
    web_base_url: str | None = None,
    web_model: str | None = None,
    web_provider: str | None = None,
) -> dict[str, Any]:
    school = (school or "").strip()
    fallback_url = _school_site_fallback_url(school)
    if not school:
        return {
            "school": "",
            "found": False,
            "fallback_search_url": fallback_url,
            "candidates": [],
            "message": "缺少院校名称。",
        }

    queries = [
        f"{school} 官网",
        f"{school} 本科招生网 官网",
        f"{school} 招生信息网",
    ]
    seen: set[str] = set()
    candidates: list[dict[str, Any]] = []
    for query in queries:
        for item in public_source_search(
            query,
            tavily_api_key=api_key,
            web_api_key=web_api_key,
            web_base_url=web_base_url,
            web_model=web_model,
            web_provider=web_provider,
            max_results=4,
        ):
            url = str(item.get("url") or "").strip()
            if not url or url in seen:
                continue
            seen.add(url)
            score = _school_site_score(item, school)
            if score < 0:
                continue
            candidate = {
                "title": item.get("title", "学校官网入口"),
                "url": url,
                "content": item.get("content", ""),
                "source_type": "官方入口候选" if score >= 45 else "待人工确认",
                "score": score,
                "query": query,
            }
            candidates.append(candidate)

    candidates.sort(key=lambda item: item.get("score", 0), reverse=True)
    admission = next(
        (item for item in candidates if any(hint in f"{item.get('title', '')} {item.get('url', '')}".lower() for hint in _SCHOOL_ADMISSION_HINTS)),
        None,
    )
    homepage = next((item for item in candidates if ".edu.cn" in str(item.get("url", "")).lower()), None)
    best = admission or homepage or (candidates[0] if candidates else None)
    return {
        "school": school,
        "found": bool(best),
        "best": best,
        "admission_site": admission,
        "homepage": homepage or best,
        "candidates": candidates[:6],
        "fallback_search_url": fallback_url,
        "queries": queries,
        "message": "已识别官方入口候选，请以打开页面的备案主体和学校名称为准。" if best else "未自动识别到官方入口，已准备官网搜索页。",
        "updated_at": datetime.now().strftime("%Y-%m-%d"),
        "disclaimer": DISCLAIMER,
    }


def _classify_policy_source(item: dict[str, str]) -> str:
    text = f"{item.get('title', '')} {item.get('url', '')}".lower()
    if any(k in text for k in ("考试院", "教育考试", "招生考试", "gaokao", "zk.", "zsks", "eea")):
        return "省教育考试院/官方"
    if any(k in text for k in ("moe.gov.cn", "教育部", "本科专业", "学科专业")):
        return "教育部/专业设置"
    if any(k in text for k in ("gov.cn", "ndrc.gov.cn", "miit.gov.cn", "mofcom.gov.cn", "nda.gov.cn", "nea.gov.cn")):
        return "国家/部委政策"
    if any(k in text for k in ("mohrss.gov.cn", "人社", "新职业", "职业分类")):
        return "人社/就业"
    if any(k in text for k in ("edu.cn", "高校", "就业质量")):
        return "高校/就业质量"
    return "公开行业资料"


def _major_industry_terms(major: str) -> str:
    major = major or ""
    groups = [
        (("计算机", "软件", "人工智能", "大数据", "物联网", "网络"), "数字经济 人工智能 软件 信息技术"),
        (("电气", "能源", "自动化", "新能源", "储能"), "新型电力系统 新能源 储能 智能制造"),
        (("电子", "通信", "集成电路", "微电子", "芯片"), "集成电路 电子信息 通信产业"),
        (("机械", "车辆", "智能制造", "机器人"), "高端装备 智能制造 机器人"),
        (("临床", "口腔", "医学", "药学"), "医疗卫生 生物医药 健康产业"),
        (("师范", "汉语言", "数学", "英语", "思政"), "教育 教师队伍 基础学科"),
        (("法学",), "法治建设 合规 公共治理"),
        (("会计", "金融", "经济"), "金融服务 数字金融 财会审计"),
        (("土木", "建筑", "交通"), "城市更新 基础设施 交通强国"),
        (("材料", "化工", "生物", "环境"), "新材料 绿色低碳 生物制造 环境治理"),
    ]
    for keywords, terms in groups:
        if any(keyword in major for keyword in keywords):
            return terms
    return major


def _major_trend_frame(major: str) -> dict[str, str]:
    major = major or ""
    if any(k in major for k in ("计算机", "软件", "人工智能", "大数据", "物联网")):
        return {
            "trajectory": "政策牵引较强，但岗位会继续分层；普通学生要看学校项目、实习城市和个人作品。",
            "watch_points": "算力、AI应用、数据安全、软件工程实践、企业实习机会。",
        }
    if any(k in major for k in ("电气", "能源", "自动化", "新能源", "储能")):
        return {
            "trajectory": "新能源、电网、智能制造和自动化仍有中期支撑；学校行业资源和工程训练决定下限。",
            "watch_points": "电网招聘、储能/新能源政策、地方制造业集群、校企合作基地。",
        }
    if any(k in major for k in ("临床", "口腔", "医学")):
        return {
            "trajectory": "需求稳定但培养周期长，未来四年仍要重点看学历门槛、规培路径和地区医院资源。",
            "watch_points": "执业资格、规培政策、医院招聘学历要求、家庭承受周期。",
        }
    if any(k in major for k in ("师范", "汉语言", "数学", "英语", "思政")):
        return {
            "trajectory": "教育岗位更依赖区域招录和学科结构，不应简单等同于稳定。",
            "watch_points": "本省教师招聘目录、学科缺口、公费师范/优师政策、考编竞争。",
        }
    if any(k in major for k in ("法学", "金融", "会计")):
        return {
            "trajectory": "职业入口清晰但竞争强，证书、学历和城市平台会放大差距。",
            "watch_points": "司法考试/CPA等资格、实习渠道、考公岗位、地方产业和金融机构密度。",
        }
    if any(k in major for k in ("土木", "材料", "化工", "生物", "环境", "护理")):
        return {
            "trajectory": "结构性分化明显，必须区分细分方向、学校层次和区域产业，不能只看专业大类。",
            "watch_points": "行业景气、岗位环境、薪资区间、是否必须读研、就业质量报告。",
        }
    return {
        "trajectory": "需要结合国家政策、区域产业和学校培养方案做二次判断。",
        "watch_points": "官方专业目录、产业规划、就业质量报告、区域重点企业和岗位要求。",
    }


def major_policy_trend(
    major: str | None,
    *,
    profile: dict[str, Any] | None = None,
    api_key: str | None = None,
    web_api_key: str | None = None,
    web_base_url: str | None = None,
    web_model: str | None = None,
    web_provider: str | None = None,
) -> dict[str, Any]:
    major = (major or "").strip()
    if not major:
        return {"error": "major required", "sections": [], "disclaimer": DISCLAIMER}

    profile = profile or {}
    industry_terms = _major_industry_terms(major)
    frame = _major_trend_frame(major)
    current_year = datetime.now().year
    window = f"{current_year}-{current_year + 3}"
    region = str(profile.get("region") or profile.get("province") or "")
    queries = [
        ("education_policy", "教育部 本科专业 设置 调整 优化 国家战略 急需 学科专业 " + major),
        ("national_strategy", f"site:gov.cn {industry_terms} 国家政策 产业规划 人才培养 {current_year} {current_year + 3}"),
        ("industry_policy", f"site:ndrc.gov.cn OR site:miit.gov.cn {industry_terms} 产业政策 发展规划 人才"),
        ("employment_signal", f"site:mohrss.gov.cn {industry_terms} 新职业 职业分类 人才需求 就业趋势"),
    ]
    if region:
        queries.append(("regional_signal", f"{region} {industry_terms} 重点产业 企业 人才政策 就业"))

    labels = {
        "education_policy": "教育部专业设置与调控",
        "national_strategy": "国家战略与产业规划",
        "industry_policy": "部委行业政策",
        "employment_signal": "就业与新职业信号",
        "regional_signal": "区域产业与企业线索",
    }
    sections: list[dict[str, Any]] = []
    for key, query in queries:
        raw_results = public_source_search(
            query,
            tavily_api_key=api_key,
            web_api_key=web_api_key,
            web_base_url=web_base_url,
            web_model=web_model,
            web_provider=web_provider,
            max_results=4,
        )
        results = []
        for item in raw_results[:4]:
            results.append(
                {
                    "title": item.get("title", "联网结果"),
                    "content": item.get("content", ""),
                    "url": item.get("url", ""),
                    "source_type": _classify_policy_source(item),
                }
            )
        sections.append({"key": key, "label": labels[key], "query": query, "results": results})

    return {
        "major": major,
        "industry_terms": industry_terms,
        "four_year_window": window,
        "trajectory": frame["trajectory"],
        "watch_points": frame["watch_points"],
        "sections": sections,
        "source_type": "联网政策趋势",
        "confidence_level": "中：官方政策和部委来源优先；行业资料只作辅助，结论需随政策与岗位变化复核",
        "updated_at": datetime.now().strftime("%Y-%m-%d"),
        "disclaimer": DISCLAIMER,
    }


def campus_life_insight(
    school: str,
    *,
    db_path: str | None = None,
    major: str | None = None,
    province: str | None = None,
    api_key: str | None = None,
    web_api_key: str | None = None,
    web_base_url: str | None = None,
    web_model: str | None = None,
    web_provider: str | None = None,
) -> dict[str, Any]:
    school = (school or "").strip()
    if not school:
        return {"error": "school required", "sections": [], "disclaimer": DISCLAIMER}

    context = " ".join(x for x in (province, major) if x)
    local_living = local_school_living_profile(db_path or "", school)
    official_site = school_official_sites(
        school,
        api_key=api_key,
        web_api_key=web_api_key,
        web_base_url=web_base_url,
        web_model=web_model,
        web_provider=web_provider,
    )
    queries = [
        ("official", f"{school} 本科招生网 招生章程 招生计划 {context}".strip()),
        ("location", f"{school} 校区 地理位置 交通 {context}".strip()),
        ("review", f"{school} 学生评价 口碑 就读体验 {context}".strip()),
        ("enterprise", f"{school} 就业质量报告 重点就业单位 周边企业 实习 {context}".strip()),
    ]
    labels = {
        "official": "官方招生与计划",
        "location": "地理位置与校区",
        "review": "院校评价与口碑",
        "enterprise": "就业质量与周边企业",
    }
    sections: list[dict[str, Any]] = []
    living_results = [
        {
            "title": "｜".join(
                value for value in (
                    item.get("source_school_name"), item.get("batch_level"), item.get("gradient")
                ) if value
            ),
            "content": "；".join(
                value for value in (
                    item.get("dorm_condition"),
                    f"校内设施：{item.get('campus_facilities')}" if item.get("campus_facilities") else "",
                ) if value
            ),
            "url": "",
            "source_type": "本地表格导入",
        }
        for item in local_living.get("variants") or []
    ]
    sections.append({
        "key": "dorm",
        "label": "宿舍与校内设施（本地数据库）",
        "query": "本地宿舍资料库未收录时不自动联网搜索宿舍信息",
        "results": living_results,
    })
    for key, query in queries:
        raw_results = public_source_search(
            query,
            tavily_api_key=api_key,
            web_api_key=web_api_key,
            web_base_url=web_base_url,
            web_model=web_model,
            web_provider=web_provider,
            max_results=4,
        )
        results = []
        for item in raw_results[:4]:
            results.append(
                {
                    "title": item.get("title", "联网结果"),
                    "content": item.get("content", ""),
                    "url": item.get("url", ""),
                    "source_type": _classify_school_source(item),
                }
            )
        if key == "official" and official_site.get("best"):
            best = official_site["best"]
            official_result = {
                "title": best.get("title") or f"{school} 官方入口",
                "content": "优先打开学校官网或本科招生网核对招生章程、招生计划和联系方式。",
                "url": best.get("url", ""),
                "source_type": "官方入口候选",
            }
            results = [official_result] + [item for item in results if item.get("url") != official_result["url"]]
        sections.append({"key": key, "label": labels[key], "query": query, "results": results})

    return {
        "school": school,
        "major": major or "",
        "province": province or "",
        "official_site": official_site,
        "local_living_profile": local_living,
        "sections": sections,
        "source_type": "本地宿舍资料 + 联网检索",
        "confidence_level": "中：官方来源优先；学生评价和社媒口碑只作为线索，需交叉验证",
        "updated_at": datetime.now().strftime("%Y-%m-%d"),
        "disclaimer": DISCLAIMER,
    }


def source_metadata(db_path: str) -> dict[str, Any]:
    if not os.path.exists(db_path):
        return {
            "source_type": "本地数据库",
            "status": "missing",
            "confidence_level": "未知",
            "updated_at": "",
        }
    updated = datetime.fromtimestamp(os.path.getmtime(db_path)).strftime("%Y-%m-%d %H:%M:%S")
    return {
        "source_type": "本地数据库",
        "status": "available",
        "confidence_level": "中-高：历史投档/录取数据，仍需以当年官方发布为准",
        "updated_at": updated,
    }


def admission_source_fields(year: int | None, source_file: str | None, db_path: str) -> dict[str, Any]:
    meta = source_metadata(db_path)
    return {
        "source_type": meta["source_type"],
        "confidence_level": meta["confidence_level"],
        "updated_at": meta["updated_at"],
        "data_year": year,
        "source_file": source_file or "admission_clean.db",
        "risk_note": "历史数据只反映往年投档情况，不代表当年录取结果。",
    }


REGION_PROVINCE_GROUPS: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (("长三角",), ("上海", "江苏", "浙江", "安徽")),
    (("江浙沪",), ("上海", "江苏", "浙江")),
    (("珠三角",), ("广东",)),
    (("京津冀",), ("北京", "天津", "河北")),
)


def target_region_provinces(region: str | None) -> list[str]:
    text = str(region or "")
    provinces: list[str] = []
    for triggers, values in REGION_PROVINCE_GROUPS:
        if any(trigger in text for trigger in triggers):
            provinces.extend(value for value in values if value not in provinces)
    for province in PROVINCE_POLICIES:
        if province in text and province not in provinces:
            provinces.append(province)
    return provinces


def local_admission_data_context(
    db_path: str,
    province: str,
    *,
    category: str = "",
    batch: str = "",
    keywords: list[str] | None = None,
    rank: int = 0,
    region: str = "",
    sample_limit: int = 12,
) -> dict[str, Any]:
    """Return explicit local-data facts so consultation cannot overlook them."""
    if not db_path or not os.path.exists(db_path) or not province:
        return {"available": False, "province": province or "", "reason": "本地数据库不可用"}
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        latest_row = conn.execute(
            """
            SELECT MAX(year) AS latest_year
            FROM admission
            WHERE province LIKE ? AND rank>0
              AND COALESCE(major_name,'')<>'' AND major_name<>'院校最低分'
            """,
            (f"%{province}%",),
        ).fetchone()
        latest_year = int((latest_row or {}).get("latest_year") or 0) if isinstance(latest_row, dict) else int(latest_row[0] or 0)
        if not latest_year:
            return {"available": False, "province": province, "reason": "本地库没有可用的专业级位次记录"}

        conditions = [
            "a.province LIKE ?", "a.year=?", "a.rank>0",
            "COALESCE(a.major_name,'')<>''", "a.major_name<>'院校最低分'",
        ]
        params: list[Any] = [f"%{province}%", latest_year]
        if category:
            conditions.append("a.category LIKE ?")
            params.append(f"%{category}%")
        if batch and batch != "其他":
            conditions.append("a.batch LIKE ?")
            params.append(f"%{batch}%")
        where = " AND ".join(conditions)
        totals = conn.execute(
            f"""
            SELECT COUNT(*) AS rows, COUNT(DISTINCT a.school_name) AS schools,
                   COUNT(DISTINCT a.major_name) AS majors
            FROM admission a WHERE {where}
            """,
            params,
        ).fetchone()

        normalized_keywords = [str(word).strip() for word in (keywords or []) if str(word).strip()]
        keyword_sql = ""
        keyword_params: list[Any] = []
        if normalized_keywords:
            keyword_sql = " AND (" + " OR ".join("a.major_name LIKE ?" for _ in normalized_keywords) + ")"
            keyword_params = [f"%{word}%" for word in normalized_keywords]
        matching = conn.execute(
            f"SELECT COUNT(*) FROM admission a WHERE {where}{keyword_sql}",
            params + keyword_params,
        ).fetchone()[0]

        region_provinces = target_region_provinces(region)
        region_sql = ""
        region_params: list[Any] = []
        if region_provinces:
            region_sql = " AND sp.province IN (" + ",".join("?" for _ in region_provinces) + ")"
            region_params = list(region_provinces)
        region_rows = 0
        matching_region_rows = 0
        if region_provinces:
            region_rows = int(conn.execute(
                f"""
                SELECT COUNT(*) FROM admission a
                JOIN school_profile sp ON sp.school_name=a.school_name
                WHERE {where}{region_sql}
                """,
                params + region_params,
            ).fetchone()[0] or 0)
            matching_region_rows = int(conn.execute(
                f"""
                SELECT COUNT(*) FROM admission a
                JOIN school_profile sp ON sp.school_name=a.school_name
                WHERE {where}{keyword_sql}{region_sql}
                """,
                params + keyword_params + region_params,
            ).fetchone()[0] or 0)

        sample_conditions = where + keyword_sql + region_sql
        sample_params = params + keyword_params + region_params
        order_sql = "ABS(a.rank-?) ASC, a.rank ASC" if rank > 0 else "a.rank ASC"
        if rank > 0:
            sample_params.append(int(rank))
        sample_params.append(max(1, min(int(sample_limit or 12), 30)))
        sample_rows = conn.execute(
            f"""
            SELECT a.school_name, a.major_name, a.score, a.rank, a.year, a.category,
                   a.batch, a.source_file, sp.province AS school_province, sp.city
            FROM admission a
            LEFT JOIN school_profile sp ON sp.school_name=a.school_name
            WHERE {sample_conditions}
            ORDER BY {order_sql}
            LIMIT ?
            """,
            sample_params,
        ).fetchall()
        if not sample_rows and (keyword_sql or region_sql):
            fallback_params = list(params)
            if rank > 0:
                fallback_params.append(int(rank))
            fallback_params.append(max(1, min(int(sample_limit or 12), 30)))
            sample_rows = conn.execute(
                f"""
                SELECT a.school_name, a.major_name, a.score, a.rank, a.year, a.category,
                       a.batch, a.source_file, sp.province AS school_province, sp.city
                FROM admission a
                LEFT JOIN school_profile sp ON sp.school_name=a.school_name
                WHERE {where}
                ORDER BY {order_sql}
                LIMIT ?
                """,
                fallback_params,
            ).fetchall()

        sources = conn.execute(
            f"""
            SELECT a.source_file, COUNT(*) AS rows
            FROM admission a WHERE {where}
            GROUP BY a.source_file ORDER BY rows DESC LIMIT 5
            """,
            params,
        ).fetchall()
        catalog = None
        try:
            catalog_row = conn.execute(
                """
                SELECT dataset_name, data_year, data_scope, row_count,
                       usable_rank_rows, source_file, verified_at
                FROM local_dataset_catalog
                WHERE province=? AND data_year=?
                ORDER BY verified_at DESC LIMIT 1
                """,
                (province, latest_year),
            ).fetchone()
            catalog = dict(catalog_row) if catalog_row else None
        except sqlite3.Error:
            catalog = None

        total_rows = int(totals["rows"] or 0)
        return {
            "available": total_rows > 0,
            "province": province,
            "latest_year": latest_year,
            "category": category,
            "batch": batch,
            "major_rows": total_rows,
            "school_count": int(totals["schools"] or 0),
            "major_count": int(totals["majors"] or 0),
            "matching_major_rows": int(matching or 0),
            "target_region": region,
            "target_region_provinces": region_provinces,
            "target_region_rows": region_rows,
            "matching_target_region_rows": matching_region_rows,
            "source_files": [dict(row) for row in sources],
            "samples": [dict(row) for row in sample_rows],
            "catalog": catalog,
            "confidence_level": "中-高：专业最低分与最低位次已入本地库，仍不构成录取承诺",
            "usage_rule": "可直接用于历史位次筛选；当年计划、章程和专业培养路径仍需官方复核。",
        }
    finally:
        conn.close()


def policy_for(province: str | None) -> dict[str, Any]:
    province = (province or "").strip()
    policy = PROVINCE_POLICIES.get(province)
    if not policy:
        return {
            "province": province,
            "mode": "待核实",
            "volunteer_count": None,
            "batch_note": "该省份政策未内置，请以当年省教育考试院正式文件为准。",
            "source_type": "本地政策规则",
            "confidence_level": "低：需要联网或官方文件复核",
            "updated_at": "2026-06-19",
            "disclaimer": DISCLAIMER,
        }
    return {
        "province": province,
        **policy,
        "source_type": "本地政策规则",
        "confidence_level": "中：按系统内置规则提示，仍需以当年官方政策为准",
        "updated_at": "2026-06-19",
        "disclaimer": DISCLAIMER,
    }


def policy_insight(
    province: str | None,
    *,
    api_key: str | None = None,
    web_api_key: str | None = None,
    web_base_url: str | None = None,
    web_model: str | None = None,
    web_provider: str | None = None,
) -> dict[str, Any]:
    province = (province or "").strip()
    base = policy_for(province)
    if not province:
        return {**base, "sections": [], "source_type": "本地政策规则", "disclaimer": DISCLAIMER}

    current_year = datetime.now().year
    mode = str(base.get("mode") or "")
    subject_rule_terms = "专业平行志愿 1个专业类+1个学校" if "专业平行志愿" in mode else "院校专业组 专业+院校"
    queries = [
        ("exam_policy", f"{province} 教育考试院 {current_year} 高考 普通类 志愿填报 政策"),
        ("admission_rules", f"{province} 教育考试院 {current_year} 普通高校招生 投档录取办法 平行志愿 {mode}"),
        ("subject_rules", f"{province} {current_year} 高考 选科要求 {subject_rule_terms} 普通类"),
        ("official_notice", f"{province} 招生考试 {current_year} 高考 志愿填报 时间 批次 官方通知"),
    ]
    labels = {
        "exam_policy": "省考试院政策文件",
        "admission_rules": "投档录取规则",
        "subject_rules": "选科与志愿单位要求",
        "official_notice": "填报时间与批次通知",
    }
    sections: list[dict[str, Any]] = []
    for key, query in queries:
        raw_results = public_source_search(
            query,
            tavily_api_key=api_key,
            web_api_key=web_api_key,
            web_base_url=web_base_url,
            web_model=web_model,
            web_provider=web_provider,
            max_results=4,
        )
        results = []
        for item in raw_results[:4]:
            results.append(
                {
                    "title": item.get("title", "联网结果"),
                    "content": item.get("content", ""),
                    "url": item.get("url", ""),
                    "source_type": _classify_policy_source(item),
                }
            )
        sections.append({"key": key, "label": labels[key], "query": query, "results": results})

    return {
        **base,
        "sections": sections,
        "source_type": "本地政策规则 + 独立联网来源核验",
        "confidence_level": "中：内置规则只作快速提示，最终以省教育考试院、招生考试机构和当年正式文件为准",
        "updated_at": datetime.now().strftime("%Y-%m-%d"),
        "disclaimer": DISCLAIMER,
    }


def assess_major_adi(major: str | None, profile: dict[str, Any] | None = None) -> dict[str, Any]:
    major = (major or "").strip()
    profile = profile or {}
    for keywords, rule in MAJOR_RULES:
        if any(k in major for k in keywords):
            result = {"major": major, **rule}
            break
    else:
        result = {
            "major": major,
            "name": "通用专业方向",
            "dimensions": {"paths": 3, "reach": 3, "correct": 3, "recover": 3},
            "path": "需要结合课程难度、学校层次、城市机会和个人目标继续核查。",
            "demand": "暂未内置该专业的细分就业规则，建议补充权威就业质量报告和培养方案。",
            "risk": "不要只看专业名称，需核查具体培养方向、转专业政策和近年就业去向。",
        }

    goal = str(profile.get("goal") or "")
    family = str(profile.get("family") or "")
    notes = []
    if "就业" in goal or "赚钱" in goal:
        notes.append("用户诉求偏就业，应优先核查岗位数量、实习机会和薪资分布。")
    if "考公" in goal or "稳定" in goal:
        notes.append("用户诉求偏稳定，应额外核查本省招录专业目录和编制岗位变化。")
    if "普通" in family or "无资源" in family:
        notes.append("家庭资源一般时，建议优先选择路径清晰、技能可迁移的方向。")

    dimensions = dict(result.get("dimensions") or {})
    if "就业" in goal or "赚钱" in goal:
        dimensions["reach"] = min(5, dimensions.get("reach", 3) + 0.5)
    if "考公" in goal or "稳定" in goal:
        dimensions["recover"] = min(5, dimensions.get("recover", 3) + 0.5)
    if "普通" in family or "无资源" in family:
        dimensions["recover"] = max(1, dimensions.get("recover", 3) - 0.5)
    score = 1
    for key in ("paths", "reach", "correct", "recover"):
        dimensions[key] = max(1, min(5, dimensions.get(key, 3)))
        score *= dimensions[key]
    if score > 300:
        tier = "低难：路径可复制"
    elif score >= 150:
        tier = "中等：规划可实现"
    elif score >= 50:
        tier = "较难：依赖个体能力"
    else:
        tier = "高难：失败代价较高"
    bottleneck_key = min(dimensions, key=dimensions.get)
    bottleneck = DIMENSION_LABELS.get(bottleneck_key, bottleneck_key)

    return {
        **result,
        "dimensions": dimensions,
        "adi_score": round(score, 1),
        "tier": tier,
        "bottleneck_key": bottleneck_key,
        "bottleneck": bottleneck,
        "fit_notes": notes,
        "path_fit_score": round(sum(dimensions.values()) / (len(dimensions) * 5) * 100),
        "scoring_formula": "路径宽度25% + 可达性25% + 纠偏能力25% + 损失可控25%",
        "source_type": "本地路径适配规则",
        "confidence_level": "中：规则评估，需结合真实招生计划和就业数据",
        "updated_at": "2026-06-19",
        "disclaimer": DISCLAIMER,
    }





PROFILE_LABELS = {
    "province": "省份", "subjects": "选科/科类", "score": "高考分数", "rank": "全省位次",
    "batch": "填报批次", "major": "目标专业/方向", "avoid": "明确排斥项",
    "region": "城市与地域偏好", "postgrad_intent": "读研倾向",
    "civil_service_intent": "考公/体制内倾向", "accept_adjustment": "是否接受调剂",
    "budget_level": "预算承受分层", "family": "家庭与资源补充", "goal": "核心目标",
}

BUDGET_LABELS = {
    "LOW": "谨慎型：优先公办、控制学费与城市生活成本",
    "MEDIUM": "平衡型：可在专业价值明确时接受适度额外投入",
    "HIGH": "弹性型：可将民办/中外合作/高成本城市纳入比较",
}


def _campus_sections(campus: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(section.get("key") or ""): section for section in campus.get("sections") or []}




def _contains_any(text: str, words: tuple[str, ...]) -> bool:
    return any(word in text for word in words)


def _core_risks(
    profile: dict[str, Any], recommendations: dict[str, Any], adi: dict[str, Any],
    major_trend: dict[str, Any], campus: dict[str, Any],
) -> list[dict[str, str]]:
    major = str(profile.get("major") or "")
    sections = _campus_sections(campus)
    all_items = [item for bucket in ("chong", "wen", "bao") for item in recommendations.get(bucket) or []]
    quotas = [item.get("quota") for item in all_items if item.get("quota") not in (None, "", 0, "0")]
    years = {str(item.get("year")) for item in all_items if item.get("year")}
    trend_sources = sum(len(section.get("results") or []) for section in major_trend.get("sections") or [])
    postgrad = str(profile.get("postgrad_intent") or "")
    civil = str(profile.get("civil_service_intent") or "")

    plan_reason = (f"候选数据中发现 {len(quotas)} 条计划数字段，但仍需与当年官方招生计划逐项比对。"
                   if quotas else "历史候选中没有足够的计划数序列，无法判断缩招或扩招。")
    new_reason = (f"当前历史候选覆盖 {len(years)} 个年份；只能辅助判断，不能替代专业备案和培养方案。"
                  if years else "没有形成可连续比较的历史年份，无法确认是否为新增专业或首次招生。")
    location_count = len((sections.get("location") or {}).get("results") or [])
    location_reason = (f"已找到 {location_count} 条校区位置线索，仍需核对录取专业对应的具体校区。"
                       if location_count else "没有完成目标专业对应校区、交通和实习半径的可靠核验。")
    postgrad_reason = ("读研倾向较强，需要把保研率、考研去向和培养周期列为硬核验项。"
                       if "不" not in postgrad else "读研倾向不强，更应检查本科直就业的岗位质量和技能可迁移性。")
    if _contains_any(major, ("医学", "临床", "口腔", "基础", "生物", "化学", "法学")):
        postgrad_reason += " 该方向通常更依赖学历或资格门槛，属于重点风险信号。"
    ai_reason = "当前专业未触发明显的生成式 AI 高替代规则，仍需检查课程是否包含数据与工具能力。"
    if _contains_any(major, ("新闻", "广告", "翻译", "设计", "会计", "文秘", "电商", "计算机", "软件", "人工智能")):
        ai_reason = "该方向的部分初级任务受 AI 工具重塑较快；应优先核验课程更新、项目实践和复合能力培养。"
    intense = _contains_any(major, ("医学", "临床", "口腔", "建筑", "计算机", "软件", "电气", "自动化", "数学", "物理"))
    intensity_reason = ("该方向触发高强度学习规则：课程密度、实验/项目和持续自学要求可能较高。"
                        if intense else "未触发系统内置高强度专业关键词，仍需查看真实培养方案与课程表。")
    civil_reason = ("考公倾向较强，必须按目标省份近年职位表核对专业目录、学历和应届身份要求。"
                    if "不" not in civil else "考公不是当前主线，可把岗位覆盖作为退路而非核心选校依据。")
    if _contains_any(major, ("法学", "中文", "汉语言", "计算机", "会计", "财政", "税收", "统计")):
        civil_reason += " 专业名称可能覆盖部分岗位，但不能据此承诺有岗。"

    return [
        {"id": "V1", "name": "缩招/扩招风险", "level": "待核验", "reason": plan_reason, "action": "下载当年省级招生计划，对比院校、专业、校区和计划数。"},
        {"id": "V2", "name": "新增专业风险", "level": "待核验", "reason": new_reason, "action": "核对专业设置年份、首届毕业时间、师资和实验条件。"},
        {"id": "V3", "name": "偏远校区风险", "level": "中" if location_count else "待核验", "reason": location_reason, "action": "确认四年所在校区、通勤、实习城市距离，避免只看学校主校区。"},
        {"id": "V4", "name": "考研压力风险", "level": "中-高" if "不" not in postgrad else "中", "reason": postgrad_reason, "action": "核对保研资格、升学去向、本科直就业出口和总培养周期。"},
        {"id": "V5", "name": "AI 影响风险", "level": "中" if trend_sources else "待核验", "reason": ai_reason, "action": "看课程是否持续更新，评估专业能力能否与 AI 工具形成互补。"},
        {"id": "V6", "name": "高强度专业风险", "level": "中-高" if intense else "待核验", "reason": intensity_reason, "action": "用培养方案、课程表和转专业规则做承受力复核。"},
        {"id": "V7", "name": "考公适配风险", "level": "中" if "不" not in civil else "低-中", "reason": civil_reason, "action": "抽查近三年目标地区公务员/事业编职位表，不以专业名称直接推断。"},
    ]




def _append_risk_section(lines: list[str], title: str, risks: list[dict[str, str]]) -> None:
    lines.extend(["", f"## {title}"])
    for risk in risks:
        lines.extend([
            f"- {risk['id']}｜{risk['name']}｜风险级别：{risk['level']}",
            f"- 判断依据：{risk['reason']}",
            f"- 下一步核验：{risk['action']}",
        ])






REPORT_BUCKET_TARGETS = {
    # 基础版只给出可操作的核心短名单；深度版才扩展到完整核验池。
    # 即使总候选不足 40 个，两档也不会再输出完全相同的候选集合。
    "basic": {"A": 4, "B": 6, "C": 3},
    "deep": {"A": 12, "B": 18, "C": 10},
}


def _report_candidate_identity(item: dict[str, Any]) -> tuple[str, str, Any]:
    return (
        str(item.get("school") or item.get("school_name") or ""),
        str(item.get("major") or item.get("major_name") or ""),
        item.get("year"),
    )


def _candidate_name(item: dict[str, Any]) -> tuple[str, str]:
    raw_major = str(item.get("major") or item.get("major_name") or "专业待核验")
    display_major = raw_major.replace("校本纸", "校本部").replace("（（", "（").replace("））", "）")
    if len(display_major) > 80:
        display_major = display_major[:77].rstrip("，,、；;（(") + "…"
    return (
        str(item.get("school") or item.get("school_name") or "院校待核验"),
        display_major,
    )


def _append_long_major_appendix(lines: list[str], candidates: list[dict[str, Any]]) -> None:
    long_items = []
    for item in candidates:
        raw = str(item.get("major") or item.get("major_name") or "")
        if len(raw) > 80:
            long_items.append((item.get("candidate_id") or "候选", raw))
    if not long_items:
        return
    lines.extend(["", "## 附录：超长专业名称原文"])
    for candidate_id, raw in long_items[:30]:
        lines.append(f"- {candidate_id}：{raw}")


def _enrich_report_candidates(
    recommendations: dict[str, Any], profile: dict[str, Any], db_path: str,
) -> dict[str, Any]:
    source_buckets = {
        "chong": list(recommendations.get("chong") or []),
        "wen": list(recommendations.get("wen") or []),
        "bao": list(recommendations.get("bao") or []),
    }
    for item in recommendations.get("pending_verification") or []:
        bucket = str(item.get("original_bucket") or "wen")
        if bucket not in source_buckets:
            bucket = "wen"
        source_buckets[bucket].append(item)
    filtered = CandidateFilter(profile, db_path).apply(source_buckets).as_dict()
    prior_excluded = recommendations.get("excluded") or []
    prior_backup = recommendations.get("backup") or []
    filtered["excluded"] = prior_excluded + filtered["excluded"]
    filtered["backup"] = prior_backup + filtered["backup"]
    filtered["initial_recall_count"] = int(recommendations.get("initial_recall_count") or 0)
    filtered["candidate_pool_recall"] = recommendations.get("candidate_pool_recall") or {}
    for bucket in ("chong", "wen", "bao", "pending_verification", "backup"):
        enriched = []
        for raw in filtered[bucket]:
            item = dict(raw)
            school, major = _candidate_name(item)
            evidence = candidate_evidence(db_path, school, major) if db_path else []
            local_living = local_school_living_profile(
                db_path,
                school,
                batch_level=profile.get("batch") or item.get("batch") or None,
            ) if db_path else {"found": False, "variants": []}
            item["evidence"] = evidence
            item["local_living_profile"] = local_living
            if local_living.get("found"):
                item["dorm_condition"] = local_living.get("dorm_condition") or ""
                item["campus_facilities"] = local_living.get("campus_facilities") or ""
                if not item.get("school_location"):
                    item["school_location"] = local_living.get("school_location") or ""
            item.update(major_match_profile(str(profile.get("major") or ""), item, db_path))
            item.update(calculate_rank_margin(item.get("rank"), profile.get("rank") or item.get("user_rank")))
            item.update(calculate_city_score(item, profile, db_path))
            item.update(calculate_evidence_completeness(item, evidence))
            item.update(plan_change_profile(
                db_path, school, major,
                str(profile.get("province") or item.get("admission_province") or item.get("province") or ""),
            ))
            item["candidate_id"] = item.get("candidate_id") or candidate_identifier(item, profile)
            item["evidence_status"] = "verified" if item.get("trusted_evidence_count", 0) >= 2 else "pending"
            item["deep_focus_eligible"] = bool(item.get("can_enter_deep_report"))
            enriched.append(item)
        filtered[bucket] = enriched
    filtered["focus_candidates"] = select_focus_candidates(filtered, 15)
    return filtered


def _select_report_candidates(
    filtered: dict[str, Any], tier: str,
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    targets = REPORT_BUCKET_TARGETS[tier]
    mapping = {"A": "bao", "B": "wen", "C": "chong"}
    selected: dict[str, list[dict[str, Any]]] = {"A": [], "B": [], "C": []}
    flat: list[dict[str, Any]] = []
    seen: set[tuple[str, str, Any]] = set()
    for letter in ("A", "B", "C"):
        for raw in filtered[mapping[letter]]:
            identity = _report_candidate_identity(raw)
            if identity in seen:
                continue
            item = {**raw, "bucket": letter}
            selected[letter].append(item)
            flat.append(item)
            seen.add(identity)
            if len(selected[letter]) >= targets[letter]:
                break
    return selected, flat


def _select_report_pending(
    filtered: dict[str, Any], selected: dict[str, list[dict[str, Any]]], tier: str,
) -> list[dict[str, Any]]:
    """Fill unoccupied A/B/C report slots with clearly labelled pending rows."""
    targets = REPORT_BUCKET_TARGETS[tier]
    letter_for_bucket = {"bao": "A", "wen": "B", "chong": "C"}
    remaining = {letter: max(targets[letter] - len(selected[letter]), 0) for letter in targets}
    output: list[dict[str, Any]] = []
    for letter in ("A", "B", "C"):
        for raw in filtered.get("pending_verification") or []:
            bucket = str(raw.get("original_bucket") or "wen")
            if letter_for_bucket.get(bucket) != letter or remaining[letter] <= 0:
                continue
            output.append({**raw, "bucket": letter})
            remaining[letter] -= 1
    return output


def _policy_for_report(profile: dict[str, Any], db_path: str) -> dict[str, Any]:
    province = str(profile.get("province") or "")
    batch = str(profile.get("batch") or "本科批")
    category = str(profile.get("category") or "普通类")
    year = int(profile.get("year") or 2026)
    stored = get_policy_rule(db_path, province, year, category, batch) if db_path else None
    return stored or policy_for(province)


def _append_policy_rule(lines: list[str], policy: dict[str, Any], profile: dict[str, Any]) -> None:
    province = profile.get("province") or "未填写"
    batch = profile.get("batch") or "未填写"
    lines.extend(["", "## 政策规则说明"])
    if province == "重庆" and batch == "本科批":
        lines.extend([
            "- 重庆 2026 年普通类本科批设置 96 个专业平行志愿。",
            "- 志愿单位：1 个专业（类）+1 个学校；每个志愿已经绑定具体专业与学校。",
            "- 大类专业仍存在入校后分流风险，不能只看大类名称命中目标方向；须核验包含专业、分流时间、绩点规则及是否影响保研竞争。",
            "- 专业可接受性边界：每个候选专业本身都必须能接受，不能用学校最低线代替专业志愿判断。",
            "- 承接风险：重点检查未投到目标志愿时，后续 B/A 档数量、梯度和专业方向是否足够。",
            f"- 官方规则来源：{policy.get('source_url') or '重庆市教育委员会当年招生规定'}",
        ])
    else:
        lines.extend([
            f"- {province}{batch}：{policy.get('mode') or policy.get('volunteer_mode') or '填报模式待核验'}。",
            f"- 志愿数量：{policy.get('volunteer_count') or '待核验'}；{policy.get('batch_note') or '以当年省考试院文件为准'}",
            "- 非重庆专业平行志愿批次，专业组与专业调剂规则必须按本省当年文件单独核验。",
        ])


def _append_evidence_grade_guide(lines: list[str]) -> None:
    lines.extend(["", "## 证据等级说明"])
    for grade in ("S", "A", "B", "C", "D"):
        meta = SOURCE_GRADES[grade]
        usage = {
            "S": "可支撑政策、计划、章程、录取、学费与校区事实",
            "A": "可支撑专业建设、培养方案与就业报告事实",
            "B": "只作权威背景补充",
            "C": "只作民间风险信号，不能单独形成事实判断",
            "D": "只作检索线索，默认不进入正文结论",
        }[grade]
        lines.append(f"- {grade} 级｜{meta['label']}｜{usage}。")


def _append_exclusion_list(lines: list[str], filtered: dict[str, Any], limit: int = 30) -> None:
    lines.extend(["", "## 候选排除清单"])
    items = (filtered.get("excluded") or []) + (filtered.get("backup") or [])
    if not items:
        lines.append("- 当前没有可展示的排除项；仍需在当年计划发布后重新执行铁筛。")
        return
    seen: set[tuple[str, str, str]] = set()
    count = 0
    for item in items:
        school, major = _candidate_name(item)
        reason = str(item.get("filter_reason") or "不进入默认主推荐")
        identity = (school, major, reason)
        if identity in seen:
            continue
        seen.add(identity)
        status = "备选池" if item.get("filter_status") == "backup" else "已排除"
        lines.append(f"- {school}｜{major}｜{status}｜原因：{reason}｜证据：用户问卷/结构化字段。")
        count += 1
        if count >= limit:
            break


def _unique_candidate_items(filtered: dict[str, Any], *, include_backup: bool = True) -> list[dict[str, Any]]:
    keys = ["bao", "wen", "chong", "pending_verification"]
    if include_backup:
        keys.append("backup")
    output = []
    seen = set()
    for key in keys:
        for item in filtered.get(key) or []:
            identity = _report_candidate_identity(item)
            if identity in seen:
                continue
            seen.add(identity)
            output.append(item)
    return output


def _candidate_quality_stats(filtered: dict[str, Any]) -> dict[str, Any]:
    items = _unique_candidate_items(filtered, include_backup=False)
    all_items = _unique_candidate_items(filtered, include_backup=True)
    denominator = max(len(items), 1)
    main_count = sum(len(filtered.get(key) or []) for key in ("bao", "wen", "chong"))
    pending_count = len(filtered.get("pending_verification") or [])
    backup_count = len(filtered.get("backup") or [])
    field_rates = {
        field: round(sum(item.get(field) not in (None, "", 0, "0") for item in items) / denominator, 2)
        for field in ("plan_count", "campus", "tuition", "subject_requirement")
    }
    official_rate = round(sum((item.get("trusted_evidence_count") or 0) >= 2 for item in items) / denominator, 2)
    average = round(sum(float(item.get("evidence_completeness") or 0) for item in items) / denominator, 2)
    return {
        "total": len(items), "main_count": main_count, "pending_count": pending_count,
        "initial_recall_count": int(filtered.get("initial_recall_count") or len(items)),
        "backup_count": backup_count,
        "region_conflict_count": sum(bool(item.get("region_conflict")) for item in all_items),
        "adjacent_count": sum(item.get("major_match_type") == "adjacent_match" for item in all_items),
        "insufficient_evidence_count": sum(float(item.get("evidence_completeness") or 0) < 0.75 for item in items),
        "field_rates": field_rates, "official_rate": official_rate, "average_completeness": average,
    }


def _append_candidate_quality(lines: list[str], filtered: dict[str, Any]) -> dict[str, Any]:
    stats = _candidate_quality_stats(filtered)
    lines.extend([
        "", "## 候选池质量总览",
        f"- 初始召回池 {stats['initial_recall_count']} 个；先召回，再做专业解析、位次分档与证据核验。证据不足不会在召回阶段删除候选。",
        f"- 本次进入报告候选共 {stats['total']} 个：可进入主表 {stats['main_count']} 个，待核验 {stats['pending_count']} 个；另有备选 {stats['backup_count']} 个。",
        f"- 地域冲突 {stats['region_conflict_count']} 个；专业相邻 {stats['adjacent_count']} 个；证据完整度低于 75% {stats['insufficient_evidence_count']} 个。",
        f"- 主池平均证据完整度：{stats['average_completeness']:.0%}。候选进入主表不再只看历史位次。",
        "", "## 候选字段完整度统计",
        f"- 计划数完整率：{stats['field_rates']['plan_count']:.0%}",
        f"- 校区完整率：{stats['field_rates']['campus']:.0%}",
        f"- 学费完整率：{stats['field_rates']['tuition']:.0%}",
        f"- 选科要求完整率：{stats['field_rates']['subject_requirement']:.0%}",
        f"- 每候选至少 2 条 S/A 来源覆盖率：{stats['official_rate']:.0%}",
    ])
    return stats


def _append_major_path_explanation(lines: list[str], filtered: dict[str, Any], profile: dict[str, Any]) -> None:
    items = _unique_candidate_items(filtered, include_backup=False)
    seen = set()
    rows = []
    for item in items:
        major = _candidate_name(item)[1]
        if major in seen:
            continue
        seen.add(major)
        rows.append(item)
        if len(rows) >= 8:
            break
    lines.extend([
        "", "## 专业路径解释", "",
        "| 主专业 | 包含专业 | 项目标签 | 专业关系 | 大类分流风险 | 关系解释 |",
        "|---|---|---|---|---|---|",
    ])
    if not rows:
        lines.append("| 暂无 | — | — | 待核验 | — | 当前没有满足硬约束的专业候选 |")
        return
    for item in rows:
        major = item.get("major_main") or _candidate_name(item)[1]
        included = "、".join(item.get("included_majors") or []) or "未解析/待核验"
        programs = "、".join(item.get("program_tags") or []) or "无"
        diversion = f"{item.get('diversion_risk_level') or 'low'}：{item.get('diversion_basis') or '非大类'}"
        lines.append(
            f"| {major} | {included} | {programs} | {item.get('major_match_label') or '待判定'} | "
            f"{diversion} | {item.get('major_match_explanation') or '待核验'} |"
        )
    if "机械" in str(profile.get("major") or ""):
        lines.append("- 机械方向读研价值通常体现在控制、车辆、新能源、机器人和高端装备细分；新专业要重点核对培养方案与师资。")


def _append_major_match_correction(lines: list[str], filtered: dict[str, Any], profile: dict[str, Any]) -> None:
    items = _unique_candidate_items(filtered, include_backup=True)
    material_count = sum("材料" in str(item.get("major_main") or item.get("major") or "") and item.get("major_match_type") == "core_match" for item in items)
    energy_count = sum("能源" in str(item.get("major_main") or item.get("major") or "") and item.get("major_match_type") == "core_match" for item in items)
    special_count = sum(item.get("major_match_type") == "special_program" for item in items)
    lines.extend([
        "", "## 专业匹配纠错说明",
        "- 匹配顺序：先识别主专业，再解析包含专业、培养方向和项目标签；括号中的能源/电力包装不能改变英语、管理等主专业属性。",
        f"- 当前识别：材料核心候选 {material_count} 个，能源核心候选 {energy_count} 个，特殊项目候选 {special_count} 个。",
        "- 材料类、能源动力类按核心方向处理；含目标专业的工科/理科试验班按核心大类处理，但必须单列大类分流风险。",
        "- 特殊项目候选不进入 A/B/C 主表，除非用户明确接受其主专业培养路径。",
    ])


def _append_postgrad_economics(lines: list[str], profile: dict[str, Any]) -> None:
    lines.extend([
        "", "## 读研经济账",
        "- 计算口径：读研总成本 = 本科四年成本 + 考研准备成本 + 研究生阶段成本 + 延迟就业机会成本。",
        "", "| 路径 | 主要收益 | 核心风险 | 当前动作 |",
        "|---|---|---|---|",
        "| 保研 | 路径确定性相对高 | 依赖学校、学院名额与前三年成绩 | 核对学院保研率和推免去向 |",
        "| 考研 | 可提升平台或转换细分方向 | 备考失败与机会成本 | 评估数学、英语和专业课基础 |",
        "| 本科就业 | 提前获得工作经验 | 学校平台、城市和实习资源影响大 | 大二前建立项目与实习计划 |",
        "| 跨考/转码 | 扩展岗位半径 | 额外学习成本高、竞争强 | 提前补数学、编程与项目 |",
        f"- 当前用户倾向：{profile.get('postgrad_intent') or '未填写'}；报告不把读研当作自动增值，必须核算失败风险和家庭现金流。",
    ])


def _append_postgrad_verification(lines: list[str], candidates: list[dict[str, Any]], profile: dict[str, Any]) -> None:
    if "保研" not in str(profile.get("goal") or ""):
        return
    lines.extend([
        "", "## 保研优先核验模块",
        "- 排序权重：学校层次 25% + 学院/专业推免率 25% + 学科实力 20% + 专业匹配度 15% + 城市与成本 10% + 大类分流风险 5%。",
        "- 无官方数据时统一标记“保研数据待核验”；学校名气不能替代学校、学院或专业推免率。",
        "", "| 学校｜专业 | 推免资格 | 学校/学院/专业推免率 | 推免去向 | 学科实力 | 大类分流影响 | 保研优先分 |",
        "|---|---|---|---|---|---|---:|",
    ])
    for item in candidates[:15]:
        school, major = _candidate_name(item)
        rates = " / ".join(str(item.get(key) or "保研数据待核验") for key in (
            "school_recommendation_rate", "college_recommendation_rate", "major_recommendation_rate",
        ))
        lines.append(
            f"| {school}｜{major} | {item.get('has_postgrad_recommendation_qualification') or '保研数据待核验'} | "
            f"{rates} | {item.get('recommendation_destination') or '保研数据待核验'} | "
            f"{item.get('discipline_strength') or '保研数据待核验'} | "
            f"{item.get('category_diversion_affects_postgrad') or '非大类候选'} | {item.get('postgrad_priority_score') or '—'} |"
        )


def _append_96_strategy(lines: list[str], profile: dict[str, Any], *, tier: str) -> None:
    if profile.get("province") != "重庆" or profile.get("batch") != "本科批":
        return
    lines.extend([
        "", "## 96 志愿填报策略层",
        "- 本报告先给核心候选，不等于完整 96 志愿表；正式填报必须按专业可接受性继续扩充并逐项核验。",
    ])
    if tier == "deep":
        lines.extend([
            "", "| 志愿区间 | 功能 | 数量参考 | 调整原则 |",
            "|---|---|---:|---|",
            "| 1–15 | 高质量冲刺 | 15 | 风险偏低者减少，愿意冲刺者增加 |",
            "| 16–45 | 主攻 | 30 | 只放专业、城市和成本均可接受的候选 |",
            "| 46–75 | 稳妥 | 30 | 强调位次安全边际与证据完整度 |",
            "| 76–96 | 底线 | 21 | 每个志愿都必须是家长能接受的结果 |",
            "- 上表是策略模板，不是固定公式；系统应随考生风险偏好、可接受专业数和当年计划变化调整。",
        ])


def _append_submission_checklist(lines: list[str], profile: dict[str, Any]) -> None:
    province = profile.get("province") or "本省"
    lines.extend([
        "", "## 提交前核验清单",
        f"1. 对照{province} 2026 年官方招生计划书确认学校、专业和专业代码。",
        "2. 确认每个专业当年仍招生，并核对计划数是否缩减。",
        "3. 逐项确认校区、学费、选科、体检、语种和单科要求。",
        "4. 删除证据完整度低于 60% 且无法补证的候选。",
        "5. 按冲刺—主攻—稳妥—底线重新排列完整志愿顺序。",
        "6. 家长逐项确认底线志愿的专业、城市和成本都能接受。",
    ])


def _candidate_detail(item: dict[str, Any]) -> str:
    school, major = _candidate_name(item)
    ratio = item.get("rank_gap_ratio")
    ratio_text = f"{float(ratio):+.1%}" if ratio is not None else "待核验"
    return (
        f"{school}｜{major}｜用户位次 {item.get('user_rank') or '待核验'}｜"
        f"历史位次 {item.get('rank') or '待核验'}｜位次差 {item.get('rank_gap') if item.get('rank_gap') is not None else '待核验'}｜"
        f"安全边际率 {ratio_text}｜专业关系 {item.get('major_match_label') or '待判定'}｜"
        f"证据完整度 {float(item.get('evidence_completeness') or 0):.0%}"
    )


def _append_candidate_pool(
    lines: list[str], selected: dict[str, list[dict[str, Any]]], filtered: dict[str, Any],
    profile: dict[str, Any], tier: str,
) -> None:
    total = sum(len(items) for items in selected.values())
    target = REPORT_BUCKET_TARGETS[tier]
    lines.extend([
        "", "## A/B/C 候选主表",
        f"- 当前输出 {total} 个核心候选；目标结构为 A {target['A']} / B {target['B']} / C {target['C']}。",
        "- 只有证据门槛、专业关系、地域与位次安全边际同时通过的候选才进入本表。",
        "", "| 档位 | 学校 | 专业 | 用户位次 | 历史位次 | 位次差 | 安全边际率 | 位次带 | 专业关系 | 城市分 | 证据完整度 | 状态 |",
        "|---|---|---|---:|---:|---:|---:|---|---|---:|---:|---|",
    ])
    for letter in ("A", "B", "C"):
        for item in selected[letter]:
            ratio = item.get("rank_gap_ratio")
            ratio_text = f"{float(ratio):+.1%}" if ratio is not None else "待核验"
            lines.append(
                f"| {letter} | {_candidate_name(item)[0]} | {_candidate_name(item)[1]} | "
                f"{profile.get('rank') or item.get('user_rank') or '—'} | {item.get('rank') or '—'} | "
                f"{item.get('rank_gap') if item.get('rank_gap') is not None else '—'} | {ratio_text} | "
                f"{item.get('rank_band_label') or '待核验'} | {item.get('major_match_label') or '待判定'} | "
                f"{item.get('city_score') or '—'} | {float(item.get('evidence_completeness') or 0):.0%} | 主推荐池 |"
            )
    if not total:
        lines.append("| — | 暂无 | 暂无候选通过主表门槛 | — | — | — | — | — | — | — | — | 待补证 |")

    pending = list(filtered.get("pending_verification") or [])
    lines.extend([
        "", "## 待核验池（不进入 A/B/C 主表）",
        "", "| 原分档 | 学校 | 专业 | 历史位次 | 安全边际率 | 专业关系 | 证据完整度 | 缺失字段 | 下一步动作 |",
        "|---|---|---|---:|---:|---|---:|---|---|",
    ])
    if not pending:
        lines.append("| — | 暂无 | — | — | — | — | — | — | — |")
    for item in pending[:30]:
        ratio = item.get("rank_gap_ratio")
        ratio_text = f"{float(ratio):+.1%}" if ratio is not None else "待核验"
        label = {"bao": "A候选", "wen": "B候选", "chong": "C候选"}.get(str(item.get("original_bucket")), "待核验")
        lines.append(
            f"| {label} | {_candidate_name(item)[0]} | {_candidate_name(item)[1]} | {item.get('rank') or '—'} | "
            f"{ratio_text} | {item.get('major_match_label') or '待判定'} | {float(item.get('evidence_completeness') or 0):.0%} | "
            f"{'、'.join(item.get('missing_fields') or []) or '可信来源不足'} | {item.get('next_verification_action') or '补齐官方字段'} |"
        )

    c_items = selected.get("C") or []
    if c_items:
        lines.extend(["", "### C 档冲刺解释"])
        for item in c_items:
            lines.extend([
                f"- {_candidate_name(item)[0]}｜{_candidate_name(item)[1]}：为什么有机会——历史位次仍在可比较区间；",
                f"  代价——{item.get('primary_risk') or '安全边际较小'}；后续承接——必须保留足量 B/A 档；",
                f"  冲突检查——专业{item.get('major_match_label') or '待判定'}，城市{item.get('city_cost_summary') or '待核验'}。",
            ])


def _append_candidate_evidence(lines: list[str], candidates: list[dict[str, Any]], focus_limit: int = 10) -> int:
    lines.extend(["", "## 重点候选证据链"])
    verified = 0
    for item in candidates[:15]:
        school, major = _candidate_name(item)
        sources = item.get("evidence") or []
        official = [source for source in sources if source.get("source_grade") in ("S", "A")]
        eligible = len(official) >= 2 and bool(item.get("can_enter_deep_report"))
        if eligible:
            verified += 1
            item["is_deep_focus"] = verified <= focus_limit
        lines.append(
            f"- {item.get('candidate_id') or '候选'}｜{school}｜{major}｜"
            f"S/A 来源 {len(official)} 条｜证据完整度 {float(item.get('evidence_completeness') or 0):.0%}｜"
            f"{'可进入深度重点' if eligible else '待核验'}。"
        )
        for source in sources[:3]:
            if source.get("source_grade") == "D":
                continue
            supported = source.get("supported_fields") or []
            if isinstance(supported, str):
                supported = [supported]
            lines.append(
                f"- [{source.get('source_grade')}] {source.get('evidence_type') or source.get('source_type') or '来源'}｜"
                f"{source.get('title') or '来源'}｜支持字段：{'、'.join(supported) or '待人工标注'}｜{source.get('url') or ''}"
            )
        if not official:
            lines.append("- 缺少官方招生计划、章程或学校专业来源，不进入深度重点分析。")
        elif len(official) < 2:
            lines.append("- 只有单一 S/A 级来源，尚未形成多源证据链，仍不进入深度重点分析。")
        elif not eligible:
            lines.append("- 已有多源官方/学校来源，但关键字段或证据完整度门槛未通过，仍不进入深度重点分析。")
    return verified


def _append_candidate_risk_matrix(lines: list[str], candidates: list[dict[str, Any]], profile: dict[str, Any]) -> None:
    lines.extend(["", "## 候选级风险矩阵"])
    if not candidates:
        lines.append("- 当前无主候选，无法形成候选级风险矩阵。")
        return
    for item in candidates:
        school, major = _candidate_name(item)
        raw_bucket = str(item.get("bucket") or item.get("original_bucket") or "待核验")
        bucket_label = {"bao": "A", "wen": "B", "chong": "C", "pending_verification": "待核验"}.get(raw_bucket, raw_bucket)
        plan_risk = item.get("plan_trend") or ("有当年计划数" if item.get("plan_count") else "缺 2026 计划数，无法判断缩招")
        campus_risk = item.get("campus") or "校区待核验，无法判断通勤和专业资源"
        postgrad_risk = "需核验学院保研率、升学去向与考研失败成本" if profile.get("postgrad_intent") else "非主线"
        intensity = "中高：需持续投入数学、专业课和项目实践" if any(
            word in major for word in ("计算机", "软件", "电气", "自动化", "机械", "医学", "建筑")
        ) else "待按培养方案核验"
        lines.extend([
            f"- {bucket_label}｜{school}｜{major}",
            f"  - V1 计划风险：{plan_risk}。",
            f"  - V3 校区风险：{campus_risk}。",
            f"  - V4 读研风险：{postgrad_risk}。",
            f"  - V6 学习强度：{intensity}。",
            f"  - 城市收益/成本：{item.get('city_benefit_summary') or '待核验'}；{item.get('city_cost_summary') or '待核验'}。",
            f"  - 最大风险：{item.get('primary_risk') or '待核验'}；是否阻断：{item.get('blocking_issue') or '待判定'}。",
            f"  - 下一步：{item.get('next_verification_action') or '补齐官方证据'}。",
        ])


def _calculate_report_scores(
    adi: dict[str, Any], profile: dict[str, Any], quality_stats: dict[str, Any], candidates: list[dict[str, Any]],
) -> dict[str, int]:
    dims = adi.get("dimensions") or {}
    values = [float(dims.get(key) or 3) for key in ("paths", "reach", "correct", "recover")]
    path_fit = round(sum(values) / (len(values) * 5) * 100)
    if int(profile.get("rank") or 999999) <= 5000:
        path_fit += 8
    if "保研" in str(profile.get("goal") or ""):
        path_fit += 5
    path_fit = max(0, min(100, path_fit))
    evidence_confidence = round(float(quality_stats.get("average_completeness") or 0) * 100)
    chain_ratio = sum(bool(item.get("evidence_chain_valid")) for item in candidates) / max(len(candidates), 1)
    candidate_ratio = min(float(quality_stats.get("total") or 0) / 30, 1.0)
    delivery = round(evidence_confidence * 0.55 + chain_ratio * 100 * 0.30 + candidate_ratio * 100 * 0.15)
    return {
        "path_fit_score": path_fit,
        "evidence_confidence_score": max(0, min(100, evidence_confidence)),
        "delivery_readiness_score": max(0, min(100, delivery)),
    }


def _append_path_fit(lines: list[str], adi: dict[str, Any], profile: dict[str, Any], scores: dict[str, int]) -> None:
    lines.extend(["", "## 路径适配评分"])
    dims = adi.get("dimensions") or {}
    values = [float(dims.get(key) or 3) for key in ("paths", "reach", "correct", "recover")]
    lines.extend([
        "- 计算公式：路径适配评分 = 路径宽度 25% + 可达性 25% + 纠偏能力 25% + 损失可控 25%；各维 1–5 分，换算为 100 分制。",
        f"- 路径适配分：{scores['path_fit_score']}/100；判断这个方向是否适合学生，不受当前证据数量直接压分。",
        f"- 证据可信分：{scores['evidence_confidence_score']}/100；判断当前证据是否足以支撑结论。",
        f"- 交付就绪分：{scores['delivery_readiness_score']}/100；判断候选数量、关键字段和证据链是否达到交付条件。",
        f"- 维度明细：路径宽度 {values[0]}，可达性 {values[1]}，纠偏能力 {values[2]}，损失可控 {values[3]}。",
        f"- 目标方向：{adi.get('name') or adi.get('major') or profile.get('major') or '待填写'}；当前瓶颈：{adi.get('bottleneck') or '待核验'}。",
        f"- 使用边界：该评分来自规则维度，用于暴露路径风险，不替代录取数据和就业事实。{adi.get('risk') or ''}",
    ])
    if scores["evidence_confidence_score"] < 60 or scores["delivery_readiness_score"] < 60:
        lines.append("- 交付判断：方向可讨论，但证据不足，禁止交付。")


def _append_deep_increment(
    lines: list[str], candidates: list[dict[str, Any]], verified_count: int,
) -> bool:
    lines.extend([
        "", "## 生活条件补充：宿舍与校内设施（本地数据库）",
        "- 本模块不参与主分档，除非存在明确且不可接受的生活条件风险。",
    ])
    for candidate in candidates[:10]:
        school, major = _candidate_name(candidate)
        living = candidate.get("local_living_profile") or {}
        variants = living.get("variants") or []
        if not variants:
            lines.append(f"- {school}｜{major}：本地宿舍资料库暂未收录；系统不会为宿舍信息自动联网搜索。")
            continue
        for item in variants:
            record_label = "｜".join(
                value for value in (item.get("batch_level"), item.get("gradient")) if value
            ) or "表格记录"
            facilities = item.get("campus_facilities") or "未填写"
            lines.append(
                f"- {school}｜{major}｜{record_label}｜宿舍：{item.get('dorm_condition') or '未填写'}｜"
                f"校内设施：{facilities}｜来源：本地导入表格第 {item.get('source_row_start')}–{item.get('source_row_end')} 行。"
            )
    lines.append("- 使用边界：以上内容保留来源表格原始描述；宿舍楼、校区分配和收费可能调整，入学当年以学校通知为准。")

    complete = verified_count >= 10
    if not complete:
        sa_candidate_count = sum(any(source.get("source_grade") in ("S", "A") for source in candidate.get("evidence") or []) for candidate in candidates)
        reasons = []
        for candidate in candidates:
            if not candidate.get("evidence_chain_valid") and candidate.get("invalid_evidence_reason"):
                reasons.extend(str(candidate["invalid_evidence_reason"]).split("；"))
        lines.extend([
            "", "## 深度核验未完成",
            f"- 当前有 S/A 来源的候选数量：{sa_candidate_count} 个。",
            f"- 当前满足“关键字段完整 + 专业匹配正确 + 官方计划证据 + 学校专业证据 + 保研/升学/就业证据”的深度候选数量：{verified_count} 个。",
            f"- 未达标原因：{'；'.join(dict.fromkeys(reasons)) if reasons else '缺招生计划/缺专业页面/缺保研数据/字段未结构化'}。",
            "- 有 S/A 来源不等于证据链达标；重复 URL 与字段支持错误均不计入有效证据。",
            "- 未达门槛时，不输出转专业、就业、薪资或体制内比例的事实结论；宿舍和校内设施仍使用本地资料库。",
            "- 请先对重点候选执行候选级联网核验；联网查询不再包含宿舍条件。",
        ])
        return False
    lines.extend(["", "## 深度版增量核验"])
    categories = (
        ("校区位置", ("校区",)),
        ("转专业办法", ("转专业",)),
        ("就业去向", ("就业", "就业质量")),
        ("薪资区间", ("薪资", "薪酬")),
        ("体制内去向", ("机关", "事业单位", "国企", "体制内")),
    )
    for label, keywords in categories:
        matched = []
        for candidate in candidates:
            for source in candidate.get("evidence") or []:
                text = f"{source.get('title') or ''} {source.get('excerpt') or ''}"
                if source.get("source_grade") in ("S", "A") and any(word in text for word in keywords):
                    matched.append(source)
        lines.append(f"- {label}：")
        if not matched:
            lines.append("- 待核验：当前证据链没有满足该口径的 S/A 级来源，不写数值结论。")
        else:
            for source in matched[:4]:
                lines.append(f"- [{source.get('source_grade')}] {source.get('title')}：{source.get('url')}")
    return True


def _write_report_audit(
    db_path: str, *, review: dict[str, Any], tier: str, delivery_status: str,
    candidate_count: int, main_pool_count: int, pending_count: int,
    deep_verified_count: int, average_completeness: float,
) -> None:
    if not db_path:
        return
    conn = None
    try:
        conn = sqlite3.connect(db_path)
        conn.execute(
            """
            INSERT INTO report_audit_log (
                case_id, report_tier, delivery_status, candidate_count,
                main_pool_count, pending_count, deep_verified_count,
                average_completeness, review_json, created_at
            ) VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
                review.get("case_id") or "", tier, delivery_status, candidate_count,
                main_pool_count, pending_count, deep_verified_count, average_completeness,
                json.dumps(review, ensure_ascii=False), datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ),
        )
        conn.commit()
    except sqlite3.Error:
        pass
    finally:
        if conn is not None:
            conn.close()


def build_report(payload: dict[str, Any]) -> dict[str, Any]:
    """Build evidence-gated V0.3 reports that can judge whether they are deliverable."""
    profile = payload.get("profile") or {}
    recommendations = payload.get("recommendations") or {}
    adi = payload.get("adi") or payload.get("adi_assessment") or {}
    db_path = str(payload.get("_db_path") or "")
    requested_tier = str(payload.get("report_tier") or "basic").lower()
    tier = requested_tier if requested_tier in ("basic", "deep") else "basic"
    policy = _policy_for_report(profile, db_path)
    filtered = _enrich_report_candidates(recommendations, profile, db_path)
    selected, flat_candidates = _select_report_candidates(filtered, tier)
    report_pending = _select_report_pending(filtered, selected, tier)
    report_filtered = {
        **filtered,
        "bao": selected["A"],
        "wen": selected["B"],
        "chong": selected["C"],
        "pending_verification": report_pending,
    }
    all_candidates = _unique_candidate_items(filtered)
    focus_candidates = list(filtered.get("focus_candidates") or [])[:15]
    evidence_count = sum(len(item.get("evidence") or []) for item in all_candidates)
    if db_path:
        mark_evidence_used(
            db_path,
            (
                source.get("id") for item in all_candidates for source in item.get("evidence") or []
                if source.get("entity_type") == "candidate" and source.get("source_grade") != "D"
            ),
        )

    lines = [
        f"# {APP_NAME}｜{'基础版' if tier == 'basic' else '深度版'}报告",
        "", f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"服务档位：{'基础版 39–99 元' if tier == 'basic' else '深度版 199–399 元'}。",
        (
            "档位边界：基础版输出 13 个以内的核心短名单、七项风险与提交核验清单；不展开候选级多源证据链、宿舍、转专业、就业和保研去向核验。"
            if tier == "basic" else
            "档位边界：深度版扩展至 40 个以内候选，并逐候选展示证据链、专业大类分流、保研/升学、宿舍、转专业与就业等增量核验。"
        ),
        "交付原则：候选先过硬约束、专业关系、城市收益、位次边际和证据完整度，再决定能否进入主表。",
        "", "## 考生画像",
    ]
    for key, label in PROFILE_LABELS.items():
        if profile.get("province") == "重庆" and profile.get("batch") == "本科批" and key == "accept_adjustment":
            continue
        value = profile.get(key)
        if value not in (None, ""):
            if key == "budget_level":
                value = BUDGET_LABELS.get(str(value), value)
            lines.append(f"- {label}：{value}")
    lines.extend([
        "- 办学性质边界："
        f"{'优先公办；' if str(profile.get('accept_private') or '') == '不接受' else ''}"
        f"{'不接受中外合作；' if str(profile.get('accept_cooperative') or '') == '不接受' else ''}"
        f"预算口径为 {BUDGET_LABELS.get(str(profile.get('budget_level') or ''), '待补充')}。",
    ])

    _append_policy_rule(lines, policy, profile)
    if tier == "deep":
        _append_evidence_grade_guide(lines)
    quality_stats = _append_candidate_quality(lines, report_filtered)
    _append_exclusion_list(lines, filtered, limit=10 if tier == "basic" else 30)

    verified_count = 0
    if tier == "deep":
        verified_count = _append_candidate_evidence(lines, focus_candidates)
    else:
        verified_count = sum(bool(item.get("can_enter_deep_report")) for item in focus_candidates)

    _append_major_match_correction(lines, report_filtered, profile)
    _append_candidate_pool(lines, selected, report_filtered, profile, tier)
    if tier == "deep":
        _append_major_path_explanation(lines, report_filtered, profile)

    core_risks = _core_risks(
        profile, recommendations, adi,
        payload.get("major_trend") or {}, payload.get("campus_insight") or {},
    )
    _append_risk_section(lines, "七项基础风险扫描", core_risks)
    risk_limit = 3 if tier == "basic" else 10
    risk_candidates = (focus_candidates[:risk_limit] or (flat_candidates + list(filtered.get("pending_verification") or []))[:risk_limit])
    _append_candidate_risk_matrix(lines, risk_candidates, profile)
    report_scores = _calculate_report_scores(adi, profile, quality_stats, all_candidates)
    _append_path_fit(lines, adi, profile, report_scores)
    if tier == "deep":
        _append_postgrad_verification(lines, focus_candidates or all_candidates, profile)

    deep_complete = True
    if tier == "deep":
        deep_complete = _append_deep_increment(lines, focus_candidates, verified_count)
    if tier == "deep" and profile.get("postgrad_intent"):
        _append_postgrad_economics(lines, profile)
    _append_96_strategy(lines, profile, tier=tier)

    lines.extend(["", "## 最坏情况推演"])
    if profile.get("province") == "重庆" and profile.get("batch") == "本科批":
        lines.extend([
            "- 未投到目标志愿：检查后续 B/A 档是否仍有足量同方向专业承接。",
            "- 目标专业计划变化：若 2026 计划比 2025 减少 30% 以上，原分档至少下调一级。",
            "- 小计划波动：计划数仅 1–2 人时，历史位次参考价值显著下降。",
            "- 专业学习不适配：提前核对课程、转专业办法、辅修和跨专业深造出口。",
        ])
    else:
        lines.extend([
            "- 未投到目标志愿：检查后续主攻与底线候选的数量和梯度。",
            "- 投档规则变化：按本省当年文件重新核验专业、志愿单位和退档条件。",
            "- 专业学习不适配：提前核对课程、转专业办法、辅修和跨专业深造出口。",
        ])
    lines.extend([
        "- 行业周期变化：用通用技能、实习与相邻岗位维持转向能力。",
        "- 家庭成本超预期：重新计算学费、住宿、交通、设备、考研与考证成本。",
    ])
    _append_submission_checklist(lines, profile)
    if tier == "deep":
        _append_long_major_appendix(lines, all_candidates)
    lines.extend([
        "", "## 使用声明",
        "- 基础版只可进入初步复核，不能直接照表填报。",
        "- AI 只辅助整理规则、数据与证据；最终志愿顺序由考生和家长审核确认。",
        "- 历史位次不能替代当年招生计划；所有来源都要核对年份、对象和统计口径。",
        f"- {DISCLAIMER}",
    ])

    review_candidates = list(flat_candidates) + report_pending + list(filtered.get("excluded") or []) + list(filtered.get("backup") or [])
    review = ReportReviewChecklist(db_path or None).review(
        "\n".join(lines), profile, review_candidates, tier=tier,
        evidence_count=evidence_count, deep_verified_count=verified_count,
        total_candidate_count=quality_stats["total"],
        average_completeness=quality_stats["average_completeness"],
    )
    if tier == "deep" and not deep_complete:
        review["deliverable"] = False

    if review["deliverable"]:
        status = "可初步复核，尚不可直接填报" if tier == "basic" else "可交付参考，提交前仍需官方核验"
    else:
        status = "禁止交付"
    lines.insert(5, f"审核状态：{status}。")
    delivery_status = "ready" if review["deliverable"] else "blocked"
    _write_report_audit(
        db_path, review=review, tier=tier, delivery_status=delivery_status,
        candidate_count=quality_stats["total"], main_pool_count=quality_stats["main_count"],
        pending_count=quality_stats["pending_count"], deep_verified_count=verified_count,
        average_completeness=quality_stats["average_completeness"],
    )
    return {
        "report": "\n".join(lines), "report_tier": tier,
        "delivery_status": delivery_status, "review_status_label": status,
        "deep_verification_complete": deep_complete if tier == "deep" else None,
        "candidate_count": quality_stats["total"], "main_candidate_count": quality_stats["main_count"],
        "pending_candidate_count": quality_stats["pending_count"],
        "selected_candidates": selected,
        "pending_candidates": report_pending,
        "focus_candidates": focus_candidates,
        "excluded_candidates": filtered.get("excluded") or [],
        "backup_candidates": filtered.get("backup") or [],
        "evidence_count": evidence_count, "deep_verified_count": verified_count,
        **report_scores,
        "candidate_quality": quality_stats, "risk_scan": core_risks, "review": review,
        "created_at": int(time.time()),
        "source_registry": {"policy": policy, "evidence_count": evidence_count},
    }
