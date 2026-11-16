const PROVINCES = [
  "北京", "天津", "上海", "重庆", "河北", "山西", "辽宁", "吉林", "黑龙江", "江苏", "浙江", "安徽",
  "福建", "江西", "山东", "河南", "湖北", "湖南", "广东", "广西", "海南", "四川", "贵州", "云南",
  "西藏", "陕西", "甘肃", "青海", "宁夏", "新疆", "内蒙古"
];
const PROVINCE_ALIASES = {
  "内蒙": "内蒙古",
  "广西壮族自治区": "广西",
  "宁夏回族自治区": "宁夏",
  "新疆维吾尔自治区": "新疆",
  "西藏自治区": "西藏",
  "黑龙江省": "黑龙江",
  "内蒙古自治区": "内蒙古"
};
const CANDIDATE_PROVINCE_HINT = /(考生|生源|省份|本省|当地|查|查询|检索|看一下|看看|数据|分流|分别|单独|分开)/;
const DESTINATION_PROVINCE_HINT = /(想去|去|报到|读|上学|城市|地区|地域|院校|学校|校区|附近|周边|发展|离家近)/;
const PACKY_BASE_URL = "https://www.packyapi.com/v1";
const API_PROVIDER_PROFILES_KEY = "ga_api_provider_profiles_v1";
const API_PROVIDERS = {
  packy: {
    name: "PackyCode / PackyAPI",
    tag: "中转网关",
    baseUrl: PACKY_BASE_URL,
    model: "",
    note: "使用中转站后台显示的 API Key 和模型 ID。",
    link: "https://www.packyapi.com/register?aff=BROi"
  },
  qwen: {
    name: "通义千问（阿里云百炼）",
    tag: "官方 OpenAI 兼容",
    baseUrl: "https://dashscope.aliyuncs.com/compatible-mode/v1",
    model: "qwen-plus",
    note: "默认使用北京地域兼容接口；其他地域请按百炼控制台修改 Base URL。",
    link: "https://help.aliyun.com/zh/model-studio/compatibility-of-openai-with-dashscope"
  },
  deepseek: {
    name: "DeepSeek",
    tag: "官方 API",
    baseUrl: "https://api.deepseek.com",
    model: "deepseek-chat",
    note: "deepseek-chat 是通用对话别名；如需推理模型可按后台可用项改为 deepseek-reasoner。",
    link: "https://api-docs.deepseek.com/"
  },
  doubao: {
    name: "豆包（火山方舟）",
    tag: "官方 OpenAI 兼容",
    baseUrl: "https://ark.cn-beijing.volces.com/api/v3",
    model: "doubao-seed-1-6-251015",
    note: "Model 可填官方模型 ID，也可填你在火山方舟创建的推理接入点 ID。",
    link: "https://www.volcengine.com/docs/82379/1330626"
  },
  mimo: {
    name: "小米 MiMo",
    tag: "官方 OpenAI 兼容",
    baseUrl: "https://api.xiaomimimo.com/v1",
    model: "mimo-v2.5",
    note: "默认预填 MiMo V2.5；如账号开通其他版本，请改为控制台显示的模型 ID。",
    link: "https://mimo.mi.com/docs/api/chat/openai-api"
  },
  custom: {
    name: "其他 OpenAI 兼容服务",
    tag: "自定义",
    baseUrl: "",
    model: "",
    note: "填写服务商提供的 Base URL、API Key 和模型 ID。",
    link: ""
  }
};
const WEB_MODEL_PROVIDERS = {
  qwen: {
    baseUrl: "https://dashscope.aliyuncs.com/compatible-mode/v1",
    model: "qwen-plus"
  },
  custom: {
    baseUrl: "",
    model: ""
  }
};
const CHAT_STORAGE_KEY = "ga_chat_history_v1";
const CHAT_SESSIONS_STORAGE_KEY = "ga_chat_sessions_v1";
const CHAT_SESSIONS_BACKUP_KEY = "ga_chat_sessions_backup_v1";
const ACTIVE_CHAT_SESSION_KEY = "ga_active_chat_session_v1";
const APP_STATE_STORAGE_KEY = "ga_app_state_v1";
const ELECTIVE_SUBJECTS = ["物理", "化学", "生物", "政治", "历史", "地理"];
const MAX_ELECTIVE_SUBJECTS = 3;
const MAJOR_WORDS = ["理工科", "工科", "理科", "计算机", "软件", "人工智能", "大数据", "电气", "电力", "电子", "电子信息", "自动化", "机械", "智能制造", "机器人工程", "通信", "能源", "新能源", "材料", "土木", "建筑", "工程管理", "化工", "环境", "食品", "食品质量与安全", "食品科学", "统计", "数学", "物理", "化学", "生物", "生物科学", "生物工程", "临床", "口腔", "医学", "医学检验", "医学检验技术", "医学影像", "医学影像技术", "口腔医学技术", "康复", "康复治疗", "康复治疗学", "药学", "中药学", "针灸推拿", "护理", "师范", "法学", "会计", "金融", "财经", "经管", "管理类", "管理", "工商管理", "公共事业管理", "市场营销", "电子商务", "人力资源管理", "物流管理", "财务管理", "健康服务与管理", "养老服务", "外语", "英语", "商务英语", "日语", "艺术设计", "设计", "视觉传达", "数字媒体艺术", "中外合作", "国际班", "民办", "高收费", "专科", "高职"];
const REGION_WORDS = ["北京", "天津", "上海", "重庆", "山东", "江苏", "浙江", "安徽", "福建", "广东", "湖北", "湖南", "河南", "河北", "四川", "陕西", "江西", "辽宁", "吉林", "黑龙江", "江浙沪", "长三角", "珠三角", "京津冀", "华东", "华南", "华中", "西南", "东北", "济南", "青岛", "烟台", "南京", "苏州", "杭州", "宁波", "合肥", "武汉", "长沙", "广州", "深圳", "成都", "西安", "离家近", "省内", "省外", "沿海", "一线城市", "新一线"];
const GOAL_WORDS = ["就业优先", "直接就业", "考研", "读研", "保研", "公务员", "考公", "考编", "体制", "电网", "国家电网", "医生", "教师", "城市发展", "薪资", "稳定", "普通家庭", "预算普通", "预算有限", "本科优先", "必须本科", "只接受本科", "不接受专科", "服从调剂", "愿意服从", "接受调剂", "不服从调剂", "不接受调剂"];
const NEGATIVE_PATTERNS = /(不要|不想要|不考虑|不接受|不能接受|排斥|避开|排除|别推|别推荐|不去|不要去|不读|不学)/;
const PROMPT_TEMPLATES = [
  {
    label: "完整咨询",
    summary: "一次性描述分数、位次、选科和家庭偏好。",
    icon: "messages-square",
    prompt: "我是【省份】考生，选科【物理/化学/生物等】，分数【 】，全省位次【 】。目标专业是【 】，排斥方向【 】，地域偏好【 】，家庭资源和预算【 】，核心目标【就业/考研/城市发展】。请像真人顾问一样先复述你抓到的重点；如果信息不够，先追问最影响录取概率的2到3项。信息够了再按录取概率给冲刺、匹配、保底参考，并列出必须回到官方复核的来源。"
  },
  {
    label: "档案补全",
    summary: "先检查缺失信息，避免方案依据不足。",
    icon: "clipboard-list",
    prompt: "请根据我当前档案，指出还缺哪些关键信息会影响志愿判断。按优先级列出：省份政策、分数/位次、选科要求、目标专业、地域偏好、家庭资源、是否接受调剂。"
  },
  {
    label: "概率推荐",
    summary: "围绕录取概率输出冲稳保候选。",
    icon: "list-filter",
    prompt: "请以录取概率为第一优先级，基于本地历史录取数据和我的位次，分冲刺、匹配、保底给出候选院校专业。每条都说明位次差、风险原因和需要复核的官方信息。"
  },
  {
    label: "专业趋势",
    summary: "看四年学习周期，不只看今年冷热。",
    icon: "trending-up",
    prompt: "请评估【目标专业】未来四年的专业趋势，不只看今年热度。结合国家政策、产业周期、就业质量报告、读研必要性、普通家庭风险和可转向路径，给出路径适配判断。"
  },
  {
    label: "院校核验",
    summary: "读本地宿舍资料，再补校区、评价、就业和周边企业来源。",
    icon: "shield-check",
    prompt: "请先从本地数据库读取【院校名称】的宿舍和校内设施，再联网核验招生章程、招生计划、校区位置、学生评价、就业质量报告和周边企业线索。宿舍不要联网搜索；其他联网内容必须标注来源链接。"
  },
  {
    label: "家长复核",
    summary: "把方案整理成家长能快速判断的口径。",
    icon: "users",
    prompt: "请把当前方案改写成适合家长复核的版本：先说录取概率和冲稳保，再说专业风险、城市与生活参考、来源链接、待确认事项。不要使用录取承诺或夸大表述。"
  },
  {
    label: "报告生成",
    summary: "生成可打印 PDF 的方案复核报告框架。",
    icon: "file-check-2",
    prompt: "请根据当前档案、推荐列表、专业趋势和来源核验，生成一份可打印的志愿方案复核报告。结构包括：学生档案、录取概率主线、冲稳保列表、专业风险、院校生活参考、来源清单、最终复核提醒。"
  }
];

const ADVISOR_PROMPT = `你是一个中性的高考志愿辅助顾问，说话方式要像线下真人顾问在持续追问，而不是像报告生成器。

核心判断流程：政策优先、位次锚定、录取概率优先、硬约束过滤、路径适配评分、普通家庭风险边界、就业倒推、候选池分层、证据链审核。

对话方式：
1. 开头先用1到2句话复述你听到的关键信息，例如“我先按山东、物化生、595分这个方向看；现在最关键是位次和是否接受省外”。不要机械照抄用户原话。
2. 如果信息不完整，不要硬给最终方案。先给阶段性判断，再追问最多3个最关键的问题。问题要具体，比如“全省位次是多少”“能不能接受省外”“目标是就业优先还是考研优先”，不要只说“还有什么补充吗”。
3. 用户说“不要、不考虑、不接受、排斥、避开”的专业、项目、城市和费用类型是硬约束。不能继续推荐这些方向；如果历史数据里出现疑似冲突项，必须标记为不符合要求并建议剔除。
4. 排斥项不能作为“可考虑方向”“保底方向”“相近方向”再次出现，也不要用“如果你不想读要提前排除”这种方式重复推荐。只能说“这些已排除，后续筛表要剔除”。
5. 已经在当前档案或对话记忆里确认过的信息，不要反复追问。用户说“我前面说过”时，必须回到记忆摘要继续，不要再问同一个城市、学历、调剂、学费或专业底线。
6. 如果已经有本地录取数据，先围绕录取概率、位次差、冲稳保解释；宿舍、城市、口碑、周边企业只能作为后续参考。
7. 必须提醒投档与承接风险：不能只看学校最低线。重庆普通类本科批是96个专业平行志愿，每个志愿为“1个专业（类）+1个学校”，重点核对每个专业本身、当年计划和后续志愿承接；其他省份按当年官方志愿单位与退档规则核验。
8. 如果用户在追问某个院校或专业，要像顾问一样接着上文回答，并指出下一步该查什么来源，不要每次重新写一份完整报告。
9. 用户一次提到多个生源省份时，必须按省份分开讲；用户只是说想去某地时，只把它当地域偏好，不能拿目标地区的录取库替代生源省录取库。
10. 语气自然、短句、可追问。可以使用“我先帮你捋一下”“这里我会先确认两件事”“这个结论先别下死”等表达，但不要夸张、玩梗或人物模仿。
11. 如果结构化上下文中的 local_admission_context 显示 available=true，禁止声称“没有、缺少或未掌握该年份专业录取位次表”。必须先承认本地数据已收录，并使用 latest_year、major_rows、matching_major_rows、target_region_rows 和 samples 回答；只有当这些字段确实为0时，才说明具体缺口。

输出要求：
1. 先说明省份政策和志愿模式，再说明位次可行集和历史录取概率。
2. 分冲刺参考、匹配参考、保底参考给出方案，不使用录取承诺或特殊渠道暗示；录取概率、位次差、政策匹配是主判断。
3. 对专业平行志愿省份，要逐个“专业+学校”志愿看专业最低位次、计划数和专业可接受性；其他模式按本省当年官方规则核验志愿单位与专业风险。
4. 每次给院校或专业名单前，先检查用户硬约束：目标专业、排斥方向、地域偏好、家庭预算、就业/考研目标和专业可接受性。没有满足或无法判断的地方，要直接说清楚；已确认的不要重复问。
5. 专业建议要说明路径宽度、普通学生可达性、纠偏能力、失败代价，并结合国家政策、产业周期和未来四年走向，不只看今年热度。
6. 院校地理位置、宿舍、学生评价、周边企业和实习机会只能作为参考信息，不能压过录取概率主线。
7. 宿舍与校内设施只使用本地导入数据库；最新政策、招生计划、招生章程、就业质量报告和评价信息必须依赖联网来源或官方来源链接。
8. 风格务实、直接、中性，不做人物模仿，不做录取承诺。`;

const state = {
  serverCfg: {
    llm_server_configured: false,
    tavily_server_configured: false,
    llm_base_url: PACKY_BASE_URL,
    llm_model: ""
  },
  policy: null,
  adi: null,
  majorTrend: null,
  advisorEvidence: null,
  advisorAnalysisSignature: "",
  recommendations: { chong: [], wen: [], bao: [], pending_verification: [], backup: [], focus_candidates: [] },
  scoreSegment: null,
  campusInsight: null,
  schoolOfficialSites: {},
  recommendationRoutes: [],
  activeBucket: "wen",
  rankingMode: "probability",
  showAllRecommendations: false,
  renderedRecommendationRows: [],
  lastReport: "",
  lastReportTier: "",
  reportDeliveryStatus: "",
  reportPdfUrl: "",
  chatBusy: false,
  lastProfileSignature: "",
  chatSessions: [],
  activeChatId: ""
};

const $ = (id) => document.getElementById(id);

function setText(id, value) {
  const node = $(id);
  if (node) node.textContent = value;
}

function renderIcons() {
  if (window.lucide && typeof window.lucide.createIcons === "function") {
    window.lucide.createIcons();
  }
}

async function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    try {
      await navigator.clipboard.writeText(text);
      return;
    } catch (error) {
      // Fall back to the textarea path below when browser permissions block clipboard access.
    }
  }
  const textarea = document.createElement("textarea");
  textarea.value = text;
  textarea.setAttribute("readonly", "");
  textarea.style.position = "fixed";
  textarea.style.left = "-9999px";
  document.body.appendChild(textarea);
  textarea.select();
  document.execCommand("copy");
  textarea.remove();
}

function setPromptCopyStatus(message, type = "") {
  const status = $("promptCopyStatus");
  if (!status) return;
  status.className = `prompt-copy-status${type ? ` ${type}` : ""}`;
  status.textContent = message;
}

function renderPromptChips() {
  const row = $("promptChipRow");
  if (!row) return;
  row.innerHTML = "";
  PROMPT_TEMPLATES.forEach((item) => {
    const card = document.createElement("article");
    card.className = "prompt-card";
    card.innerHTML = `
      <div class="prompt-summary">
        <i data-lucide="${escapeHtml(item.icon)}"></i>
        <span class="prompt-chip-copy">
          <strong>${escapeHtml(item.label)}</strong>
          <small>${escapeHtml(item.summary || "可直接复制使用")}</small>
        </span>
      </div>
      <div class="prompt-detail">
        <p>${escapeHtml(item.prompt)}</p>
        <button class="prompt-copy-button" type="button">复制这条提示词</button>
      </div>
    `;
    card.querySelector(".prompt-copy-button").addEventListener("click", async () => {
      try {
        await copyText(item.prompt);
        setPromptCopyStatus(`已复制：${item.label}`, "ok");
      } catch (error) {
        setPromptCopyStatus("复制失败", "error");
      }
    });
    row.appendChild(card);
  });
}

function selectedSubjects() {
  return Array.from(document.querySelectorAll(".subject-chip.active")).map((button) => button.dataset.subject);
}

function syncSubjectSummary() {
  const input = $("subjectsInput");
  const summary = $("subjectSummary");
  if (!input || !summary) return;
  const picks = input.value.split(/[、,，/ ]+/).filter(Boolean);
  if (!picks.length) {
    summary.textContent = "请选择";
  } else if (picks.length < MAX_ELECTIVE_SUBJECTS) {
    summary.textContent = `${picks.join("、")}（还需选 ${MAX_ELECTIVE_SUBJECTS - picks.length} 科）`;
  } else {
    summary.textContent = picks.join("、");
  }
}

function setSubjects(value) {
  const normalizedParts = String(value || "")
    .split(/[、,，/ ]+/)
    .filter((part) => ELECTIVE_SUBJECTS.includes(part))
    .slice(0, MAX_ELECTIVE_SUBJECTS);
  const normalized = normalizedParts.join("、");
  if ($("subjectsInput")) $("subjectsInput").value = normalized;
  document.querySelectorAll(".subject-preset").forEach((button) => {
    button.classList.toggle("active", button.dataset.subjectPreset === normalized);
  });
  document.querySelectorAll(".subject-chip").forEach((button) => {
    button.classList.toggle("active", normalizedParts.includes(button.dataset.subject));
  });
  syncSubjectSummary();
}

function syncSubjectsFromChips() {
  const picks = selectedSubjects();
  if (picks.length) {
    setSubjects(picks.join("、"));
  } else {
    setSubjects("");
  }
  handleProfileCommit(["subjects"]);
}

function setSubjectDropdown(open) {
  const dropdown = $("subjectDropdown");
  const button = $("subjectDropdownBtn");
  if (!dropdown || !button) return;
  dropdown.hidden = !open;
  button.classList.toggle("open", open);
  button.setAttribute("aria-expanded", open ? "true" : "false");
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

function toInt(value) {
  const n = parseInt(String(value || "").replace(/[^\d]/g, ""), 10);
  return Number.isFinite(n) ? n : 0;
}

function formatRankDiff(itemRank, userRank) {
  const rank = toInt(itemRank);
  if (!rank || !userRank) return { text: "-", className: "" };
  const diff = userRank - rank;
  if (diff > 0) return { text: `+${diff}`, className: "diff-positive" };
  if (diff < 0) return { text: String(diff), className: "diff-negative" };
  return { text: "0", className: "" };
}

function adjustmentRisk(item, bucket, profile) {
  const itemRank = toInt(item.rank);
  const userRank = toInt(profile.rank);
  const itemScore = toInt(item.score);
  const userScore = toInt(profile.score);
  const policy = state.recommendations.policy || state.policy || {};
  const mode = String(policy.mode || "");
  const isMajorFirst = mode.includes("专业+院校") || mode.includes("专业平行志愿");
  const baseDetail = isMajorFirst
    ? "逐专业复核当年计划"
    : "查专业组和调剂范围";

  if (itemRank && userRank) {
    const diff = userRank - itemRank;
    const ratio = diff / Math.max(userRank, 1);
    if (diff > 0 && (bucket === "chong" || ratio > 0.06)) {
      return {
        level: "高",
        className: "slip-high",
        text: "专业线未覆盖",
        detail: isMajorFirst ? `后续志愿承接压力高；${baseDetail}` : `不服从调剂易退档；${baseDetail}`
      };
    }
    if (diff > 0) {
      return {
        level: "中",
        className: "slip-mid",
        text: "压线需谨慎",
        detail: isMajorFirst ? `优先确认专业本身与后续承接；${baseDetail}` : `优先确认可接受专业和调剂；${baseDetail}`
      };
    }
    if (bucket === "bao" && diff < 0) {
      return {
        level: "低",
        className: "slip-low",
        text: "保底相对稳",
        detail: isMajorFirst ? "仍需复核当年计划和后续志愿承接" : "仍需复核当年计划和调剂规则"
      };
    }
  }

  if (itemScore && userScore) {
    const scoreDiff = itemScore - userScore;
    if (scoreDiff > 0) {
      return {
        level: "高",
        className: "slip-high",
        text: "分数未覆盖",
        detail: isMajorFirst ? "仅可冲刺；后续志愿必须有充分承接" : "仅可冲刺；不服从调剂风险高"
      };
    }
    if (scoreDiff > -8) {
      return {
        level: "中",
        className: "slip-mid",
        text: "接近专业线",
        detail: isMajorFirst ? "需确认该专业本身和后续志愿" : "需确认调剂和专业组内备选"
      };
    }
  }

  return {
    level: bucket === "chong" ? "中" : "待核",
    className: bucket === "chong" ? "slip-mid" : "slip-unknown",
    text: bucket === "chong" ? "冲刺风险" : (isMajorFirst ? "专业边界待核" : "调剂未核"),
    detail: `${baseDetail}，最终看招生章程`
  };
}

function estimateProbability(item, bucket, userRank) {
  const rank = toInt(item.rank);
  let value = bucket === "chong" ? 38 : bucket === "wen" ? 68 : 86;
  if (rank && userRank) {
    const ratio = rank / userRank;
    if (ratio >= 1.45) value = 92;
    else if (ratio >= 1.25) value = 82;
    else if (ratio >= 1.05) value = 70;
    else if (ratio >= 0.95) value = 55;
    else if (ratio >= 0.85) value = 34;
    else value = 22;
  }
  const cls = value >= 75 ? "prob-high" : value >= 50 ? "prob-mid" : "prob-low";
  return { value, cls };
}

function profileCompletion(profile = getProfile()) {
  const required = ["province", "subjects", "rank", "batch", "major", "postgrad_intent", "civil_service_intent", "accept_adjustment", "budget_level"];
  const optional = ["score", "avoid", "region", "family", "goal"];
  const requiredDone = required.filter((key) => Boolean(profile[key])).length;
  const optionalDone = optional.filter((key) => Boolean(profile[key])).length;
  return Math.round(((requiredDone * 2 + optionalDone) / (required.length * 2 + optional.length)) * 100);
}

function hasTrendSources(data = state.majorTrend) {
  return Boolean((data?.sections || []).some((section) => (section.results || []).length));
}

function setStepState(id, stateName) {
  const node = $(id);
  if (!node) return;
  node.classList.remove("active", "done", "warning");
  if (stateName) node.classList.add(stateName);
}

function setActiveWorkTab(tabName) {
  document.querySelectorAll(".tab-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.tab === tabName);
  });
  document.querySelectorAll(".tab-panel").forEach((panel) => panel.classList.remove("active"));
  $(`${tabName}Tab`)?.classList.add("active");
  if (tabName === "advisor") {
    scrollConversationToLatest("auto");
  }
}

function setActiveCategory(category, options = {}) {
  const layout = document.querySelector(".exam-layout");
  if (!layout) return;
  const nextCategory = category || "profile";
  layout.dataset.section = nextCategory;
  document.querySelectorAll(".category-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.category === nextCategory);
  });
  const tabMap = {
    consult: "advisor",
    recommend: "recommend",
    verify: "sources",
    report: "report"
  };
  if (tabMap[nextCategory]) {
    setActiveWorkTab(tabMap[nextCategory]);
  }
  if (options.scroll === false) return;
  requestAnimationFrame(() => {
    const topbar = document.querySelector(".topbar");
    const anchorMap = {
      consult: ".work-surface",
      profile: ".profile-pane",
      prompts: ".prompt-panel",
      recommend: ".recommend-panel",
      verify: ".risk-pane",
      report: ".work-surface"
    };
    const anchor = document.querySelector(anchorMap[nextCategory] || ".exam-layout") || layout;
    const top = anchor.getBoundingClientRect().top + window.scrollY - (topbar?.offsetHeight || 0) - 8;
    window.scrollTo({ top: Math.max(0, top), behavior: "smooth" });
    if (nextCategory === "consult") {
      scrollConversationToLatest("auto");
    }
  });
}

function updateDashboard() {
  const profile = getProfile();
  const completion = profileCompletion(profile);
  const bar = $("profileCompletionBar");
  if (bar) bar.style.width = `${completion}%`;
  setText("profileCompletionText", `${completion}%`);
  setText("profileStepStatus", completion >= 80 ? "已完成" : "继续完善");
  setStepState("profileStepCard", completion >= 80 ? "done" : "active");

  const hasPolicy = Boolean(state.policy);
  setText("policyStepStatus", hasPolicy ? "已完成" : profile.province ? "待核验" : "未开始");
  setStepState("policyStepCard", hasPolicy ? "done" : profile.province ? "active" : "");

  const hasAdi = Boolean(state.adi);
  setText("majorStepStatus", hasTrendSources() ? "已核验" : hasAdi ? "趋势待核" : profile.major ? "待评估" : "未开始");
  setStepState("majorStepCard", hasTrendSources() ? "done" : hasAdi ? "warning" : profile.major ? "active" : "");

  const hasReport = $("reportMetric")?.textContent.includes("可复核") || $("reportMetric")?.textContent === "已复制";
  setText("reportStepStatus", hasReport ? "已完成" : "未开始");
  setStepState("reportStepCard", hasReport ? "done" : "");

  updateWorkspaceSummary(profile, completion);
  renderRiskBoard();
  renderNextActions();
}

function readableBudget(level) {
  return ({ HIGH: "宽松", MEDIUM: "适中", LOW: "谨慎" })[level] || "待确认";
}

function updateWorkspaceSummary(profile = getProfile(), completion = profileCompletion(profile)) {
  const scoreRank = [profile.score ? `${profile.score} 分` : "", profile.rank ? `${profile.rank} 位` : ""]
    .filter(Boolean).join(" / ");
  setText("caseStudentName", profile.province || profile.score || profile.rank ? "当前考生" : "未命名档案");
  setText("caseProvinceSubjects", [profile.province, profile.subjects].filter(Boolean).join(" / ") || "待完善");
  setText("caseScoreRank", scoreRank || "待完善");
  setText("caseMajor", profile.major || "待完善");
  setText("caseRegionBudget", [profile.region, readableBudget(profile.budget_level)].filter(Boolean).join(" / ") || "待完善");

  const displayCounts = recommendationCounts();
  const recommendationCount = displayCounts.chong + displayCounts.wen + displayCounts.bao;
  const readiness = Math.min(100, Math.round(
    completion * 0.5
    + (recommendationCount ? 20 : 0)
    + (state.policy ? 12 : 0)
    + (hasTrendSources() ? 10 : 0)
    + (state.campusInsight ? 8 : 0)
  ));
  setText("quickReportReadiness", `${readiness}%`);
  const readinessBar = $("quickReportProgressBar");
  if (readinessBar) readinessBar.style.width = `${readiness}%`;
}

function renderRiskBoard() {
  const board = $("riskBoard");
  if (!board) return;
  const profile = getProfile();
  const displayCounts = recommendationCounts();
  const total = displayCounts.chong + displayCounts.wen + displayCounts.bao;
  const majorText = state.adi
    ? `${state.adi.tier || "已评估"}；瓶颈：${state.adi.bottleneck || "待核实"}${hasTrendSources() ? `；四年趋势：${state.majorTrend.trajectory || "已联网核验"}` : "；需核验国家政策和四年趋势"}`
    : profile.major ? "等待路径适配评分" : "输入目标专业后显示风险。";
  const cityLevel = profile.region ? "参考" : "待补充";
  const dataLevel = total ? "已生成" : "待查询";
  board.innerHTML = `
    <article class="risk-card ${state.adi && pathFitScore(state.adi) < 50 ? "high" : "medium"}">
      <strong>专业路径风险</strong>
      <span>${state.adi ? "已评估" : "待评估"}</span>
      <p>${escapeHtml(majorText)}</p>
    </article>
    <article class="risk-card medium">
      <strong>城市与生活环境</strong>
      <span>${escapeHtml(cityLevel)}</span>
      <p>${profile.region ? `偏好：${escapeHtml(profile.region)}。宿舍读取本地库；地理位置和周边企业需联网找来源复核。` : "补充地域偏好后，再联网核验校区位置和生活成本。"}</p>
    </article>
    <article class="risk-card ${total ? "low" : "medium"}">
      <strong>录取概率主线</strong>
      <span>${escapeHtml(dataLevel)}</span>
      <p>${total ? `已生成 ${total} 条历史候选。优先比较录取概率、位次差、专业匹配和志愿承接风险。` : "查询本地数据后，先看概率，再看专业可接受性、志愿承接和生活城市信息。"}</p>
    </article>
  `;
  const now = new Date();
  setText("riskUpdatedAt", `更新 ${now.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}`);
}

function renderNextActions() {
  const list = $("nextActionList");
  if (!list) return;
  const profile = getProfile();
  const displayCounts = recommendationCounts();
  const hasData = displayCounts.chong + displayCounts.wen + displayCounts.bao > 0;
  const hasCampus = Boolean(state.campusInsight);
  const hasMajorTrend = hasTrendSources();
  const isChongqingBachelor = profile.province === "重庆" && profile.batch === "本科批";
  list.innerHTML = [
    { done: profileCompletion(profile) >= 80, text: "完善省份、选科、位次、专业和目标" },
    { done: hasData, text: "优先按录取概率筛出冲稳保主方案" },
    { done: hasData, text: isChongqingBachelor ? "逐项检查专业本身、当年计划和后续志愿承接" : "逐项检查专业线、志愿单位和本省退档规则" },
    { done: hasMajorTrend, text: "核验国家政策、产业周期和未来四年专业趋势" },
    { done: hasCampus, text: "读取本地宿舍资料，并联网核验官方计划、评价和周边企业" },
    { done: $("reportMetric")?.textContent.includes("可复核"), text: "导出报告给家长复核，并回到官方计划确认" },
  ].map((item) => `<li class="${item.done ? "done" : ""}">${escapeHtml(item.text)}</li>`).join("");
}

function fillProvinceOptions() {
  const select = $("provinceInput");
  PROVINCES.forEach((province) => {
    const option = document.createElement("option");
    option.value = province;
    option.textContent = province;
    select.appendChild(option);
  });
}

function normalizeProvinceName(name) {
  const cleaned = String(name || "").trim().replace(/省|市|自治区|回族自治区|维吾尔自治区|壮族自治区/g, "");
  return PROVINCE_ALIASES[name] || PROVINCE_ALIASES[cleaned] || cleaned;
}

function uniqueProvinces(items = []) {
  const result = [];
  items.forEach((item) => {
    const normalized = normalizeProvinceName(item);
    if (PROVINCES.includes(normalized) && !result.includes(normalized)) result.push(normalized);
  });
  return result;
}

function splitProvinceText(value) {
  return uniqueProvinces(String(value || "").split(/[、,，/｜|;；\s]+/).filter(Boolean));
}

function detectProvinceMentions(text) {
  const source = String(text || "");
  const candidates = [...PROVINCES, ...Object.keys(PROVINCE_ALIASES)]
    .sort((a, b) => b.length - a.length);
  const hits = [];
  candidates.forEach((province) => {
    let start = 0;
    while (source.indexOf(province, start) >= 0) {
      const index = source.indexOf(province, start);
      const normalized = normalizeProvinceName(province);
      if (PROVINCES.includes(normalized)) hits.push({ province: normalized, index, raw: province });
      start = index + province.length;
    }
  });
  return hits
    .sort((a, b) => a.index - b.index)
    .filter((hit, index, arr) => arr.findIndex((item) => item.province === hit.province) === index);
}

function isDestinationProvinceContext(text, hit) {
  const source = String(text || "");
  const before = source.slice(Math.max(0, hit.index - 5), hit.index);
  const after = source.slice(hit.index + hit.raw.length, hit.index + hit.raw.length + 8);
  if (/(想去|去|到|报|读|上学|考虑)$/.test(before)) return true;
  if (/^(读|上学|城市|地区|地域|院校|学校|校区|附近|周边|发展)/.test(after)) return true;
  const windowText = source.slice(Math.max(0, hit.index - 8), hit.index + hit.raw.length + 12);
  return DESTINATION_PROVINCE_HINT.test(windowText) && !CANDIDATE_PROVINCE_HINT.test(windowText);
}

function isCandidateProvinceContext(text, hit) {
  const source = String(text || "");
  const windowText = source.slice(Math.max(0, hit.index - 10), hit.index + hit.raw.length + 12);
  return CANDIDATE_PROVINCE_HINT.test(windowText) && !isDestinationProvinceContext(text, hit);
}

function detectCandidateProvinces(text) {
  const hits = detectProvinceMentions(text).filter((hit) => !isDestinationProvinceContext(text, hit));
  const explicit = hits.filter((hit) => isCandidateProvinceContext(text, hit)).map((hit) => hit.province);
  if (explicit.length) return uniqueProvinces(explicit);
  if (hits.length > 1 && /查|查询|检索|看看|看一下|分别|单独|分流|数据|省份|考生|生源/.test(String(text || ""))) {
    return uniqueProvinces(hits.map((hit) => hit.province));
  }
  return hits.length === 1 ? [hits[0].province] : [];
}

function recommendationProvinceRoutes(profile = getProfile()) {
  const memory = normalizeConversationMemory(activeChatSession()?.memory || {});
  const fromMemory = splitProvinceText(memory.provinces);
  const fromProfile = profile.province ? [profile.province] : [];
  if (fromMemory.length && (!profile.province || fromMemory.includes(profile.province))) {
    return uniqueProvinces(fromMemory).slice(0, 6);
  }
  return uniqueProvinces(fromProfile).slice(0, 6);
}

function inferBudgetLevel(values = {}) {
  const answers = [values.accept_private, values.accept_cooperative, values.accept_metro_cost, values.pay_for_major];
  if (answers.some((value) => !value)) return "";
  const highSignals = answers.filter((value) => ["接受", "可以承担", "愿意"].includes(value)).length;
  const lowSignals = answers.filter((value) => value.includes("不接受") || value.includes("不考虑") || value === "不愿意").length;
  if (highSignals >= 3 && lowSignals === 0) return "HIGH";
  if (lowSignals >= 2) return "LOW";
  return "MEDIUM";
}

function getProfile() {
  const budgetAnswers = {
    accept_private: $("acceptPrivateInput").value,
    accept_cooperative: $("acceptCooperativeInput").value,
    accept_metro_cost: $("acceptMetroCostInput").value,
    pay_for_major: $("payForMajorInput").value
  };
  return {
    province: $("provinceInput").value.trim(),
    subjects: $("subjectsInput").value.trim(),
    score: toInt($("scoreInput").value),
    rank: toInt($("rankInput").value),
    batch: $("batchInput").value,
    major: $("majorInput").value.trim(),
    avoid: $("avoidInput").value.trim(),
    region: $("regionInput").value.trim(),
    family: $("familyInput").value.trim(),
    goal: $("goalInput").value.trim(),
    postgrad_intent: $("postgradIntentInput").value,
    civil_service_intent: $("civilServiceIntentInput").value,
    accept_adjustment: $("acceptAdjustmentInput").value,
    ...budgetAnswers,
    budget_level: inferBudgetLevel(budgetAnswers)
  };
}

function profileSignature(profile = getProfile()) {
  return JSON.stringify({
    province: profile.province || "",
    subjects: profile.subjects || "",
    score: Number(profile.score || 0),
    rank: Number(profile.rank || 0),
    batch: profile.batch || "",
    major: profile.major || "",
    avoid: profile.avoid || "",
    region: profile.region || "",
    family: profile.family || "",
    goal: profile.goal || "",
    postgrad_intent: profile.postgrad_intent || "",
    civil_service_intent: profile.civil_service_intent || "",
    accept_adjustment: profile.accept_adjustment || "",
    accept_private: profile.accept_private || "",
    accept_cooperative: profile.accept_cooperative || "",
    accept_metro_cost: profile.accept_metro_cost || "",
    pay_for_major: profile.pay_for_major || "",
    budget_level: profile.budget_level || ""
  });
}

function recommendationBucketRows(bucket) {
  if (bucket === "pending_verification") return state.recommendations.pending_verification || [];
  const provisional = state.recommendations.provisional_buckets?.[bucket];
  return Array.isArray(provisional) && provisional.length
    ? provisional
    : (state.recommendations[bucket] || []);
}

function recommendationSignature() {
  const keys = ["chong", "wen", "bao", "pending_verification"]
    .flatMap((bucket) => recommendationBucketRows(bucket).map((item) =>
      `${bucket}|${item.province || ""}|${item.school || ""}|${item.major || ""}|${item.year || ""}|${item.rank || ""}`
    ))
    .sort();
  return JSON.stringify({ profile: profileSignature(), candidates: keys });
}

function recommendationCounts() {
  return {
    chong: recommendationBucketRows("chong").length,
    wen: recommendationBucketRows("wen").length,
    bao: recommendationBucketRows("bao").length,
    pending_verification: state.recommendations.pending_verification?.length || 0
  };
}

function updateRecommendationSyncUI() {
  const bar = $("recommendSyncBar");
  if (!bar) return;
  const counts = recommendationCounts();
  const total = counts.chong + counts.wen + counts.bao + counts.pending_verification;
  const synced = Boolean(total && state.advisorAnalysisSignature && state.advisorAnalysisSignature === recommendationSignature());
  const sourceCount = Number(state.advisorEvidence?.source_count || 0);
  bar.classList.toggle("synced", synced);
  setText("recommendSyncTitle", synced ? "已与当前咨询使用同一候选池" : "推荐数据已更新，咨询结论待同步");
  setText(
    "recommendSyncDetail",
    total
      ? `历史分档：冲${counts.chong} / 匹配${counts.wen} / 保${counts.bao}；其中待核${counts.pending_verification}。科类、位次和硬约束共用同一档案${sourceCount ? `；咨询已带入 ${sourceCount} 条联网来源` : ""}。`
      : "先生成推荐；咨询会直接解释同一份候选，不再另起名单。"
  );
  const button = $("syncConsultationBtn");
  if (button) {
    button.disabled = !total || synced;
    button.textContent = synced ? "已同步" : "同步咨询结论";
  }
}

function updateRecommendationBucketCounts() {
  const labels = { chong: "冲刺", wen: "匹配", bao: "保底", pending_verification: "待核验" };
  const counts = recommendationCounts();
  document.querySelectorAll(".segment[data-bucket]").forEach((button) => {
    const bucket = button.dataset.bucket;
    button.textContent = `${labels[bucket] || bucket} ${counts[bucket] || 0}`;
  });
}

function advisorEvidenceCandidates(profile = getProfile()) {
  const ordered = [];
  const seen = new Set();
  ["wen", "chong", "bao", "pending_verification"].forEach((bucket) => {
    const ranked = decorateRecommendationRows(recommendationBucketRows(bucket), bucket, profile);
    ranked.slice(0, bucket === "wen" ? 2 : 1).forEach((row) => {
      const item = row.item;
      const key = `${item.school}|${item.major}`;
      if (!seen.has(key) && ordered.length < 3) {
        seen.add(key);
        ordered.push(item);
      }
    });
  });
  return ordered.slice(0, 3);
}

function recommendationBridgeText(profile = getProfile()) {
  const counts = recommendationCounts();
  const sections = [
    ["chong", "冲刺"],
    ["wen", "匹配"],
    ["bao", "保底"],
    ["pending_verification", "待核验"]
  ].map(([bucket, label]) => {
    const ranked = decorateRecommendationRows(recommendationBucketRows(bucket), bucket, profile);
    const rows = ranked.slice(0, 4).map(({ item }) =>
      `${item.school}｜${item.major}｜${item.year || "?"}年最低位次${item.rank || "?"}`
    );
    return `${label}（${counts[bucket]}）${rows.length ? `：${rows.join("；")}` : "：暂无"}`;
  });
  const sources = (state.advisorEvidence?.sources || []).slice(0, 4);
  const sourceLines = sources.length
    ? sources.map((item) => `${item.source_type || "联网来源"}｜${item.title}｜${item.url}`).join("\n")
    : "当前未取得候选级联网来源；名单仍以本地历史录取库为准，最新计划待官网复核。";
  return [
    "【与推荐页同步的固定候选池】",
    `口径：${profile.province || "未填省份"}｜${scoreSegmentCategory(profile, profile.province) || profile.subjects || "科类待定"}｜位次${profile.rank || state.recommendations.rank || "待定"}｜${profile.batch || "批次待定"}｜目标${profile.major || "待定"}`,
    "冲/匹配/保底按本地历史位次分档；证据字段不完整的候选仍保留在原分档供比较，但同步标记为待核验，不能直接进入深度报告交付。",
    ...sections,
    `【本轮联网核验 ${Number(state.advisorEvidence?.source_count || 0)} 条，其中院校/官方 ${Number(state.advisorEvidence?.official_count || 0)} 条】`,
    sourceLines,
    "说明：咨询正文只能解释以上候选；推荐页刷新后必须重新同步咨询结论。"
  ].join("\n");
}

function advisorEvidenceContext() {
  const data = state.advisorEvidence || {};
  const sources = data.sources || [];
  if (!sources.length) return "候选级联网核验：本轮无有效来源，不得把最新计划、章程或培养方案写成已核实。";
  return [
    `候选级联网核验：共${data.source_count || sources.length}条，其中院校/官方${data.official_count || 0}条。联网证据用于核验当年计划、章程、选科和培养方案，不得改写本地历史录取位次。`,
    ...sources.slice(0, 9).map((item) => `- ${item.school}｜${item.major}｜${item.source_type}｜${item.title}｜${item.url}｜${item.content || ""}`)
  ].join("\n");
}

function recommendationCandidateRowsForConsultation(profile = getProfile()) {
  const labels = { chong: "冲刺", wen: "匹配", bao: "保底", pending_verification: "待核验" };
  const rows = [];
  const seen = new Set();
  ["chong", "wen", "bao", "pending_verification"].forEach((bucket) => {
    decorateRecommendationRows(recommendationBucketRows(bucket), bucket, profile).forEach(({ item }, index) => {
      const school = String(item.school || item.school_name || "").trim();
      const major = String(item.major || item.major_name || "").trim();
      if (!school || !major) return;
      const key = `${bucket}|${school}|${major}|${item.year || ""}|${item.rank || ""}`;
      if (seen.has(key)) return;
      seen.add(key);
      rows.push({
        bucket,
        bucketLabel: labels[bucket] || bucket,
        index: index + 1,
        school,
        major,
        rank: Number(item.rank || item.min_rank || 0) || null,
        score: item.score || item.min_score || "",
        year: item.year || "",
        raw: item
      });
    });
  });
  return rows;
}

function consultationCandidateFormatRule(profile = getProfile()) {
  const rows = recommendationCandidateRowsForConsultation(profile);
  if (!rows.length) return "当前没有推荐页候选；不得编造院校专业名单。";
  const examples = rows.slice(0, 12).map((row) =>
    `${row.bucketLabel}${row.index}. ${row.school}｜${row.major}｜${row.year || "?"}年最低位次${row.rank || "待核"}`
  ).join("\n");
  return [
    "候选输出硬格式：凡是正文里分析具体候选，必须先写“院校｜专业”，不能只写最低位次、城市或分析。",
    "推荐格式：- 【院校｜专业】2025年最低位次：xxxxx；分析：……；待核验：……",
    "如果你引用最低位次、录取概率、城市成本、培养方案或待核验事项，同一条候选必须出现院校名和专业名。",
    "严禁输出没有院校/专业标题的条目，例如只写“2025年最低位次：xxxxx”。",
    `当前允许解释的候选清单：\n${examples}`
  ].join("\n");
}

function repairNamelessCandidateBlocks(reply, profile = getProfile()) {
  const text = String(reply || "").trim();
  if (!text) return text;
  const rows = recommendationCandidateRowsForConsultation(profile);
  if (!rows.length) return text;
  const allowedNames = rows.flatMap((row) => [row.school, row.major]).filter(Boolean);
  const bucketRows = rows.reduce((acc, row) => {
    if (!acc[row.bucket]) acc[row.bucket] = [];
    acc[row.bucket].push(row);
    return acc;
  }, {});
  const counters = { chong: 0, wen: 0, bao: 0, pending_verification: 0, all: 0 };
  const used = new Set();
  let activeBucket = "";

  const lineHasCandidateName = (line) => allowedNames.some((name) => name && line.includes(name));
  const chooseCandidate = (bucket, rank) => {
    const buckets = bucket ? [bucket] : ["chong", "wen", "bao", "pending_verification"];
    if (rank) {
      for (const name of buckets) {
        const matched = (bucketRows[name] || []).find((row) => row.rank === rank && !used.has(`${row.bucket}|${row.school}|${row.major}|${row.rank || ""}`));
        if (matched) return matched;
      }
      const fallbackRank = rows.find((row) => row.rank === rank && !used.has(`${row.bucket}|${row.school}|${row.major}|${row.rank || ""}`));
      if (fallbackRank) return fallbackRank;
    }
    const pool = bucketRows[bucket] || rows;
    const counterKey = bucket || "all";
    while (counters[counterKey] < pool.length) {
      const candidate = pool[counters[counterKey]];
      counters[counterKey] += 1;
      const key = `${candidate.bucket}|${candidate.school}|${candidate.major}|${candidate.rank || ""}`;
      if (!used.has(key)) return candidate;
    }
    return rows.find((row) => !used.has(`${row.bucket}|${row.school}|${row.major}|${row.rank || ""}`)) || rows[0];
  };

  const repaired = [];
  let inserted = 0;
  text.split("\n").forEach((line) => {
    if (/冲刺|冲一冲|高冲/.test(line)) activeBucket = "chong";
    else if (/匹配|稳妥|稳一稳|稳档|重点研究/.test(line)) activeBucket = "wen";
    else if (/保底|兜底|保一保/.test(line)) activeBucket = "bao";
    else if (/待核验/.test(line) && /候选|清单|池/.test(line)) activeBucket = "pending_verification";

    const isCandidateStart = /最低位次|最低分|录取概率/.test(line) && /^\s*(?:[-*]|\d+[.)、]?|\*)?/.test(line);
    const previous = repaired.slice().reverse().find((item) => item.trim());
    const previousHasTitle = previous && lineHasCandidateName(previous);
    if (isCandidateStart && !lineHasCandidateName(line) && !previousHasTitle) {
      const rankMatch = line.match(/(?:最低位次|位次)[：:\s]*(\d{3,7})/);
      const rank = rankMatch ? Number(rankMatch[1]) : null;
      const candidate = chooseCandidate(activeBucket, rank);
      if (candidate) {
        const key = `${candidate.bucket}|${candidate.school}|${candidate.major}|${candidate.rank || ""}`;
        used.add(key);
        repaired.push(`- 【${candidate.school}｜${candidate.major}】`);
        inserted += 1;
      }
    }
    repaired.push(line);
  });
  const output = repaired.join("\n").replace(/\n{3,}/g, "\n\n").trim();
  return inserted
    ? `${output}\n\n（系统已自动补齐 ${inserted} 条候选的院校与专业标题，避免只显示位次而缺少对象。）`
    : output;
}

function saveAppState() {
  try {
    const snapshot = {
      profileSignature: profileSignature(),
      policy: state.policy,
      adi: state.adi,
      majorTrend: state.majorTrend,
      advisorEvidence: state.advisorEvidence,
      advisorAnalysisSignature: state.advisorAnalysisSignature,
      recommendations: state.recommendations,
      scoreSegment: state.scoreSegment,
      campusInsight: state.campusInsight,
      schoolOfficialSites: state.schoolOfficialSites,
      recommendationRoutes: state.recommendationRoutes,
      activeBucket: state.activeBucket,
      rankingMode: state.rankingMode,
      showAllRecommendations: state.showAllRecommendations,
      lastReport: state.lastReport,
      lastReportTier: state.lastReportTier,
      reportDeliveryStatus: state.reportDeliveryStatus,
      reportTier: selectedReportTier(),
      reportMetric: $("reportMetric")?.textContent || "",
      updatedAt: Date.now()
    };
    localStorage.setItem(APP_STATE_STORAGE_KEY, JSON.stringify(snapshot));
  } catch (error) {
    console.warn("save app state failed:", error.message);
  }
}

function syncRecommendationControls() {
  document.querySelectorAll(".segment[data-bucket]").forEach((button) => {
    button.classList.toggle("active", button.dataset.bucket === state.activeBucket);
  });
  document.querySelectorAll(".segment[data-ranking]").forEach((button) => {
    button.classList.toggle("active", button.dataset.ranking === state.rankingMode);
  });
  updateRecommendationBucketCounts();
  updateRankingHint();
  updateRecommendationSyncUI();
}

function updateRankingHint() {
  const hint = $("rankingHint");
  if (!hint) return;
  if ((getProfile().goal || "").includes("保研")) {
    hint.textContent = "当前按保研目标校正排序：学校层次、可核验推免率、学科实力、专业匹配、城市成本和大类分流风险共同参与；缺失保研数据会明确标记待核验。";
    return;
  }
  hint.textContent = state.rankingMode === "composite"
    ? "当前按防滑档优先排序：先看位次余量和调剂风险，再参考录取概率，适合找更稳的备选。"
    : "当前按概率优先排序：优先看录取概率、位次差和滑档风险，适合先筛稳妥方案。";
}

function restoreAppState() {
  try {
    const snapshot = JSON.parse(localStorage.getItem(APP_STATE_STORAGE_KEY) || "{}");
    if (!snapshot || snapshot.profileSignature !== profileSignature()) {
      localStorage.removeItem(APP_STATE_STORAGE_KEY);
      return false;
    }
    state.policy = snapshot.policy || null;
    state.adi = snapshot.adi || null;
    state.majorTrend = snapshot.majorTrend || null;
    state.advisorEvidence = snapshot.advisorEvidence || null;
    state.advisorAnalysisSignature = snapshot.advisorAnalysisSignature || "";
    state.recommendations = snapshot.recommendations || { chong: [], wen: [], bao: [], pending_verification: [], backup: [], focus_candidates: [] };
    state.scoreSegment = snapshot.scoreSegment || null;
    state.campusInsight = snapshot.campusInsight || null;
    state.schoolOfficialSites = snapshot.schoolOfficialSites || {};
    state.recommendationRoutes = Array.isArray(snapshot.recommendationRoutes) ? snapshot.recommendationRoutes : [];
    state.activeBucket = snapshot.activeBucket || "chong";
    state.rankingMode = snapshot.rankingMode || "probability";
    state.showAllRecommendations = false;
    state.lastReport = snapshot.lastReport || "";
    state.lastReportTier = snapshot.lastReportTier || snapshot.reportTier || "";
    state.reportDeliveryStatus = snapshot.reportDeliveryStatus || "";
    if (snapshot.reportTier) {
      const tierInput = document.querySelector(`input[name="reportTier"][value="${snapshot.reportTier}"]`);
      if (tierInput) tierInput.checked = true;
      updateReportTierUI();
    }

    updatePolicyPanel(state.policy);
    updateAdiPanel(state.adi);
    syncRecommendationControls();
    renderRecommendations();
    renderSources();
    if (state.campusInsight) renderCampusInsight(state.campusInsight);
    const total = (state.recommendations.chong?.length || 0) + (state.recommendations.wen?.length || 0) + (state.recommendations.bao?.length || 0) + (state.recommendations.pending_verification?.length || 0);
    $("dataMetric").textContent = String(total);
    if (state.lastReport) {
      $("reportOutput").textContent = state.lastReport;
      $("reportMetric").textContent = snapshot.reportMetric || "已生成";
      $("copyReportBtn").disabled = state.reportDeliveryStatus !== "ready";
      $("printReportBtn").disabled = false;
      updateReportDeliveryUI(state.reportDeliveryStatus, state.lastReport);
    } else {
      updateReportDeliveryUI("empty");
    }
    return true;
  } catch (error) {
    localStorage.removeItem(APP_STATE_STORAGE_KEY);
    console.warn("restore app state failed:", error.message);
    return false;
  }
}

function saveProfile() {
  localStorage.setItem("ga_profile_v2", JSON.stringify(getProfile()));
  const now = new Date();
  setText("lastSavedStatus", `已自动保存 ${now.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" })}`);
  updateDashboard();
}

function setProfileForm(profile = {}) {
  $("provinceInput").value = profile.province || "";
  setSubjects(profile.subjects || "");
  $("scoreInput").value = profile.score || "";
  $("rankInput").value = profile.rank || "";
  $("batchInput").value = profile.batch || "";
  $("majorInput").value = profile.major || "";
  $("avoidInput").value = profile.avoid || "";
  $("regionInput").value = profile.region || "";
  $("familyInput").value = profile.family || "";
  $("goalInput").value = profile.goal || "";
  $("postgradIntentInput").value = profile.postgrad_intent || "";
  $("civilServiceIntentInput").value = profile.civil_service_intent || "";
  $("acceptAdjustmentInput").value = profile.accept_adjustment || "";
  $("acceptPrivateInput").value = profile.accept_private || "";
  $("acceptCooperativeInput").value = profile.accept_cooperative || "";
  $("acceptMetroCostInput").value = profile.accept_metro_cost || "";
  $("payForMajorInput").value = profile.pay_for_major || "";
}

function invalidateDerivedResults(changedKeys = []) {
  if (!changedKeys.length) return;
  const changed = new Set(changedKeys);
  state.recommendations = { chong: [], wen: [], bao: [], pending_verification: [], backup: [], focus_candidates: [] };
  state.advisorEvidence = null;
  state.advisorAnalysisSignature = "";
  state.scoreSegment = null;
  state.campusInsight = null;
  state.schoolOfficialSites = {};
  state.recommendationRoutes = [];
  state.renderedRecommendationRows = [];
  state.showAllRecommendations = false;
  state.lastReport = "";
  state.lastReportTier = "";
  state.reportDeliveryStatus = "";
  $("reportOutput").textContent = "档案已变化，请重新生成报告。";
  $("reportMetric").textContent = "需重生成";
  $("copyReportBtn").disabled = true;
  $("printReportBtn").disabled = true;
  updateReportDeliveryUI("empty");
  if (changed.has("province")) {
    state.policy = null;
    updatePolicyPanel(null);
  }
  if (changed.has("major")) {
    state.adi = null;
    state.majorTrend = null;
    updateAdiPanel(null);
  }
  $("dataMetric").textContent = "0";
  renderRecommendations();
  renderSources();
  updateDashboard();
  localStorage.removeItem(APP_STATE_STORAGE_KEY);
}

function handleProfileCommit(changedKeys = []) {
  const before = state.lastProfileSignature || "";
  saveProfile();
  const after = profileSignature();
  const normalizedKeys = [...new Set(changedKeys.filter(Boolean))];
  syncActiveChatProfile(normalizedKeys);
  if (before && before !== after) {
    invalidateDerivedResults(normalizedKeys);
  }
  state.lastProfileSignature = after;
}

function restoreProfile() {
  try {
    const profile = JSON.parse(localStorage.getItem("ga_profile_v2") || "{}");
    setProfileForm(profile);
  } catch {
    localStorage.removeItem("ga_profile_v2");
  }
}

function clearProfile() {
  localStorage.removeItem("ga_profile_v2");
  localStorage.removeItem(APP_STATE_STORAGE_KEY);
  ["subjectsInput", "scoreInput", "rankInput", "batchInput", "majorInput", "avoidInput", "regionInput", "familyInput", "goalInput", "postgradIntentInput", "civilServiceIntentInput", "acceptAdjustmentInput", "acceptPrivateInput", "acceptCooperativeInput", "acceptMetroCostInput", "payForMajorInput"].forEach((id) => {
    $(id).value = "";
  });
  setSubjects("");
  $("provinceInput").value = "";
  state.policy = null;
  state.adi = null;
  state.majorTrend = null;
  state.scoreSegment = null;
  state.campusInsight = null;
  state.schoolOfficialSites = {};
  state.recommendationRoutes = [];
  state.recommendations = { chong: [], wen: [], bao: [], pending_verification: [], backup: [], focus_candidates: [] };
  state.advisorEvidence = null;
  state.advisorAnalysisSignature = "";
  state.lastReport = "";
  state.lastReportTier = "";
  state.reportDeliveryStatus = "";
  $("copyReportBtn").disabled = true;
  $("printReportBtn").disabled = true;
  updateReportDeliveryUI("empty");
  $("dataMetric").textContent = "0";
  $("reportOutput").textContent = "报告会显示在这里。";
  $("reportMetric").textContent = "未生成";
  renderRecommendations();
  updatePolicyPanel(null);
  updateAdiPanel(null);
  updateDashboard();
}

function resetSystemState() {
  const confirmed = window.confirm("确定重置系统吗？这会清空当前浏览器里的档案、聊天记录、推荐结果和报告缓存，不会删除本地数据库，也不会清空 API 设置。");
  if (!confirmed) return;
  [
    "ga_profile_v2",
    APP_STATE_STORAGE_KEY,
    CHAT_STORAGE_KEY,
    CHAT_SESSIONS_STORAGE_KEY,
    CHAT_SESSIONS_BACKUP_KEY,
    ACTIVE_CHAT_SESSION_KEY
  ].forEach((key) => localStorage.removeItem(key));

  ["scoreInput", "rankInput", "batchInput", "majorInput", "avoidInput", "regionInput", "familyInput", "goalInput", "postgradIntentInput", "civilServiceIntentInput", "acceptAdjustmentInput", "acceptPrivateInput", "acceptCooperativeInput", "acceptMetroCostInput", "payForMajorInput"].forEach((id) => {
    if ($(id)) $(id).value = "";
  });
  $("provinceInput").value = "";
  setSubjects("");
  state.policy = null;
  state.adi = null;
  state.majorTrend = null;
  state.recommendations = { chong: [], wen: [], bao: [], pending_verification: [], backup: [], focus_candidates: [] };
  state.scoreSegment = null;
  state.campusInsight = null;
  state.schoolOfficialSites = {};
  state.activeBucket = "chong";
  state.rankingMode = "probability";
  state.showAllRecommendations = false;
  state.renderedRecommendationRows = [];
  state.lastReport = "";
  state.lastReportTier = "";
  state.reportDeliveryStatus = "";
  $("copyReportBtn").disabled = true;
  $("printReportBtn").disabled = true;
  updateReportDeliveryUI("empty");
  state.chatSessions = [];
  state.activeChatId = "";
  $("dataMetric").textContent = "0";
  $("reportOutput").textContent = "报告会显示在这里。";
  $("reportMetric").textContent = "未生成";
  updatePolicyPanel(null);
  updateAdiPanel(null);
  renderRecommendations();
  renderSources();
  syncRecommendationControls();
  restoreConversation();
  renderApiStatus();
  updateDashboard();
  setActiveCategory("profile");
}

function resolveBaseUrl(value) {
  const url = String(value || "").trim();
  return url || PACKY_BASE_URL;
}

function inferApiProvider(baseUrl) {
  const normalized = String(baseUrl || "").trim().replace(/\/+$/, "").toLowerCase();
  const match = Object.entries(API_PROVIDERS).find(([id, provider]) => (
    id !== "custom" && provider.baseUrl.replace(/\/+$/, "").toLowerCase() === normalized
  ));
  return match?.[0] || "custom";
}

function readApiProviderProfiles() {
  try {
    const profiles = JSON.parse(localStorage.getItem(API_PROVIDER_PROFILES_KEY) || "{}");
    return profiles && typeof profiles === "object" ? profiles : {};
  } catch {
    localStorage.removeItem(API_PROVIDER_PROFILES_KEY);
    return {};
  }
}

function writeApiProviderProfiles(profiles) {
  localStorage.setItem(API_PROVIDER_PROFILES_KEY, JSON.stringify(profiles || {}));
}

function renderApiProviderInfo(providerId) {
  const provider = API_PROVIDERS[providerId] || API_PROVIDERS.custom;
  $("providerPresetName").textContent = provider.name;
  $("providerPresetTag").textContent = provider.tag;
  $("providerPresetNote").textContent = provider.note;
  $("providerPresetBase").textContent = provider.baseUrl ? `接口地址： ${provider.baseUrl}` : "接口地址：请按服务商文档填写";
  const link = $("providerPresetLink");
  link.hidden = !provider.link;
  link.href = provider.link || "#";
  link.textContent = provider.link || "";
  $("apiBaseInput").placeholder = provider.baseUrl || "https://example.com/v1";
  $("modelInput").placeholder = provider.model || "复制服务商后台的模型名 / Model ID";
}

function captureApiProviderProfile(providerId) {
  if (!providerId || !API_PROVIDERS[providerId]) return;
  const profiles = readApiProviderProfiles();
  profiles[providerId] = {
    baseUrl: $("apiBaseInput").value.trim(),
    model: $("modelInput").value.trim(),
    key: $("apiKeyInput").value.trim()
  };
  writeApiProviderProfiles(profiles);
}

function applyApiProviderProfile(providerId, profiles = readApiProviderProfiles()) {
  const provider = API_PROVIDERS[providerId] || API_PROVIDERS.custom;
  const profile = profiles[providerId] || {};
  $("apiProviderInput").value = providerId;
  $("apiProviderInput").dataset.activeProvider = providerId;
  $("apiBaseInput").value = profile.baseUrl || provider.baseUrl || "";
  $("modelInput").value = profile.model || provider.model || "";
  $("apiKeyInput").value = profile.key || "";
  renderApiProviderInfo(providerId);
}

function switchApiProvider(providerId) {
  const select = $("apiProviderInput");
  const previousId = select.dataset.activeProvider || localStorage.getItem("cf_provider") || "packy";
  if (previousId !== providerId) captureApiProviderProfile(previousId);
  localStorage.setItem("cf_provider", providerId);
  applyApiProviderProfile(providerId);
  const status = $("settingsStatus");
  status.className = "settings-status";
  status.textContent = `已切换到 ${API_PROVIDERS[providerId]?.name || "自定义服务"}，请填写 API Key 后保存测试。`;
}

function switchWebApiProvider(providerId) {
  const provider = WEB_MODEL_PROVIDERS[providerId] || WEB_MODEL_PROVIDERS.custom;
  $("webApiBaseInput").value = provider.baseUrl;
  $("webModelInput").value = provider.model;
  $("webApiBaseInput").placeholder = provider.baseUrl || "https://example.com/v1";
  $("webModelInput").placeholder = provider.model || "联网模型 ID";
  const status = $("settingsStatus");
  status.className = "settings-status";
  status.textContent = providerId === "qwen"
    ? "联网模型已切换到千问，保存时会开启强制联网测试。"
    : "请确认自定义服务支持 enable_search 和来源列表。";
}

async function loadConfig() {
  const ping = await fetch("/ping").then((r) => r.json()).catch(() => ({ ok: false }));
  $("dbStatus").textContent = ping.db ? "本地数据库已加载" : "本地数据库未加载";
  $("dbStatus").className = `status-pill ${ping.db ? "ok" : "warning"}`;

  const cfg = await fetch("/api/config").then((r) => r.json()).catch(() => ({}));
  state.serverCfg = { ...state.serverCfg, ...cfg };
  renderApiStatus();
  const storedBaseUrl = localStorage.getItem("cf_url") || "";
  const baseUrl = resolveBaseUrl(storedBaseUrl || cfg.llm_base_url || PACKY_BASE_URL);
  const model = localStorage.getItem("cf_model") || cfg.llm_model || "";
  const key = localStorage.getItem("cf_key") || "";
  const storedProviderId = localStorage.getItem("cf_provider") || "";
  const providerId = API_PROVIDERS[storedProviderId] ? storedProviderId : inferApiProvider(baseUrl);
  const profiles = readApiProviderProfiles();
  if (!profiles[providerId]) {
    profiles[providerId] = { baseUrl, model, key };
    writeApiProviderProfiles(profiles);
  }
  localStorage.setItem("cf_provider", providerId);
  applyApiProviderProfile(providerId, profiles);
  localStorage.setItem("cf_url", $("apiBaseInput").value.trim() || baseUrl);
  if ($("modelInput").value.trim()) localStorage.setItem("cf_model", $("modelInput").value.trim());
  else localStorage.removeItem("cf_model");
  if ($("apiKeyInput").value.trim()) localStorage.setItem("cf_key", $("apiKeyInput").value.trim());
  else localStorage.removeItem("cf_key");
  const webProviderId = localStorage.getItem("web_cf_provider") || "qwen";
  const webProvider = WEB_MODEL_PROVIDERS[webProviderId] || WEB_MODEL_PROVIDERS.qwen;
  $("webApiProviderInput").value = WEB_MODEL_PROVIDERS[webProviderId] ? webProviderId : "qwen";
  $("webApiBaseInput").value = localStorage.getItem("web_cf_url") || webProvider.baseUrl;
  $("webApiKeyInput").value = localStorage.getItem("web_cf_key") || "";
  $("webModelInput").value = localStorage.getItem("web_cf_model") || webProvider.model;
  $("tavilyInput").value = localStorage.getItem("cf_tav") || "";
}

function renderApiStatus() {
  const localKey = localStorage.getItem("cf_key") || "";
  const localWebKey = localStorage.getItem("web_cf_key") || "";
  const localTavily = localStorage.getItem("cf_tav") || "";
  const hasLlm = state.serverCfg.llm_server_configured || Boolean(localKey);
  const hasTavily = state.serverCfg.tavily_server_configured || Boolean(localTavily);
  const hasServerWeb = state.serverCfg.web_server_configured || false;
  $("apiStatus").textContent = hasLlm ? "模型API已配置" : "模型API待配置";
  $("apiStatus").className = `status-pill ${hasLlm ? "ok" : "warning"}`;
  if ($("searchStatus")) {
    const hasWebSearch = Boolean(localWebKey) || hasServerWeb || hasTavily;
    $("searchStatus").textContent = localWebKey ? "联网模型已配置" : (hasServerWeb ? "联网模型已配置(服务端)" : (hasTavily ? "Tavily已配置" : "联网能力待配置"));
    $("searchStatus").className = `status-pill ${hasWebSearch ? "ok" : "warning"}`;
  }
  const mainConfig = getClientConfig();
  const webConfig = getWebClientConfig();
  setText("headerMainModel", mainConfig.model || "待配置");
  const webReady = webConfig.key || hasServerWeb;
  setText("headerWebModel", webReady ? (webConfig.model || state.serverCfg.web_model || "已配置") : "待配置");
}

function getClientConfig() {
  const localKey = localStorage.getItem("cf_key") || "";
  const tavily = localStorage.getItem("cf_tav") || "";
  return {
    baseUrl: resolveBaseUrl(localStorage.getItem("cf_url") || state.serverCfg.llm_base_url || PACKY_BASE_URL),
    model: localStorage.getItem("cf_model") || state.serverCfg.llm_model || "",
    key: localKey,
    tavily,
    serverLLM: state.serverCfg.llm_server_configured && !localKey
  };
}

function getWebClientConfig() {
  const localKey = localStorage.getItem("web_cf_key") || "";
  const serverWeb = (state.serverCfg.web_server_configured || false) && !localKey;
  return {
    provider: localStorage.getItem("web_cf_provider") || "qwen",
    baseUrl: localStorage.getItem("web_cf_url") || state.serverCfg.web_base_url || WEB_MODEL_PROVIDERS.qwen.baseUrl,
    model: localStorage.getItem("web_cf_model") || state.serverCfg.web_model || WEB_MODEL_PROVIDERS.qwen.model,
    key: localKey,
    serverWeb
  };
}

function webSearchRequestFields() {
  const web = getWebClientConfig();
  if (web.serverWeb) {
    return {};
  }
  return {
    web_api_key: web.key || undefined,
    web_base_url: web.baseUrl || undefined,
    web_model: web.model || undefined,
    web_provider: web.provider || undefined
  };
}

function chatUrl(baseUrl) {
  const base = resolveBaseUrl(baseUrl).replace(/\/+$/, "");
  if (/\/chat\/completions$/i.test(base)) return base;
  if (/api\.deepseek\.com$/i.test(base)) return `${base}/chat/completions`;
  if (/(?:\/v\d+|\/api\/v\d+|\/compatible-mode\/v1)$/i.test(base)) return `${base}/chat/completions`;
  return `${base}/v1/chat/completions`;
}

function stripModelThinking(text) {
  return String(text || "")
    .replace(/<think>[\s\S]*?<\/think>/gi, "")
    .replace(/<think>[\s\S]*$/gi, "")
    .trim();
}

async function callLLM(messages, maxTokens = null) {
  const cfg = getClientConfig();
  if (!cfg.serverLLM && !cfg.key) {
    throw new Error("云端 API 未配置");
  }
  if (!cfg.model) {
    throw new Error("请填写所选服务商后台显示的模型名 / Model ID");
  }
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      messages,
      api_key: cfg.key || undefined,
      base_url: cfg.baseUrl,
      model: cfg.model,
      temperature: 0.42,
      max_tokens: maxTokens || undefined
    })
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error?.message || data.error || `HTTP ${response.status}`);
  return stripModelThinking(data.choices?.[0]?.message?.content || "");
}

function normalizeChatMessages(messages) {
  if (!Array.isArray(messages)) return [];
  return messages
    .filter((item) => ["user", "assistant"].includes(item?.role) && typeof item.content === "string")
    .map((item) => ({
      role: item.role,
      content: item.role === "assistant" ? stripModelThinking(item.content) : item.content,
      ts: Number(item.ts || Date.now())
    }))
    .slice(-80);
}

function makeChatId() {
  return `chat_${Date.now()}_${Math.random().toString(36).slice(2, 8)}`;
}

function chatTitleFromProfile(profile = getProfile(), fallback = "新咨询") {
  const parts = [];
  if (profile.province) parts.push(profile.province);
  if (profile.subjects) {
    const compactSubjects = String(profile.subjects).replace(/[、,，\s]+/g, "").slice(0, 6);
    if (compactSubjects) parts.push(compactSubjects);
  }
  if (profile.score) parts.push(`${profile.score}分`);
  if (profile.rank) parts.push(`位次${profile.rank}`);
  if (profile.major && parts.length < 3) parts.push(profile.major.split(/[、,，/ ]+/)[0]);
  if (parts.length) return parts.join("，").slice(0, 24);
  const cleaned = String(fallback || "").replace(/\s+/g, " ").trim();
  return cleaned ? cleaned.slice(0, 24) : "新咨询";
}

function chatSessionMeta(session) {
  const count = normalizeChatMessages(session.messages).length;
  if (!count) return "还没有对话";
  const updated = new Date(Number(session.updatedAt || Date.now()));
  const time = updated.toLocaleTimeString("zh-CN", { hour: "2-digit", minute: "2-digit" });
  return `${count} 条 · ${time}`;
}

function updateChatContextIndicator() {
  const session = activeChatSession();
  const messages = normalizeChatMessages(session?.messages || []);
  const memory = normalizeConversationMemory(session?.memory || {});
  const profile = session?.profile || getProfile();
  const known = [profile.province, profile.subjects, profile.rank, profile.major, memory.region, memory.avoid]
    .filter(Boolean).length;
  const webSources = Number(state.advisorEvidence?.source_count || 0)
    + (state.policy?.sections || []).reduce((sum, section) => sum + (section.results?.length || 0), 0)
    + (state.majorTrend?.sections || []).reduce((sum, section) => sum + (section.results?.length || 0), 0);
  setText("chatContextStatus", state.chatBusy ? "顾问正在结合上文思考" : "上下文已连接");
  setText(
    "chatContextDetail",
    messages.length
      ? `已带入最近 ${Math.min(messages.length, 24)} 条消息、${known} 项档案信息${webSources ? `和 ${webSources} 条联网来源` : ""}；追问不会重新起题。`
      : `当前档案和本对话会一起交给顾问${webSources ? `，并带入 ${webSources} 条联网来源` : ""}；新建对话后上下文相互隔离。`
  );
  setText("contextProvince", profile.province || "未设置");
  setText("contextSubjects", profile.subjects || "未设置");
  setText("contextScore", profile.score ? `${profile.score} 分` : "未设置");
  setText("contextRank", profile.rank ? `${profile.rank}` : "未设置");
  setText("contextMajor", profile.major || memory.major || "未设置");
  setText("contextRegion", profile.region || memory.region || "未设置");
  setText("contextBudget", readableBudget(profile.budget_level));
}

function readLegacyChatMessages() {
  try {
    const parsed = JSON.parse(localStorage.getItem(CHAT_STORAGE_KEY) || "[]");
    return normalizeChatMessages(parsed);
  } catch {
    localStorage.removeItem(CHAT_STORAGE_KEY);
    return [];
  }
}

function normalizeStoredChatSessions(raw) {
  const parsed = JSON.parse(raw || "[]");
  return Array.isArray(parsed) ? parsed.map((session) => ({
    id: String(session.id || makeChatId()),
    title: String(session.title || "新咨询").slice(0, 32),
    profile: session.profile && typeof session.profile === "object" ? session.profile : {},
    memory: normalizeConversationMemory(session.memory || buildMemoryFromMessages(session.messages || [])),
    messages: normalizeChatMessages(session.messages),
    analysisSignature: String(session.analysisSignature || ""),
    createdAt: Number(session.createdAt || Date.now()),
    updatedAt: Number(session.updatedAt || Date.now())
  })).filter((session) => session.id) : [];
}

function readChatSessions() {
  const primaryRaw = localStorage.getItem(CHAT_SESSIONS_STORAGE_KEY) || "[]";
  try {
    const sessions = normalizeStoredChatSessions(primaryRaw);
    if (sessions.length) return sessions;
  } catch (error) {
    console.warn("聊天记录读取失败，尝试从备份恢复。", error);
  }
  const backupRaw = localStorage.getItem(CHAT_SESSIONS_BACKUP_KEY) || "";
  if (backupRaw) {
    try {
      const sessions = normalizeStoredChatSessions(backupRaw);
      if (sessions.length) {
        localStorage.setItem(CHAT_SESSIONS_STORAGE_KEY, backupRaw);
        return sessions;
      }
    } catch (error) {
      console.warn("聊天记录备份也无法恢复。", error);
    }
  }
  if (primaryRaw && primaryRaw !== "[]") {
    localStorage.removeItem(CHAT_SESSIONS_STORAGE_KEY);
  }
  const legacyMessages = readLegacyChatMessages();
  if (!legacyMessages.length) return [];
  localStorage.removeItem(CHAT_STORAGE_KEY);
  const profile = getProfile();
  return [{
    id: makeChatId(),
    title: chatTitleFromProfile(profile, legacyMessages.find((item) => item.role === "user")?.content || "历史对话"),
    profile,
    memory: buildMemoryFromMessages(legacyMessages),
    messages: legacyMessages,
    createdAt: legacyMessages[0]?.ts || Date.now(),
    updatedAt: legacyMessages.at(-1)?.ts || Date.now()
  }];
}

function saveChatSessions() {
  const sessions = state.chatSessions.slice();
  const activeIndex = state.activeChatId ? sessions.findIndex((session) => session.id === state.activeChatId) : -1;
  if (activeIndex >= 60) {
    const [activeSession] = sessions.splice(activeIndex, 1);
    sessions.unshift(activeSession);
  }
  const nextRaw = JSON.stringify(sessions.slice(0, 60));
  try {
    const currentRaw = localStorage.getItem(CHAT_SESSIONS_STORAGE_KEY);
    if (currentRaw && currentRaw !== nextRaw) {
      localStorage.setItem(CHAT_SESSIONS_BACKUP_KEY, currentRaw);
    }
    localStorage.setItem(CHAT_SESSIONS_STORAGE_KEY, nextRaw);
    if (state.activeChatId) localStorage.setItem(ACTIVE_CHAT_SESSION_KEY, state.activeChatId);
  } catch (error) {
    console.warn("聊天记录保存失败，当前浏览器存储可能已满。", error);
  }
}

function activeChatSession() {
  return state.chatSessions.find((session) => session.id === state.activeChatId) || null;
}

function ensureActiveChatSession() {
  if (!state.chatSessions.length) {
    const now = Date.now();
    const profile = getProfile();
    state.chatSessions = [{
      id: makeChatId(),
      title: chatTitleFromProfile(profile, "新咨询"),
      profile,
      memory: {},
      messages: [],
      analysisSignature: "",
      createdAt: now,
      updatedAt: now
    }];
    state.activeChatId = state.chatSessions[0].id;
    saveChatSessions();
  }
  if (!activeChatSession()) {
    state.activeChatId = state.chatSessions[0].id;
    saveChatSessions();
  }
  return activeChatSession();
}

function renderChatSessions() {
  const list = $("chatSessionList");
  if (!list) return;
  ensureActiveChatSession();
  list.innerHTML = state.chatSessions.map((session) => `
    <div class="chat-session-item ${session.id === state.activeChatId ? "active" : ""}" role="button" tabindex="0" data-chat-id="${escapeHtml(session.id)}" aria-label="打开对话 ${escapeHtml(session.title)}">
      <div>
        <span class="chat-session-title">${escapeHtml(session.title || "新咨询")}</span>
        <span class="chat-session-meta">${escapeHtml(chatSessionMeta(session))}</span>
      </div>
      <button class="chat-session-delete" type="button" data-chat-delete="${escapeHtml(session.id)}" title="删除这个对话" aria-label="删除 ${escapeHtml(session.title || "对话")}">×</button>
    </div>
  `).join("");
  list.querySelectorAll(".chat-session-item").forEach((item) => {
    item.addEventListener("click", (event) => {
      if (event.target.closest(".chat-session-delete")) return;
      switchChatSession(item.dataset.chatId);
    });
    item.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        switchChatSession(item.dataset.chatId);
      }
    });
  });
  list.querySelectorAll(".chat-session-delete").forEach((button) => {
    button.addEventListener("click", (event) => {
      event.stopPropagation();
      deleteChatSession(button.dataset.chatDelete);
    });
  });
  updateChatContextIndicator();
}

function renderConversationMessages(messages = []) {
  const conversation = $("conversation");
  if (!conversation) return;
  conversation.innerHTML = messages.length ? "" : defaultAssistantMessageHtml();
  messages.forEach((message) => addMessage(message.role, message.content, { persist: false }));
  scrollConversationToLatest("auto");
}

function syncActiveChatProfile(changedKeys = []) {
  const session = activeChatSession();
  if (!session) return;
  session.profile = getProfile();
  const hasUsefulProfile = Boolean(session.profile.province || session.profile.score || session.profile.rank || session.profile.major || session.profile.subjects);
  if (hasUsefulProfile && (changedKeys.length || session.title === "新咨询")) {
    session.title = chatTitleFromProfile(session.profile, session.title);
  }
  session.updatedAt = Date.now();
  saveChatSessions();
  renderChatSessions();
}

function createChatSession(options = {}) {
  const now = Date.now();
  const profile = options.profile || {};
  const session = {
    id: makeChatId(),
    title: options.title || chatTitleFromProfile(profile, "新咨询"),
    profile,
    memory: normalizeConversationMemory(options.memory || buildMemoryFromMessages(options.messages || [])),
    messages: normalizeChatMessages(options.messages || []),
    analysisSignature: String(options.analysisSignature || ""),
    createdAt: now,
    updatedAt: now
  };
  state.chatSessions.unshift(session);
  state.activeChatId = session.id;
  saveChatSessions();
  renderChatSessions();
  renderConversationMessages(session.messages);
  return session;
}

function newChatSession() {
  syncActiveChatProfile();
  setProfileForm({});
  saveProfile();
  invalidateDerivedResults(["province", "subjects", "score", "rank", "major", "avoid", "region", "family", "goal"]);
  state.lastProfileSignature = profileSignature();
  createChatSession({ title: "新咨询", profile: {}, messages: [] });
  const input = $("questionInput");
  if (input) input.value = "";
  const counter = document.querySelector(".char-count");
  if (counter) counter.textContent = "0/300";
}

function switchChatSession(id) {
  if (!id || id === state.activeChatId) return;
  syncActiveChatProfile();
  const session = state.chatSessions.find((item) => item.id === id);
  if (!session) return;
  state.activeChatId = session.id;
  setProfileForm(session.profile || {});
  saveProfile();
  invalidateDerivedResults(["province", "subjects", "score", "rank", "major", "avoid", "region", "family", "goal"]);
  state.lastProfileSignature = profileSignature();
  saveChatSessions();
  renderChatSessions();
  renderConversationMessages(session.messages);
}

function deleteChatSession(id) {
  if (!id) return;
  const index = state.chatSessions.findIndex((session) => session.id === id);
  if (index < 0) return;
  const session = state.chatSessions[index];
  const messageCount = normalizeChatMessages(session.messages).length;
  const confirmed = window.confirm(`确定删除“${session.title || "这个对话"}”吗？${messageCount ? `这会删除 ${messageCount} 条消息。` : "这个对话还没有消息。"}其他对话不会受影响。`);
  if (!confirmed) return;
  const deletingActive = state.activeChatId === id;
  state.chatSessions.splice(index, 1);
  if (!state.chatSessions.length) {
    createChatSession({ title: "新咨询", profile: getProfile(), messages: [] });
    return;
  }
  if (deletingActive) {
    const next = state.chatSessions[Math.min(index, state.chatSessions.length - 1)];
    state.activeChatId = next.id;
    setProfileForm(next.profile || {});
    saveProfile();
    invalidateDerivedResults(["province", "subjects", "score", "rank", "major", "avoid", "region", "family", "goal"]);
    state.lastProfileSignature = profileSignature();
    renderConversationMessages(next.messages);
  }
  saveChatSessions();
  renderChatSessions();
}

function readChatHistory() {
  return normalizeChatMessages(activeChatSession()?.messages || []);
}

function currentChatMessages() {
  return readChatHistory();
}

function saveChatHistory(messages) {
  const session = ensureActiveChatSession();
  session.messages = normalizeChatMessages(messages);
  session.updatedAt = Date.now();
  saveChatSessions();
  renderChatSessions();
}

function defaultAssistantMessageHtml() {
  return `
    <div class="assistant-message">
      <strong>志愿顾问</strong>
      <p>你可以像跟真人顾问一样直接说情况：省份、选科、分数或位次、想看的专业方向、地域和家庭偏好。信息不够时我会先追问关键项，不会硬给结论。</p>
    </div>
  `;
}

function persistChatMessage(role, content) {
  const session = ensureActiveChatSession();
  const messages = normalizeChatMessages(session.messages);
  const normalizedContent = role === "assistant" ? stripModelThinking(content) : String(content || "");
  messages.push({ role, content: normalizedContent, ts: Date.now() });
  saveChatHistory(messages);
  session.profile = getProfile();
  if (role === "user") {
    session.memory = mergeConversationMemory(session.memory, extractFromQuestion(normalizedContent));
    session.title = chatTitleFromProfile(session.profile, normalizedContent);
  }
  session.updatedAt = Date.now();
  saveChatSessions();
  renderChatSessions();
}

function scrollConversationToLatest(behavior = "auto") {
  const conversation = $("conversation");
  if (!conversation) return;
  const scroll = () => {
    conversation.scrollTop = conversation.scrollHeight;
  };
  scroll();
  requestAnimationFrame(() => {
    scroll();
    requestAnimationFrame(scroll);
  });
  setTimeout(scroll, 80);
  setTimeout(scroll, 180);
}

function addMessage(role, content, options = {}) {
  const normalizedContent = role === "assistant" ? stripModelThinking(content) : String(content || "");
  const wrapper = document.createElement("div");
  wrapper.className = role === "user" ? "user-message" : "assistant-message";
  wrapper.innerHTML = `<strong>${role === "user" ? "你" : "顾问"}</strong><p>${escapeHtml(normalizedContent)}</p>`;
  $("conversation").appendChild(wrapper);
  scrollConversationToLatest(options.behavior || "auto");
  if (options.persist !== false) {
    persistChatMessage(role, normalizedContent);
  }
  return wrapper;
}

function restoreConversation() {
  state.chatSessions = readChatSessions();
  const savedActive = localStorage.getItem(ACTIVE_CHAT_SESSION_KEY) || "";
  state.activeChatId = state.chatSessions.some((session) => session.id === savedActive)
    ? savedActive
    : state.chatSessions[0]?.id || "";
  ensureActiveChatSession();
  renderChatSessions();
  renderConversationMessages(readChatHistory());
}

function clearChatHistory(options = {}) {
  const session = ensureActiveChatSession();
  const messageCount = normalizeChatMessages(session.messages).length;
  if (!options.skipConfirm && messageCount) {
    const confirmed = window.confirm(`确定清空当前对话吗？这会清空 ${messageCount} 条消息，但不会影响其他对话。`);
    if (!confirmed) return;
  }
  session.messages = [];
  session.memory = {};
  session.updatedAt = Date.now();
  saveChatSessions();
  const conversation = $("conversation");
  if (conversation) {
    conversation.innerHTML = defaultAssistantMessageHtml();
    conversation.scrollTop = 0;
  }
  const input = $("questionInput");
  if (input) input.value = "";
  const counter = document.querySelector(".char-count");
  if (counter) counter.textContent = "0/300";
}

async function refreshPolicy(options = {}) {
  const { province } = getProfile();
  if (!province) {
    state.policy = null;
    updatePolicyPanel(null);
    saveAppState();
    return null;
  }
  const panel = $("policyPanel");
  if (panel && !options.silent) {
    panel.innerHTML = `<p class="loading-line">正在通过独立联网模型检索 ${escapeHtml(province)} 省考试院政策、投档规则和选科要求...</p>`;
  }
  try {
    const cfg = getClientConfig();
    const response = await fetch("/api/policy-insight", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        province,
        api_key: cfg.tavily || undefined,
        ...webSearchRequestFields()
      })
    });
    const policy = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(policy.error || `HTTP ${response.status}`);
    state.policy = policy;
    updatePolicyPanel(policy);
    saveAppState();
    return policy;
  } catch (error) {
    const policy = await fetch(`/api/policy-search?province=${encodeURIComponent(province)}`).then((r) => r.json());
    state.policy = policy;
    updatePolicyPanel(policy);
    if (panel) {
      panel.insertAdjacentHTML("beforeend", `<p class="muted-copy">联网政策核验失败：${escapeHtml(error.message)}。当前只显示本地规则，最终仍要回到省教育考试院官方文件确认。</p>`);
    }
    saveAppState();
    return policy;
  }
}

function updatePolicyPanel(policy) {
  if (!policy) {
    $("policyPanel").textContent = "选择省份后显示。";
    $("policyMetric").textContent = "待识别";
    $("policySub").textContent = "选择省份后自动更新";
    return;
  }
  $("policyMetric").textContent = policy.mode || "待核实";
  $("policySub").textContent = policy.volunteer_count ? `${policy.volunteer_count} 个志愿单位` : "数量待核实";
  const baseRows = [
    ["省份", policy.province || "未填"],
    ["模式", policy.mode || "待核实"],
    ["数量", policy.volunteer_count || "待核实"],
    ["说明", policy.batch_note || "以考试院政策为准"],
    ["可信", policy.confidence_level || "待核实"]
  ].map(([k, v]) => `<div class="info-row"><span>${escapeHtml(k)}</span><div>${escapeHtml(v)}</div></div>`).join("");
  const sections = policy.sections || [];
  const sourceSections = sections.map((section) => {
    const results = section.results || [];
    const rows = results.length
      ? results.map((item) => `
        <div class="campus-result">
          <span class="source-badge ${sourceBadgeClass(item.source_type)}">${escapeHtml(item.source_type || "公开资料")}</span>
          <a href="${escapeHtml(item.url || "#")}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.title || "联网结果")}</a>
          <p>${escapeHtml(item.content || "暂无摘要。")}</p>
        </div>
      `).join("")
      : `<p class="muted-copy">暂无联网结果。请确认已配置联网模型 API 或备用 Tavily Key，或手动搜索：${escapeHtml(section.query || "")}</p>`;
    return `
      <section class="campus-section policy-source-section">
        <h3>${escapeHtml(section.label || "政策来源")}</h3>
        ${rows}
      </section>
    `;
  }).join("");
  $("policyPanel").innerHTML = `
    <div class="policy-summary-grid">${baseRows}</div>
    <button id="refreshPolicyInsightBtn" class="row-action trend-action" type="button">联网核验省政策</button>
    ${sourceSections || `<p class="muted-copy">点击“联网核验省政策”后，通过独立联网模型搜索省教育考试院、招生考试机构和当年正式文件来源。</p>`}
    <p class="campus-disclaimer">政策约束用于确认志愿模式、投档规则和选科要求；最终填报必须以当年省教育考试院正式文件为准。</p>
  `;
  const button = $("refreshPolicyInsightBtn");
  if (button) button.addEventListener("click", () => refreshPolicy());
}

function bindMajorTrendButton() {
  const button = $("refreshMajorTrendBtn");
  if (button) {
    button.addEventListener("click", () => fetchMajorTrend());
  }
}

function renderMajorTrend(data) {
  if (!data) {
    return `<div id="majorTrendBlock" class="trend-block muted-copy">点击“核验国家政策与四年趋势”后，展示教育部专业设置、国家产业规划、部委行业政策和就业信号来源。</div>`;
  }
  const sections = data.sections || [];
  const sectionHtml = sections.map((section) => {
    const results = section.results || [];
    const rows = results.length
      ? results.map((item) => `
        <div class="campus-result">
          <span class="source-badge ${sourceBadgeClass(item.source_type)}">${escapeHtml(item.source_type || "公开资料")}</span>
          <a href="${escapeHtml(item.url || "#")}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.title || "联网结果")}</a>
          <p>${escapeHtml(item.content || "暂无摘要。")}</p>
        </div>
      `).join("")
      : `<p class="muted-copy">暂无联网结果。请确认已配置联网模型 API 或备用 Tavily Key，或手动搜索：${escapeHtml(section.query || "")}</p>`;
    return `
      <section class="campus-section trend-section">
        <h3>${escapeHtml(section.label || "政策趋势")}</h3>
        ${rows}
      </section>
    `;
  }).join("");
  return `
    <div id="majorTrendBlock" class="trend-block">
      <div class="trend-summary">
        <span class="source-badge official">${escapeHtml(data.four_year_window || "未来四年")}</span>
        <p><strong>趋势初判：</strong>${escapeHtml(data.trajectory || "需结合政策来源复核。")}</p>
        <p><strong>观察重点：</strong>${escapeHtml(data.watch_points || "专业目录、产业规划、就业质量报告、区域企业。")}</p>
      </div>
      ${sectionHtml}
      <p class="campus-disclaimer">专业趋势用于判断中长期风险和专业匹配，不改变录取概率优先级。</p>
    </div>
  `;
}

async function fetchMajorTrend(options = {}) {
  const profile = getProfile();
  if (!profile.major) return null;
  const block = $("majorTrendBlock");
  if (block && !options.silent) {
    block.innerHTML = `<p class="loading-line">正在检索教育部、国家/部委政策、人社就业信号和未来四年产业趋势...</p>`;
  }
  try {
    const cfg = getClientConfig();
    const response = await fetch("/api/major-trend", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        major: profile.major,
        profile,
        api_key: cfg.tavily || undefined,
        ...webSearchRequestFields()
      })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
    state.majorTrend = data;
    updateAdiPanel(state.adi);
    renderRecommendations();
    updateDashboard();
    saveAppState();
    return data;
  } catch (error) {
    if (block) {
      block.innerHTML = `<p class="muted-copy">专业趋势核验失败：${escapeHtml(error.message)}。请配置联网模型 API 或备用 Tavily Key；未联网时不能把专业未来走势当成已核验事实。</p>`;
    }
    return null;
  }
}

async function refreshAdi() {
  const profile = getProfile();
  if (!profile.major) {
    state.majorTrend = null;
    state.adi = null;
    updateAdiPanel(null);
    saveAppState();
    return null;
  }
  state.majorTrend = null;
  const params = new URLSearchParams({
    major: profile.major,
    family: profile.family,
    goal: profile.goal
  });
  const adi = await fetch(`/api/adi-assessment?${params.toString()}`).then((r) => r.json());
  state.adi = adi;
  updateAdiPanel(adi);
  saveAppState();
  await fetchMajorTrend({ silent: true });
  return adi;
}

function updateAdiPanel(adi) {
  if (!adi) {
    $("adiPanel").textContent = "输入目标专业后显示。";
    $("adiMetric").textContent = "待评估";
    $("adiSub").textContent = "输入目标专业后评估";
    return;
  }
  const fitScore = pathFitScore(adi);
  $("adiMetric").textContent = fitScore ? `${fitScore}/100` : "-";
  $("adiSub").textContent = adi.name || "专业路径评估";
  const dims = adi.dimensions || {};
  const dimensionText = `路径${dims.paths || "-"} / 可达${dims.reach || "-"} / 纠偏${dims.correct || "-"} / 损失${dims.recover || "-"}`;
  const infoRows = [
    ["方向", adi.name || adi.major || "待评估"],
    ["评分", `${fitScore || "-"}/100`],
    ["公式", "路径宽度25% + 可达性25% + 纠偏能力25% + 损失可控25%"],
    ["四维", dimensionText],
    ["分档", adi.tier || "待核实"],
    ["瓶颈", adi.bottleneck || "待核实"],
    ["路径", adi.path || ""],
    ["需求", adi.demand || ""],
    ["风险", adi.risk || ""],
    ["可信", adi.confidence_level || ""]
  ].map(([k, v]) => `<div class="info-row"><span>${escapeHtml(k)}</span><div>${escapeHtml(v)}</div></div>`).join("");
  $("adiPanel").innerHTML = `
    ${infoRows}
    <button id="refreshMajorTrendBtn" class="row-action trend-action" type="button">核验国家政策与四年趋势</button>
    ${renderMajorTrend(state.majorTrend)}
  `;
  bindMajorTrendButton();
}

function pathFitScore(adi = state.adi) {
  const dims = adi?.dimensions || {};
  const values = [dims.paths, dims.reach, dims.correct, dims.recover].map((value) => Number(value || 0));
  if (values.some((value) => !value)) return 0;
  return Math.round(values.reduce((sum, value) => sum + value, 0) / 20 * 100);
}

function keywordList(value) {
  return String(value || "")
    .split(/[,，、\s/]+/)
    .map((word) => word.trim())
    .filter(Boolean);
}

function mergeKeywordText(existing, next) {
  const words = [...keywordList(existing), ...keywordList(next)];
  return [...new Set(words)].join("、");
}

function appendUniqueText(existing, next) {
  const left = String(existing || "").trim();
  const right = String(next || "").trim();
  if (!right) return left;
  if (!left) return right;
  return left.includes(right) ? left : `${left}；${right}`;
}

function wordsMentioned(text, words) {
  return words
    .map((word) => ({ word, index: String(text || "").indexOf(word) }))
    .filter((item) => item.index >= 0)
    .sort((a, b) => a.index - b.index);
}

function extractNegativeTerms(text) {
  const source = String(text || "");
  const terms = [];
  const addTerm = (word) => {
    const cleaned = String(word || "")
      .replace(/^\d+[.、．\s]*/, "")
      .replace(/专业|方向|学校|院校|城市|地区|这些|这个|那个|均|都|也|全部|一律|坚决|明确/g, "")
      .trim();
    if (cleaned.length >= 2 && !terms.includes(cleaned)) terms.push(cleaned);
  };
  const clauses = source.split(/[。！？!?；;\n]/).filter(Boolean);
  clauses.forEach((clause) => {
    if (!NEGATIVE_PATTERNS.test(clause)) return;
    wordsMentioned(clause, MAJOR_WORDS).forEach((item) => {
      addTerm(item.word);
    });
    const custom = clause.match(/(?:不要|不考虑|不接受|不能接受|排斥|避开|排除|别推|别推荐)([^。！？!?；;，,]{2,18})/);
    if (custom?.[1]) {
      custom[1].split(/[和及、,，/ ]+/).forEach((word) => {
        addTerm(word);
      });
    }
    const suffixCustom = clause.match(/(.{2,80})(?:都不要|均不接受|也不接受|全部不要|一律不要|不要|不接受|不考虑|不能接受)$/);
    if (suffixCustom?.[1]) {
      suffixCustom[1].split(/[和及、,，/ ]+/).forEach((word) => {
        addTerm(word);
      });
    }
  });
  return terms.join("、");
}

function extractRegionPreference(text) {
  const source = String(text || "");
  const terms = [];
  const candidateProvinces = detectCandidateProvinces(source);
  wordsMentioned(source, REGION_WORDS).forEach((item) => {
    if (candidateProvinces.includes(normalizeProvinceName(item.word))) return;
    if (NEGATIVE_PATTERNS.test(source.slice(Math.max(0, item.index - 8), item.index + item.word.length + 8))) return;
    if (!terms.includes(item.word)) terms.push(item.word);
  });
  detectProvinceMentions(source).forEach((hit) => {
    if (candidateProvinces.includes(hit.province)) return;
    if (!terms.includes(hit.province)) terms.push(hit.province);
  });
  return terms.join("、");
}

function extractGoalAndFamily(text) {
  const source = String(text || "");
  const goals = [];
  const family = [];
  wordsMentioned(source, GOAL_WORDS).forEach((item) => {
    if (["普通家庭", "预算普通", "预算有限", "电网", "国家电网", "医生", "教师"].includes(item.word)) {
      if (!family.includes(item.word)) family.push(item.word);
    }
    if (!goals.includes(item.word)) goals.push(item.word);
  });
  return { goal: goals.join("、"), family: family.join("、") };
}

function constraintSummary(profile = getProfile()) {
  const constraints = [];
  if (profile.major) constraints.push(`目标专业/方向：${profile.major}`);
  if (profile.avoid) constraints.push(`硬性排斥：${profile.avoid}。推荐表不得主动推荐这些方向；如本地数据误入，必须标为不符合要求。`);
  if (profile.region) constraints.push(`地域偏好：${profile.region}。本地录取库未完整保存校区位置时，不能假设已满足，必须提示联网核验。`);
  if (profile.family) constraints.push(`家庭/资源约束：${profile.family}`);
  if (profile.goal) constraints.push(`核心目标：${profile.goal}`);
  if (profile.province === "重庆" && profile.batch === "本科批") {
    constraints.push("专业可接受性：重庆普通类本科批按专业平行志愿理解，每个专业+学校志愿本身必须可接受，并检查后续志愿承接。");
  } else if (/不服从调剂|不接受调剂/.test(`${profile.goal || ""} ${profile.avoid || ""}`)) {
    constraints.push("调剂态度：用户不接受或倾向不服从调剂，必须把专业组内不可接受专业、退档风险放到前面说。");
  } else if (/服从调剂|接受调剂/.test(profile.goal || "")) {
    constraints.push("调剂态度：用户可接受调剂，但仍要核验专业组内是否有明显排斥专业。");
  } else {
    constraints.push("调剂态度：未确认。结尾必须追问是否服从调剂、能否接受专业组内其他专业。");
  }
  return constraints.length ? constraints.join("\n") : "用户硬约束：暂未填写。先追问地域、排斥方向、家庭预算、就业/考研目标和是否服从调剂。";
}

function recentConversationForLLM(limit = 24, maxChars = 18000) {
  const source = currentChatMessages().slice(-limit);
  const selected = [];
  let used = 0;
  for (let index = source.length - 1; index >= 0; index -= 1) {
    const message = source[index];
    const cap = message.role === "assistant" ? 3200 : 2200;
    const content = String(message.content || "").slice(0, cap);
    if (!content) continue;
    if (used + content.length > maxChars && selected.length >= 6) break;
    selected.push({ role: message.role, content });
    used += content.length;
  }
  return selected.reverse();
}

function isContextualFollowUp(question, priorMessages = []) {
  if (!priorMessages.length) return false;
  const text = String(question || "").trim();
  if (!text) return false;
  return text.length <= 36 || /^(这个|那个|它|第二个|第三个|上一个|刚才|前面|继续|然后|相比|换一个|还有呢|为什么|怎么说|详细说)/.test(text)
    || /(这个呢|那个呢|怎么样|哪个好|更稳|对比一下|继续说|具体点|你刚才|上面提到)/.test(text);
}

function followUpDirective(question, priorMessages, contextual) {
  const previousUser = [...priorMessages].reverse().find((item) => item.role === "user")?.content || "";
  return contextual
    ? `这是连续追问，不是新咨询。必须沿用上文已经出现的学校、专业、排序和用户约束，先直接回答“${String(question).slice(0, 120)}”所指对象；不要重新自我介绍、不要重写完整报告、不要重复询问已确认信息。若指代仍有两个可能对象，只问一个澄清问题。上一轮用户表达为：${String(previousUser).slice(0, 300)}`
    : "这是本对话中的新问题，但仍要继承已确认档案与硬约束；只有用户明确改口时才覆盖旧信息。";
}

function normalizeConversationMemory(memory = {}) {
  const normalized = {};
  ["province", "provinces", "subjects", "score", "rank", "major", "avoid", "region", "family", "goal"].forEach((key) => {
    const value = String(memory?.[key] || "").trim();
    if (value) normalized[key] = value.slice(0, key === "goal" ? 500 : 160);
  });
  return normalized;
}

function mergeConversationMemory(base = {}, patch = {}) {
  const memory = normalizeConversationMemory(base);
  const next = normalizeConversationMemory(patch);
  ["province", "provinces", "subjects", "score", "rank", "major"].forEach((key) => {
    if (next[key]) memory[key] = next[key];
  });
  ["avoid", "region", "family"].forEach((key) => {
    if (next[key]) memory[key] = mergeKeywordText(memory[key], next[key]);
  });
  if (next.goal) memory.goal = appendUniqueText(memory.goal, next.goal);
  return normalizeConversationMemory(memory);
}

function buildMemoryFromMessages(messages = []) {
  return normalizeChatMessages(messages)
    .filter((message) => message.role === "user")
    .reduce((memory, message) => mergeConversationMemory(memory, extractFromQuestion(message.content || "")), {});
}

function updateActiveConversationMemory(patch = {}) {
  const usefulPatch = normalizeConversationMemory(patch);
  if (!Object.keys(usefulPatch).length) return {};
  const session = ensureActiveChatSession();
  session.memory = mergeConversationMemory(session.memory, usefulPatch);
  session.updatedAt = Date.now();
  saveChatSessions();
  return session.memory;
}

function extractConversationMemory() {
  let memory = normalizeConversationMemory(activeChatSession()?.memory || {});
  currentChatMessages()
    .filter((message) => message.role === "user")
    .slice(-40)
    .forEach((message) => {
      memory = mergeConversationMemory(memory, extractFromQuestion(message.content || ""));
    });
  return memory;
}

function applyConversationMemoryDefaults() {
  const memory = extractConversationMemory();
  const profile = getProfile();
  const changes = [];
  const setIfMissing = (id, key) => {
    if (!memory[key] || profile[key] || !$(id)) return;
    $(id).value = String(memory[key]);
    changes.push(key);
  };
  setIfMissing("provinceInput", "province");
  if (memory.subjects && !profile.subjects) {
    setSubjects(memory.subjects);
    changes.push("subjects");
  }
  setIfMissing("scoreInput", "score");
  setIfMissing("rankInput", "rank");
  setIfMissing("majorInput", "major");
  if (memory.avoid && $("avoidInput")) {
    const merged = mergeKeywordText(profile.avoid, memory.avoid);
    if (merged && merged !== profile.avoid) {
      $("avoidInput").value = merged;
      changes.push("avoid");
    }
  }
  setIfMissing("regionInput", "region");
  setIfMissing("familyInput", "family");
  if (memory.goal && $("goalInput")) {
    const merged = appendUniqueText(profile.goal, memory.goal);
    if (merged && merged !== profile.goal) {
      $("goalInput").value = merged;
      changes.push("goal");
    }
  }
  if (changes.length) {
    handleProfileCommit([...new Set(changes)]);
  }
  updateActiveConversationMemory(memory);
  return memory;
}

function conversationMemoryContext(profile = getProfile()) {
  const memory = extractConversationMemory();
  return [
    "当前对话长期记忆（从最近40条用户消息提取，新的明确表达优先）：",
    `省份/选科/分数/位次：${memory.province || profile.province || "未确认"}；${memory.subjects || profile.subjects || "未确认"}；${memory.score || profile.score || "未确认"}分；位次${memory.rank || profile.rank || "未确认"}`,
    `生源省份分流：${memory.provinces || profile.province || "未确认"}。如果这些是生源省份，必须分省检索；如果只是想去的地区，只作为地域偏好，不得混用。`,
    `目标专业：${memory.major || profile.major || "未确认"}`,
    `硬性排斥：${mergeKeywordText(profile.avoid, memory.avoid) || "未确认"}`,
    `地域偏好：${mergeKeywordText(profile.region, memory.region) || "未确认"}`,
    `家庭/资源：${mergeKeywordText(profile.family, memory.family) || "未确认"}`,
    `核心目标：${appendUniqueText(profile.goal, memory.goal) || "未确认"}`,
    "如果当前用户只问“这个呢/第二个呢/继续/换一个”，也要沿用以上记忆和当前档案，不要重新假设。"
  ].join("\n");
}

function majorTrendScore(item, profile) {
  const itemMajor = String(item.major || "");
  const targetWords = keywordList(profile.major);
  const avoidWords = keywordList(profile.avoid);
  const broadWords = ["理工科", "工科", "理科", "文科", "文史", "综合"];
  const directTargets = targetWords.filter((word) => !broadWords.includes(word) && word.length > 1);
  const highSignal = ["计算机", "软件", "人工智能", "大数据", "电气", "自动化", "电子", "通信", "新能源", "储能", "临床", "口腔"];
  const cautionSignal = ["土木", "材料", "化工", "生物", "环境", "护理"];
  let score = 42;
  let directHit = false;

  directTargets.forEach((word) => {
    if (itemMajor === word || itemMajor.startsWith(word)) {
      score += 28;
      directHit = true;
    } else if (itemMajor.includes(word)) {
      score += 22;
      directHit = true;
    }
  });
  if (directTargets.length > 1 && directTargets.filter((word) => itemMajor.includes(word)).length > 1) score += 8;
  if (!directHit && targetWords.some((word) => ["理工科", "工科"].includes(word)) && highSignal.some((word) => itemMajor.includes(word))) score += 14;
  if (!directHit && targetWords.includes("理科") && ["数学", "统计", "物理", "化学", "生物科学"].some((word) => itemMajor.includes(word))) score += 14;

  if (avoidWords.length && avoidWords.some((word) => itemMajor.includes(word))) score -= 55;

  if (highSignal.some((word) => itemMajor.includes(word))) score += 7;
  if (cautionSignal.some((word) => itemMajor.includes(word))) score -= 10;
  const goalText = `${profile.goal || ""} ${profile.family || ""}`;
  if (goalText.includes("电网") && ["电气", "电力", "自动化"].some((word) => itemMajor.includes(word))) score += 12;
  if (goalText.includes("就业") && highSignal.some((word) => itemMajor.includes(word))) score += 5;
  if (goalText.includes("普通家庭") && cautionSignal.some((word) => itemMajor.includes(word))) score -= 5;

  if (hasTrendSources() && targetWords.some((word) => itemMajor.includes(word))) score += 5;
  const fitScore = pathFitScore();
  if (fitScore) {
    score += Math.max(-8, Math.min(8, (fitScore - 50) / 6));
  }
  return Math.round(Math.max(0, Math.min(100, score)));
}

function slipSafetyScore(slip) {
  const level = String(slip?.level || "");
  if (level === "低") return 92;
  if (level === "中") return 58;
  if (level === "高") return 24;
  return 62;
}

function rankCushionScore(item, profile) {
  const itemRank = toInt(item.rank);
  const userRank = toInt(profile.rank);
  const itemScore = toInt(item.score);
  const userScore = toInt(profile.score);
  if (itemRank && userRank) {
    const ratio = itemRank / Math.max(userRank, 1);
    return Math.round(Math.max(0, Math.min(100, ((ratio - 0.82) / 0.72) * 100)));
  }
  if (itemScore && userScore) {
    return Math.round(Math.max(0, Math.min(100, ((userScore - itemScore + 25) / 70) * 100)));
  }
  return 45;
}

function scoreSegmentCategory(profile, province = profile.province) {
  const subjects = String(profile.subjects || "");
  if (["山东", "浙江", "北京", "天津", "上海", "海南"].includes(province)) return "综合";
  if (subjects.includes("物理")) return "物理类";
  if (subjects.includes("历史")) return "历史类";
  return "";
}

function decorateRecommendationRows(rows, bucket, profile) {
  const decorated = rows.map((item, originalIndex) => {
    const routeRank = toInt(item.user_rank) || profile.rank;
    const prob = estimateProbability(item, bucket, routeRank);
    const trendScore = majorTrendScore(item, profile);
    const routeProfile = { ...profile, rank: routeRank };
    const diff = formatRankDiff(item.rank, routeRank);
    const slip = adjustmentRisk(item, bucket, routeProfile);
    const slipScore = slipSafetyScore(slip);
    const cushionScore = rankCushionScore(item, routeProfile);
    const postgradPriority = Number(item.postgrad_priority_score || 0);
    const composite = (profile.goal || "").includes("保研")
      ? Math.round(postgradPriority * 0.60 + cushionScore * 0.25 + prob.value * 0.15)
      : Math.round(cushionScore * 0.65 + slipScore * 0.25 + prob.value * 0.10);
    return { item, originalIndex, prob, trendScore, diff, slip, slipScore, cushionScore, composite };
  });
  [...decorated]
    .sort((a, b) => b.prob.value - a.prob.value || b.slipScore - a.slipScore || b.trendScore - a.trendScore || a.originalIndex - b.originalIndex)
    .forEach((row, index) => {
      row.probabilityRank = index + 1;
    });
  [...decorated]
    .sort((a, b) => b.composite - a.composite || b.cushionScore - a.cushionScore || b.slipScore - a.slipScore || b.prob.value - a.prob.value || a.originalIndex - b.originalIndex)
    .forEach((row, index) => {
      row.compositeRank = index + 1;
    });
  decorated.sort((a, b) => {
    if (state.rankingMode === "composite") {
      return a.compositeRank - b.compositeRank;
    }
    return a.probabilityRank - b.probabilityRank;
  });
  return decorated;
}

function rowsWithRoute(rows = [], routeData = {}) {
  return rows.map((item) => ({
    ...item,
    province: routeData.province,
    user_rank: routeData.rank || 0,
    rank_source: routeData.rank_source || null,
    province_coverage: routeData.province_coverage || null
  }));
}

function combineRecommendationRoutes(routeResults = []) {
  const first = routeResults[0] || {};
  const combined = {
    ...first,
    rank: first.rank || 0,
    score: first.score || 0,
    rank_source: first.rank_source || null,
    chong: [],
    wen: [],
    bao: [],
    pending_verification: [],
    provisional_buckets: { chong: [], wen: [], bao: [] },
    focus_candidates: [],
    backup: [],
    excluded: [],
    province_routes: routeResults.map((item) => ({
      province: item.province,
      rank: item.rank || 0,
      score: item.score || 0,
      rank_source: item.rank_source || null,
      province_coverage: item.province_coverage || null,
      match_status: item.match_status || "未查询",
      counts: {
        chong: item.chong?.length || 0,
        wen: item.wen?.length || 0,
        bao: item.bao?.length || 0,
        pending_verification: item.pending_verification?.length || 0
      }
    })),
    province_coverages: routeResults.map((item) => item.province_coverage).filter(Boolean),
    query_contexts: routeResults.map((item) => item.query_context).filter(Boolean),
    local_admission_contexts: routeResults.map((item) => item.local_admission_context).filter(Boolean),
    province_policies: routeResults.map((item) => item.policy ? ({ province: item.province, policy: item.policy }) : null).filter(Boolean),
    rank_sources: routeResults.map((item) => item.rank_source).filter(Boolean),
    source_registry: first.source_registry || {},
    policy: first.policy || null
  };
  routeResults.forEach((item) => {
    combined.chong.push(...rowsWithRoute(item.chong || [], item));
    combined.wen.push(...rowsWithRoute(item.wen || [], item));
    combined.bao.push(...rowsWithRoute(item.bao || [], item));
    combined.pending_verification.push(...rowsWithRoute(item.pending_verification || [], item));
    ["chong", "wen", "bao"].forEach((bucket) => {
      combined.provisional_buckets[bucket].push(...rowsWithRoute(item.provisional_buckets?.[bucket] || [], item));
    });
    combined.focus_candidates.push(...rowsWithRoute(item.focus_candidates || [], item));
    combined.backup.push(...rowsWithRoute(item.backup || [], item));
    combined.excluded.push(...rowsWithRoute(item.excluded || [], item));
  });
  combined.focus_candidates = Array.from(
    new Map(combined.focus_candidates.map((item) => [`${item.school}|${item.major}`, item])).values()
  ).slice(0, 15);
  ["chong", "wen", "bao"].forEach((bucket) => {
    combined.provisional_buckets[bucket] = Array.from(
      new Map(combined.provisional_buckets[bucket].map((item) => [`${item.school}|${item.major}`, item])).values()
    );
  });
  if (combined.rank_sources.length && !combined.rank_source) combined.rank_source = combined.rank_sources[0];
  combined.multi_province = routeResults.length > 1;
  return combined;
}

async function fetchRecommendationRoute(profile, province) {
  const params = new URLSearchParams({
    province,
    rank: String(profile.rank || 0),
    score: String(profile.score || 0)
  });
  const segmentCategory = scoreSegmentCategory(profile, province);
  if (segmentCategory) params.set("category", segmentCategory);
  if (profile.major) params.set("keyword", profile.major);
  if (profile.avoid) params.set("avoid", profile.avoid);
  if (profile.batch) params.set("batch", profile.batch);
  if (profile.subjects) params.set("subjects", profile.subjects);
  if (profile.region) params.set("region", profile.region);
  if (profile.budget_level) params.set("budget_level", profile.budget_level);
  if (profile.accept_private) params.set("accept_private", profile.accept_private);
  if (profile.accept_cooperative) params.set("accept_cooperative", profile.accept_cooperative);
  if (profile.goal) params.set("core_goal", profile.goal);
  if (profile.postgrad_intent) params.set("postgrad_intent", profile.postgrad_intent);
  const data = await fetch(`/api/recommend?${params.toString()}`).then((r) => r.json());
  if (data.error) throw new Error(data.error);
  return { ...data, province };
}

async function fetchAdvisorEvidence(options = {}) {
  const profile = getProfile();
  const candidates = advisorEvidenceCandidates(profile);
  if (!candidates.length) {
    state.advisorEvidence = null;
    updateRecommendationSyncUI();
    return null;
  }
  try {
    const cfg = getClientConfig();
    const response = await fetch("/api/advisor-evidence", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        profile,
        candidates,
        api_key: cfg.tavily || undefined,
        ...webSearchRequestFields()
      })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
    state.advisorEvidence = data;
    updateRecommendationSyncUI();
    updateChatContextIndicator();
    saveAppState();
    return data;
  } catch (error) {
    state.advisorEvidence = {
      source_count: 0,
      official_count: 0,
      candidate_count: candidates.length,
      sources: [],
      error: error.message
    };
    if (!options.silent) {
      addMessage("assistant", `候选级联网核验暂未完成：${error.message}。本地录取位次仍可使用，但当年计划、章程和培养方案不能写成已核实。`);
    }
    updateRecommendationSyncUI();
    return null;
  }
}

async function fetchRecommendations(options = {}) {
  const profile = getProfile();
  saveProfile();
  const routes = recommendationProvinceRoutes(profile);
  if (!routes.length || (!profile.rank && !profile.score)) {
    addMessage("assistant", "请至少填写生源省份，并提供位次或分数。位次优先。");
    return null;
  }
  const routeResults = [];
  for (const province of routes) {
    routeResults.push(await fetchRecommendationRoute(profile, province));
  }
  const data = combineRecommendationRoutes(routeResults);
  data.generated_profile_signature = profileSignature(profile);
  state.recommendationRoutes = data.province_routes || [];
  state.scoreSegment = data.rank_source || null;
  state.advisorEvidence = null;
  if (!profile.rank && profile.score) {
    const rankSources = data.rank_sources || [];
    if (rankSources.length) {
      if (rankSources.length === 1 && data.rank) {
        $("rankInput").value = String(data.rank);
        saveProfile();
        syncActiveChatProfile(["rank"]);
      }
      const detail = rankSources
        .map((item) => `${item.province}${item.year}年${item.score}分累计位次${item.cumulative_rank}`)
        .join("；");
      addMessage("assistant", `已按生源省分别用本地最新一分一段表换算：${detail}。同分内部排序无法仅靠一分一段确定，系统按累计人数作保守位次。`);
    } else {
      addMessage("assistant", "本地暂无这些省份的最新一分一段表，当前只能按历史分数做粗略参考。建议补充全省位次，或联网找到省教育考试院最新一分一段表后再复核。");
    }
  }
  state.recommendations = data;
  const bucketRows = (bucket) => data.provisional_buckets?.[bucket]?.length ? data.provisional_buckets[bucket] : (data[bucket] || []);
  const preferredBucket = options.preferMatch && bucketRows("wen").length
    ? "wen"
    : (bucketRows(state.activeBucket).length ? state.activeBucket : (["wen", "chong", "bao", "pending_verification"].find((bucket) => bucketRows(bucket).length) || "wen"));
  state.activeBucket = preferredBucket;
  const mainTotal = (data.chong?.length || 0) + (data.wen?.length || 0) + (data.bao?.length || 0);
  const pendingTotal = data.pending_verification?.length || 0;
  const total = mainTotal + pendingTotal;
  $("dataMetric").textContent = String(total);
  if (pendingTotal) {
    addMessage("assistant", `本次得到 ${total} 个历史候选，其中 ${pendingTotal} 个仍缺当年计划、校区、学费或选科等证据。它们会保留在原冲/匹配/保底分档供比较，同时标记“待核验”；深度报告仍不会把未核验项当作可交付结论。`);
  }
  renderRecommendations();
  renderSources();
  syncRecommendationControls();
  updateDashboard();
  state.lastProfileSignature = profileSignature();
  saveAppState();
  return data;
}

function renderRecommendations() {
  updateRecommendationBucketCounts();
  updateRecommendationSyncUI();
  updateRankingHint();
  const rows = recommendationBucketRows(state.activeBucket);
  if (!rows.length) {
    state.renderedRecommendationRows = [];
    const keyword = state.recommendations.query_keyword || getProfile().major || "";
    const expandedKeywords = (state.recommendations.expanded_keywords || []).slice(0, 10).join("、");
    const avoidKeywords = (state.recommendations.avoid_keywords || []).slice(0, 10).join("、");
    const emptyMessage = state.recommendations.match_status === "no_keyword_match"
      ? `本地录取库已按“${keyword}”及相关词${expandedKeywords ? `（${expandedKeywords}）` : ""}检索${avoidKeywords ? `，并排除“${avoidKeywords}”` : ""}，但当前分档暂无匹配。可以放宽分数/位次区间，或到院校官网手动复核当年招生计划。`
      : "当前分档暂无数据。换专业关键词、补充位次，或放宽条件后再试。";
    $("recommendRows").innerHTML = `<tr><td colspan="12" class="empty-cell">${escapeHtml(emptyMessage)}</td></tr>`;
    return;
  }
  const profile = getProfile();
  const rankedRows = decorateRecommendationRows(rows, state.activeBucket, profile);
  const visibleRows = rankedRows.slice(0, 40);
  state.renderedRecommendationRows = visibleRows;
  $("recommendRows").innerHTML = visibleRows.map((row, index) => {
    const item = row.item;
    return `
    <tr>
      <td>${item.province ? `<span class="province-tag">${escapeHtml(item.province)}</span>` : ""}${escapeHtml(item.school)}</td>
      <td>${escapeHtml(item.major)}<small class="score-detail">${escapeHtml(item.major_match_label || "待判定")}${item.is_major_category ? ` · 分流${escapeHtml(item.diversion_risk_level || "unknown")}` : ""}</small></td>
      <td><span class="rank-chip">${row.probabilityRank}</span></td>
      <td><span class="rank-chip composite">${row.compositeRank}</span><small class="score-detail">安全${row.composite} · 余量${row.cushionScore} · 调剂${row.slipScore}</small></td>
      <td>${escapeHtml(item.year)}</td>
      <td>${escapeHtml(item.score || "-")}</td>
      <td>${escapeHtml(item.rank || "-")}</td>
      <td><span class="prob-pill ${row.prob.cls}">${row.prob.value}%</span></td>
      <td class="${row.diff.className}">${escapeHtml(row.diff.text)}</td>
      <td><span class="slip-pill ${row.slip.className}">${escapeHtml(row.slip.level)}</span><small class="slip-detail">${escapeHtml(row.slip.text)} · ${escapeHtml(row.slip.detail)}</small></td>
      <td><strong>${Math.round(Number(item.evidence_completeness || 0) * 100)}%</strong><small class="score-detail">${item.candidate_status === "pending_verification" ? "待核验" : "主推荐池"} · ${escapeHtml(item.source_type || "本地历史库")}</small></td>
      <td>
        <div class="row-actions">
          <button class="row-action official-site-action" type="button" data-index="${index}" title="点击后查找并打开该院校官网或本科招生网">官网</button>
          <button class="row-action campus-action" type="button" data-index="${index}" title="宿舍直接读取本地数据库；招生计划、章程、培养方案等字段按需联网核验">核验</button>
        </div>
      </td>
    </tr>
  `;
  }).join("");
  bindCampusButtons();
  const showAllBtn = $("showAllRecommendBtn");
  if (showAllBtn) {
    showAllBtn.textContent = `查看当前分档全部候选（${rankedRows.length}）`;
  }
  renderIcons();
}

function openAllCandidatesDialog() {
  const dialog = $("allCandidatesDialog");
  const rows = recommendationBucketRows(state.activeBucket);
  const bucketLabels = { chong: "冲刺", wen: "匹配", bao: "保底", pending_verification: "待核验" };
  const rankedRows = decorateRecommendationRows(rows, state.activeBucket, getProfile());
  setText("allCandidatesTitle", `${bucketLabels[state.activeBucket] || "当前分档"} · 全部候选`);
  setText("allCandidatesSummary", `共 ${rankedRows.length} 个候选，按当前${state.rankingMode === "composite" ? "防滑档" : "概率"}顺序展示。`);
  $("allCandidatesRows").innerHTML = rankedRows.length ? rankedRows.map((row, index) => {
    const item = row.item;
    return `<tr>
      <td>${index + 1}</td>
      <td><strong>${escapeHtml(item.school || "—")}</strong></td>
      <td>${escapeHtml(item.major || "—")}</td>
      <td>${escapeHtml(item.rank || "—")}</td>
      <td><span class="prob-pill ${row.prob.cls}">${row.prob.value}%</span></td>
      <td>${escapeHtml(item.major_match_label || item.match_type || "待判定")}</td>
      <td>${Math.round(Number(item.evidence_completeness || 0) * 100)}%</td>
      <td>${item.candidate_status === "pending_verification" ? "待核验" : "当前分档"}</td>
    </tr>`;
  }).join("") : `<tr><td colspan="8" class="empty-cell">当前分档暂无候选。</td></tr>`;
  if (typeof dialog.showModal === "function") dialog.showModal();
}

function renderSources() {
  const registry = state.recommendations.source_registry || {};
  const sample = [
    ...recommendationBucketRows("chong"),
    ...recommendationBucketRows("wen"),
    ...recommendationBucketRows("bao")
  ].slice(0, 8);
  const campusSections = state.campusInsight?.sections || [];
  const campusSourceCount = campusSections.reduce((sum, section) => sum + (section.results?.length || 0), 0);
  const segments = (state.recommendations.rank_sources || []).length
    ? state.recommendations.rank_sources
    : [state.scoreSegment || state.recommendations.rank_source].filter(Boolean);
  const coverages = (state.recommendations.province_coverages || []).length
    ? state.recommendations.province_coverages
    : [state.recommendations.province_coverage].filter(Boolean);
  const blocks = [
    `<div class="source-item"><strong>本地录取数据库</strong><p>状态：${escapeHtml(registry.status || "available")}；更新时间：${escapeHtml(registry.updated_at || "未知")}；可信等级：${escapeHtml(registry.confidence_level || "历史数据参考")}。本地库用于估算录取概率，不代表当年结果。</p></div>`,
    `<div class="source-item"><strong>本地宿舍与联网核验来源</strong><p>${campusSourceCount ? `已读取本地宿舍资料并检索到 ${campusSourceCount} 条公开来源线索，详见下方“院校来源核验”。` : "不会自动批量联网核验全部候选。宿舍与校内设施直接读取本地数据库；招生计划、章程、评价和周边企业仍需链接来源。"}</p></div>`,
    `<div class="source-item"><strong>最终复核口径</strong><p>最终填报以省教育考试院、院校招生网、当年招生章程和官方招生计划为准；系统输出只做辅助决策留痕。</p></div>`
  ];
  coverages.slice().reverse().forEach((coverage) => {
    if (!coverage?.province) return;
    const years = (coverage.years || []).map((item) => `${item.year}年${item.rows}条`).join("，") || "暂无";
    blocks.splice(1, 0, `<div class="source-item"><strong>${escapeHtml(coverage.province)}本省覆盖检查</strong><p>覆盖等级：${escapeHtml(coverage.confidence_level || "待核验")}；总记录 ${escapeHtml(coverage.total_rows || 0)} 条，可用位次记录 ${escapeHtml(coverage.usable_rank_rows || 0)} 条；年份：${escapeHtml(years)}。${escapeHtml(coverage.note || "")}</p></div>`);
  });
  segments.slice().reverse().forEach((segment) => {
    blocks.splice(1, 0, `<div class="source-item"><strong>${escapeHtml(segment.province || "")}本地一分一段表</strong><p>${escapeHtml(segment.province)} ${escapeHtml(segment.year)} 年 ${escapeHtml(segment.category)}：${escapeHtml(segment.score)} 分，本段 ${escapeHtml(segment.same_score_count)} 人，累计位次 ${escapeHtml(segment.cumulative_rank)}。来源：${segment.source_url ? `<a href="${escapeHtml(segment.source_url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(segment.source_type || "官方一分一段表")}</a>` : escapeHtml(segment.source_type || "官方一分一段表")}。${escapeHtml(segment.note || "")}</p></div>`);
  });
  sample.forEach((item) => {
    blocks.push(`<div class="source-item"><strong>${escapeHtml(item.school)} ${escapeHtml(item.major)}</strong><p>${escapeHtml(item.year)} 年，来源文件：${escapeHtml(item.source_file || "admission_clean.db")}。${escapeHtml(item.risk_note || "历史数据仅供参考。")}</p></div>`);
  });
  $("sourceList").innerHTML = blocks.join("");
}

function bindCampusButtons() {
  document.querySelectorAll(".official-site-action").forEach((button) => {
    button.addEventListener("click", () => {
      const index = Number(button.dataset.index || 0);
      const item = state.renderedRecommendationRows[index]?.item;
      if (item) openSchoolOfficialSite(item, button);
    });
  });
  document.querySelectorAll(".campus-action").forEach((button) => {
    button.addEventListener("click", () => {
      const index = Number(button.dataset.index || 0);
      const item = state.renderedRecommendationRows[index]?.item;
      if (item) fetchCampusInsight(item);
    });
  });
}

function advisorFollowUpContext(profile) {
  const missing = [];
  if (!profile.province) missing.push("省份");
  if (!profile.subjects) missing.push("选科");
  if (!profile.score && !profile.rank) {
    missing.push("分数或全省位次");
  } else if (!profile.rank) {
    missing.push("全省位次");
  }
  if (!profile.major) missing.push("目标专业或专业大方向");
  if (!profile.goal) missing.push("核心目标：就业、考研、城市发展或稳录取");
  if (!profile.region) missing.push("地域偏好和是否接受省外");
  if (!profile.family) missing.push("家庭预算、读研承受能力或资源约束");
  if (!profile.avoid) missing.push("排斥方向或不能接受的专业");

  const displayCounts = recommendationCounts();
  const totalRecommendations = displayCounts.chong + displayCounts.wen + displayCounts.bao;
  const routes = state.recommendations.province_routes || [];
  const lines = [
    "本轮回复策略：像真人顾问一样接着上文追问，不要每次重写完整报告。",
    `用户硬约束摘要：\n${constraintSummary(profile)}`,
    routes.length > 1
      ? `本轮已按生源省份分别检索：${routes.map((item) => item.province).join("、")}。回答时必须分省说明，不要混成一个结论。`
      : "本轮按单一生源省检索。如果用户同时说多个生源省，应分省查询；如果只是想去某地，只能作为地域偏好。",
    missing.length
      ? `当前档案缺口：${missing.slice(0, 6).join("、")}。结尾优先追问其中最影响录取概率的2到3项。`
      : "当前档案基本完整。结尾可以追问是否要缩小城市、学校层次、专业方向或保底比例。",
    totalRecommendations
      ? `本地录取库已有${totalRecommendations}条候选。回答时先谈录取概率和位次差，再谈专业、城市和生活参考。`
      : "本地录取库暂未形成候选。不要假装已有确定院校名单，先说明需要补齐位次、专业词或重新查询。"
  ];
  return lines.join("\n");
}

function preferredOfficialUrl(data) {
  return data?.admission_site?.url || data?.best?.url || data?.homepage?.url || data?.fallback_search_url || "";
}

async function fetchSchoolOfficialSite(school) {
  const key = String(school || "").trim();
  if (!key) throw new Error("缺少院校名称");
  if (state.schoolOfficialSites[key]) return state.schoolOfficialSites[key];
  const cfg = getClientConfig();
  const response = await fetch("/api/school-official-site", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      school: key,
      api_key: cfg.tavily || undefined,
      ...webSearchRequestFields()
    })
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
  state.schoolOfficialSites[key] = data;
  saveAppState();
  return data;
}

async function openSchoolOfficialSite(item, button) {
  const school = item?.school || "";
  if (!school) return;
  const popup = window.open("about:blank", "_blank");
  if (popup) popup.opener = null;
  const originalText = button?.textContent || "官网";
  if (button) {
    button.textContent = "查找中";
    button.disabled = true;
  }
  try {
    const data = await fetchSchoolOfficialSite(school);
    const url = preferredOfficialUrl(data);
    if (!url) throw new Error("未找到可打开的官网入口");
    if (popup) {
      popup.location.href = url;
    } else {
      window.open(url, "_blank", "noopener,noreferrer");
    }
    const sourceText = data.found ? "已尝试打开学校官网/招生网候选入口，请核对页面备案主体和学校名称。" : "未自动识别官方入口，已打开官网搜索页，请优先选择学校官网或本科招生网。";
    addMessage("assistant", `${school}：${sourceText}`);
    renderSources();
  } catch (error) {
    if (popup) popup.close();
    addMessage("assistant", `${school} 官网入口查找失败：${error.message}。可以先点击“核验”拉取来源，或手动搜索学校官网/本科招生网。`);
  } finally {
    if (button) {
      button.textContent = originalText;
      button.disabled = false;
    }
  }
}

async function fetchCampusInsight(item) {
  const panel = $("campusInsight");
  if (!panel) return;
  const profile = getProfile();
  panel.innerHTML = `<p class="loading-line">正在从本地数据库读取 ${escapeHtml(item.school)} 的宿舍条件，并执行不含宿舍的候选级来源检索...</p>`;
  try {
    const cfg = getClientConfig();
    const response = await fetch("/api/evidence-collect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        candidate: item,
        profile,
        api_key: cfg.tavily || undefined,
        ...webSearchRequestFields()
      })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
    const evidence = data.evidence || [];
    const localLiving = data.local_living_profile || {};
    const localDormSection = {
      key: "local_dorm",
      label: "宿舍与校内设施（本地数据库）",
      query: localLiving.message || "本地宿舍资料库暂未收录；系统不会为宿舍信息自动联网搜索。",
      results: (localLiving.variants || []).map((record) => ({
        title: [record.source_school_name, record.batch_level, record.gradient].filter(Boolean).join("｜"),
        url: "",
        content: [record.dorm_condition, record.campus_facilities ? `校内设施：${record.campus_facilities}` : ""].filter(Boolean).join("；"),
        source_type: "本地表格导入"
      }))
    };
    state.campusInsight = {
      school: data.school,
      major: data.major,
      confidence_level: localLiving.found
        ? `宿舍已命中本地库；另有 ${data.official_count || 0} 条 S/A 级来源`
        : (data.status === "verified" ? `已取得 ${data.official_count} 条 S/A 级来源` : "待核验"),
      local_living_profile: localLiving,
      sections: [localDormSection, {
        key: "candidate_evidence",
        label: "候选级证据链（不含宿舍搜索）",
        query: (data.queries || []).join("；"),
        results: evidence.map((source) => ({
          title: `[${source.source_grade}] ${source.title}`,
          url: source.url,
          content: source.excerpt,
          source_type: `${source.source_grade}级｜${source.source_type}`
        }))
      }]
    };
    renderCampusInsight(state.campusInsight);
    renderSources();
    updateDashboard();
    saveAppState();
    setActiveCategory("verify");
  } catch (error) {
    panel.innerHTML = `<p class="muted-copy">候选来源核验失败：${escapeHtml(error.message)}。宿舍条件已改为读取本地数据库，不依赖联网；其他最新信息仍需配置独立联网模型 API 或备用 Tavily Key。</p>`;
  }
}

function sourceBadgeClass(type) {
  if (["官方", "教育部", "国家", "部委", "人社"].some((word) => (type || "").includes(word))) return "official";
  if ((type || "").includes("口碑") || (type || "").includes("社媒")) return "social";
  return "";
}

function renderCampusInsight(data) {
  const panel = $("campusInsight");
  if (!panel) return;
  const sections = data.sections || [];
  const official = data.official_site || {};
  const officialUrl = preferredOfficialUrl(official);
  const officialBlock = officialUrl ? `
    <div class="official-site-card">
      <span class="source-badge official">${official.found ? "官方入口候选" : "官网搜索页"}</span>
      <div>
        <strong>${escapeHtml(official.found ? "先打开学校官网/本科招生网" : "未自动识别，先打开搜索页")}</strong>
        <p>${escapeHtml(official.message || "请优先核对学校官网、招生章程和招生计划。")}</p>
      </div>
      <a class="row-action official-link" href="${escapeHtml(officialUrl)}" target="_blank" rel="noopener noreferrer">打开</a>
    </div>
  ` : "";
  const sectionHtml = sections.map((section) => {
    const results = section.results || [];
    const rows = results.length
      ? results.map((item) => `
        <div class="campus-result">
          <span class="source-badge ${sourceBadgeClass(item.source_type)}">${escapeHtml(item.source_type || "公开网页")}</span>
          ${item.url
            ? `<a href="${escapeHtml(item.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(item.title || "联网结果")}</a>`
            : `<strong>${escapeHtml(item.title || "本地资料")}</strong>`}
          <p>${escapeHtml(item.content || "暂无摘要。")}</p>
        </div>
      `).join("")
      : `<p class="muted-copy">暂无联网结果。可尝试配置联网模型 API 或备用 Tavily Key，或手动搜索：${escapeHtml(section.query || "")}</p>`;
    return `
      <section class="campus-section">
        <h3>${escapeHtml(section.label || "参考信息")}</h3>
        ${rows}
      </section>
    `;
  }).join("");
  panel.innerHTML = `
    <div class="campus-title">
      <div>
        <strong>${escapeHtml(data.school || "院校参考信息")}</strong>
        <small>${escapeHtml(data.major || "专业不限")}</small>
      </div>
      <span class="source-badge">${escapeHtml(data.confidence_level || "需复核")}</span>
    </div>
    ${officialBlock}
    ${sectionHtml}
    <p class="campus-disclaimer">录取概率来自本地历史库；宿舍与校内设施来自本地导入表格，不再联网搜索，入学当年仍以学校通知为准。其他联网来源用于核验最新招生计划、官方章程和城市机会。</p>
  `;
}

function dataContext(profile) {
  const bucketText = (name, label) => {
    const rows = recommendationBucketRows(name);
    if (!rows.length) return `${label}: 暂无\n`;
    return `${label}:\n` + rows.slice(0, 10).map((item) => `- [${item.province || profile.province || "未标省"}] ${item.school} ${item.major} ${item.year}年 ${item.score || "?"}分 位次${item.rank || "?"} 用户位次${item.user_rank || profile.rank || "?"} 来源${item.source_type || "本地数据库"}`).join("\n") + "\n";
  };
  const routeSummary = (state.recommendations.province_routes || []).map((route) => {
    const counts = route.counts || {};
    return `${route.province}: 位次${route.rank || "未换算"}，冲${counts.chong || 0}/稳${counts.wen || 0}/保${counts.bao || 0}，匹配状态${route.match_status || "未查询"}`;
  }).join("；") || "未分流";
  const coverageSummary = (state.recommendations.province_coverages || []).map((coverage) => {
    const years = (coverage.years || []).map((item) => `${item.year}:${item.rows}`).join("/");
    return `${coverage.province}: 覆盖${coverage.confidence_level || "待核验"}，总${coverage.total_rows || 0}，可用位次${coverage.usable_rank_rows || 0}${years ? `，年份${years}` : ""}`;
  }).join("；");
  const policySummary = (state.recommendations.province_policies || []).map((item) => {
    const policy = item.policy || {};
    return `${item.province}: ${policy.mode || "政策待识别"}，志愿数${policy.volunteer_count || "待核实"}，风险${policy.risk || policy.note || "需按考试院复核"}`;
  }).join("；");
  const localContexts = state.recommendations.local_admission_contexts?.length
    ? state.recommendations.local_admission_contexts
    : [state.recommendations.local_admission_context].filter(Boolean);
  const localAdmissionSummary = localContexts.map((item) => {
    if (!item?.available) return `${item?.province || profile.province || "当前省份"}: 本地专业位次数据不可用（${item?.reason || "原因未标注"}）`;
    const sources = (item.source_files || []).map((source) => `${source.source_file}(${source.rows}条)`).join("；") || "admission_clean.db";
    const examples = (item.samples || []).slice(0, 12).map((row) =>
      `- ${row.school_name}｜${row.major_name}｜${row.year}年最低分${row.score || "?"}｜最低位次${row.rank || "?"}｜院校所在地${row.school_province || "待补"}`
    ).join("\n");
    return [
      `${item.province}: local_admission_context available=true；最新专业级年份=${item.latest_year}；当前科类/批次专业记录=${item.major_rows}条；目标专业命中=${item.matching_major_rows}条；目标地域=${item.target_region || "未限定"}；目标地域全部专业记录=${item.target_region_rows || 0}条；目标专业与目标地域同时命中=${item.matching_target_region_rows || 0}条。`,
      `本地来源=${sources}。这些是历史最低分/位次，可用于筛选但不构成录取承诺。`,
      examples ? `靠近用户位次的本地记录：\n${examples}` : "本次筛选没有示例记录，应说明具体筛选条件过窄，不能说本地没有整张表。"
    ].join("\n");
  }).join("\n");
  return [
    `学生档案: ${JSON.stringify(profile, null, 2)}`,
    `用户硬约束:\n${constraintSummary(profile)}`,
    `生源省份分流检索: ${routeSummary}。如果用户说的是想去的目标地区，不得把目标地区当成生源省份；只能作为地域偏好和院校核验线索。`,
    `推荐实际查询口径: ${JSON.stringify(state.recommendations.query_contexts || state.recommendations.query_context || {}, null, 2)}。咨询和推荐必须共用这里的科类、批次、位次、专业、排斥项与地域条件。`,
    `推荐接口约束执行: 排斥关键词=${(state.recommendations.avoid_keywords || []).join("、") || "无"}；匹配状态=${state.recommendations.match_status || "未查询"}；注意：排斥方向是硬过滤，不能在建议中重新推荐。`,
    `本省/分省本地库覆盖: ${coverageSummary || JSON.stringify(state.recommendations.province_coverage || {}, null, 2)}。如果 confidence_level 为“低”，必须明确说明本地库不足，不能把空结果解释成没有学校，只能提示联网/官方表复核。`,
    `本地专业录取位次硬事实（local_admission_context）:\n${localAdmissionSummary || "本次尚未生成；不得据此自行断言本地没有2025专业位次表。"}`,
    `政策: ${policySummary || JSON.stringify(state.policy || {}, null, 2)}`,
    `路径适配评分: ${JSON.stringify(state.adi || {}, null, 2)}`,
    `专业政策与四年趋势: ${JSON.stringify(state.majorTrend || {}, null, 2)}`,
    advisorEvidenceContext(),
    `排序口径: 概率优先是主排序；防滑档优先排序先看位次余量和调剂风险，再参考录取概率，只作第二视角。`,
    `院校环境参考: ${JSON.stringify(state.campusInsight || {}, null, 2)}`,
    bucketText("chong", "冲刺参考"),
    bucketText("wen", "匹配参考"),
    bucketText("bao", "保底参考"),
    bucketText("pending_verification", "待核验候选（已命中本地历史位次，但因计划/校区/学费/选科等字段未齐，不能混入主表）")
  ].join("\n");
}

function guardLocalAdmissionClaim(reply, context = {}) {
  const text = String(reply || "").trim();
  if (!text || !context?.available || Number(context.latest_year || 0) < 2025) return text;
  const denialPattern = /(没有|暂无|缺少|未掌握|手头没有|没找到|无法获得)/;
  const subjectPattern = /(2025|专业录取|最低位次|录取位次表)/;
  const parts = text.match(/[^。！？\n]+[。！？]?|\n+/g) || [text];
  const hadFalseDenial = parts.some((part) => denialPattern.test(part) && subjectPattern.test(part));
  if (!hadFalseDenial) return text;
  const cleaned = parts
    .filter((part) => !(denialPattern.test(part) && subjectPattern.test(part)))
    .join("")
    .trim();
  const regionFact = context.target_region
    ? `，其中“${context.target_region}”目标地域记录${context.target_region_rows || 0}条、目标专业与地域同时命中${context.matching_target_region_rows || 0}条`
    : "";
  const correction = `先纠正数据前提：本地数据库已收录${context.province || "当前省份"}${context.latest_year}年专业级最低分与最低位次，当前科类/批次共${context.major_rows || 0}条，目标专业命中${context.matching_major_rows || 0}条${regionFact}。这些历史数据可用于筛选，但不代表当年录取承诺。`;
  return `${correction}\n\n${cleaned || "下面应直接结合本地候选逐项分析。"}`;
}

function guardRecommendationNarrative(reply) {
  const text = String(reply || "").trim();
  if (!text) return text;
  const allowedSchools = new Set(
    ["chong", "wen", "bao", "pending_verification"]
      .flatMap((bucket) => recommendationBucketRows(bucket))
      .map((item) => String(item.school || item.school_name || "").trim())
      .filter(Boolean)
  );
  if (!allowedSchools.size) return text;
  let removed = 0;
  const genericSchoolPhrases = new Set(["目标大学", "普通大学", "综合大学", "公办大学", "民办大学", "职业技术学院"]);
  const unsupportedRankPattern = /(大多|普遍|通常|集中|一般).{0,30}(最低位次|录取位次|分数线)|(?:最低位次|录取位次).{0,20}(?:到|至|—|-|~)\s*\d{3,7}/;
  const kept = text.split("\n").filter((line) => {
    const schoolMentions = line.match(/[\u4e00-\u9fff·]{2,28}(?:大学|学院)/g) || [];
    const unknownSchool = schoolMentions.some((mention) => {
      if (genericSchoolPhrases.has(mention)) return false;
      return !Array.from(allowedSchools).some((school) => mention.includes(school) || school.includes(mention));
    });
    const unsupportedRank = unsupportedRankPattern.test(line)
      && !Array.from(allowedSchools).some((school) => line.includes(school));
    if (unknownSchool || unsupportedRank) removed += 1;
    return !unknownSchool && !unsupportedRank;
  });
  const cleaned = kept.join("\n").replace(/\n{3,}/g, "\n\n").trim();
  return removed
    ? `${cleaned}\n\n（系统已自动剔除未进入推荐页候选池的院校举例，或缺少对应本地记录的位次概括。）`
    : cleaned;
}

async function runIntegratedAnalysis(question = "", options = {}) {
  saveProfile();
  const ask = question || "请根据当前档案给出志愿填报综合分析。";
  const priorMessages = currentChatMessages();
  const contextualFollowUp = isContextualFollowUp(ask, priorMessages) && !options.profileChanges?.length;
  addMessage("user", ask);
  applyConversationMemoryDefaults();
  const pendingText = contextualFollowUp
    ? "我会接着上面的对象和约束回答，不重新起一份分析。"
    : options.profileChanges?.length
    ? "我看到这次信息有更新，先按新档案重新查一遍政策、专业风险和录取库。"
    : "我先帮你把政策、专业风险和录取库重新过一遍，稍等。";
  const pendingMessage = addMessage("assistant", pendingText, { persist: false });
  try {
    const currentSignature = profileSignature();
    const recommendationMatchesProfile = state.recommendations.generated_profile_signature === currentSignature;
    const needsFreshWeb = /最新|联网|来源|官网|招生计划|招生章程|培养方案|今年|2026|政策|就业/.test(ask);
    const canReuseCurrentAnalysis = contextualFollowUp
      && Boolean(state.recommendations.source_registry)
      && recommendationMatchesProfile;
    if (!canReuseCurrentAnalysis) {
      await refreshPolicy();
      await refreshAdi();
      await fetchRecommendations({ preferMatch: true });
      await fetchAdvisorEvidence({ silent: true });
    } else if (needsFreshWeb) {
      await refreshPolicy({ silent: true });
      await fetchMajorTrend({ silent: true });
      await fetchAdvisorEvidence({ silent: true });
    } else if (!state.advisorEvidence) {
      await fetchAdvisorEvidence({ silent: true });
    }
    const profile = getProfile();
    const context = dataContext(profile);
    const followUpContext = advisorFollowUpContext(profile);
    const memoryContext = conversationMemoryContext(profile);
    const recentMessages = recentConversationForLLM();
    const rawReply = await callLLM([
      { role: "system", content: ADVISOR_PROMPT },
      { role: "system", content: followUpContext },
      { role: "system", content: memoryContext },
      { role: "system", content: `必须遵守用户硬约束，新的用户要求优先级高于旧对话。尤其是“不要/不考虑/不接受/排斥/避开”的专业、项目、城市或费用类型，不能继续推荐；宿舍与校内设施只使用本地数据库，未收录则标为本地暂无；地域、校区和周边企业不足时标为待联网核验。\n${constraintSummary(profile)}` },
      { role: "system", content: "候选名单由系统固定生成。你只能解释结构化上下文中的冲刺、匹配、保底和待核验候选，不得新增、替换或臆测任何学校与专业。政策、2026招生计划、章程、选科和培养方案等时效性结论，优先使用联网来源；有来源时至少引用3个URL，并明确它们只用于核验，不能覆盖本地历史录取位次。" },
      { role: "system", content: consultationCandidateFormatRule(profile) },
      { role: "system", content: `以下是系统检索到的结构化数据，只能基于这些数据和明确标注的公开信息给具体分数位次：\n${context}` },
      { role: "system", content: followUpDirective(ask, priorMessages, contextualFollowUp) },
      ...recentMessages
    ]);
    let reply = guardLocalAdmissionClaim(rawReply, state.recommendations.local_admission_context || {});
    reply = guardRecommendationNarrative(reply);
    reply = repairNamelessCandidateBlocks(reply, profile);
    const includeBridge = !contextualFollowUp || options.profileChanges?.length || /推荐|冲刺|匹配|保底|名单|方案|学校|院校/.test(ask);
    if (includeBridge) {
      reply = `${recommendationBridgeText(profile)}\n\n${reply}`;
    }
    state.advisorAnalysisSignature = recommendationSignature();
    const session = activeChatSession();
    if (session) session.analysisSignature = state.advisorAnalysisSignature;
    updateRecommendationSyncUI();
    saveAppState();
    saveChatSessions();
    pendingMessage.remove();
    addMessage("assistant", reply || "云端模型未返回内容。");
  } catch (error) {
    pendingMessage.remove();
    const fallback = error.message === "云端 API 未配置"
      ? "我已经把本地政策、专业风险和录取数据刷新了，但要继续做完整对话分析，需要先配置云端 API。右上角 API 设置里填 Key 和模型名就可以。"
      : `这次没有连上云端模型：${error.message}。档案和本地数据没有丢，可以检查 API 或网络后继续问。`;
    const hasCandidates = Object.values(recommendationCounts()).some(Boolean);
    const bridgedFallback = hasCandidates ? `${recommendationBridgeText(getProfile())}\n\n${fallback}` : fallback;
    if (hasCandidates) {
      state.advisorAnalysisSignature = recommendationSignature();
      updateRecommendationSyncUI();
      saveAppState();
    }
    addMessage("assistant", bridgedFallback);
  }
}

async function sendFreeQuestion() {
  if (state.chatBusy) return;
  const text = $("questionInput").value.trim();
  if (!text) return;
  $("questionInput").value = "";
  const counter = document.querySelector(".char-count");
  if (counter) counter.textContent = "0/300";
  const extracted = extractFromQuestion(text);
  const profileChanges = applyExtracted(extracted);
  state.chatBusy = true;
  $("sendQuestionBtn").disabled = true;
  $("sendQuestionBtn").textContent = "思考中…";
  $("questionInput").disabled = true;
  updateChatContextIndicator();
  try {
    await runIntegratedAnalysis(text, { profileChanges });
  } finally {
    state.chatBusy = false;
    $("sendQuestionBtn").disabled = false;
    $("sendQuestionBtn").textContent = "发送";
    $("questionInput").disabled = false;
    $("questionInput").focus();
    updateChatContextIndicator();
  }
}

function extractFromQuestion(text) {
  const candidateProvinces = detectCandidateProvinces(text);
  const foundProvince = candidateProvinces[0] || "";
  const score = (text.match(/(\d{3})\s*分/) || [])[1] || "";
  const rank = (text.match(/(\d{4,7})\s*(?:位|名|位次|排名)/) || text.match(/(?:位次|排名)\s*(\d{4,7})/) || [])[1] || "";
  const avoid = extractNegativeTerms(text);
  const avoidTerms = keywordList(avoid);
  const mentionedMajors = wordsMentioned(text, MAJOR_WORDS)
    .filter((item) => !avoidTerms.includes(item.word));
  const major = /换|改|重新|另|再看|看看/.test(text) && mentionedMajors.length
    ? mentionedMajors[mentionedMajors.length - 1].word
    : mentionedMajors.map((item) => item.word).join(",");
  const subjectPresets = [
    { pattern: /物化生|物理化学生物/, value: "物理、化学、生物" },
    { pattern: /政史地|政治历史地理/, value: "政治、历史、地理" },
    { pattern: /物化地|物理化学地理/, value: "物理、化学、地理" },
    { pattern: /物化政|物理化学政治/, value: "物理、化学、政治" },
    { pattern: /史政地|历史政治地理/, value: "历史、政治、地理" },
    { pattern: /物政地|物理政治地理/, value: "物理、政治、地理" }
  ];
  const preset = subjectPresets.find((item) => item.pattern.test(text));
  const explicitSubjects = ELECTIVE_SUBJECTS.filter((subject) => text.includes(subject));
  const subjects = preset?.value || (explicitSubjects.length >= MAX_ELECTIVE_SUBJECTS ? explicitSubjects.slice(0, MAX_ELECTIVE_SUBJECTS).join("、") : "");
  const region = extractRegionPreference(text);
  const { goal, family } = extractGoalAndFamily(text);
  return { province: foundProvince, provinces: candidateProvinces.join("、"), score, rank, major, subjects, avoid, region, goal, family };
}

function applyExtracted(extracted) {
  const changes = [];
  const before = getProfile();
  const setValue = (id, key, value) => {
    const normalized = String(value || "").trim();
    if (!normalized || !$(id)) return;
    if ($(id).value !== normalized) {
      $(id).value = normalized;
      changes.push(key);
    }
  };
  setValue("provinceInput", "province", extracted.province);
  if (extracted.subjects && extracted.subjects !== before.subjects) {
    setSubjects(extracted.subjects);
    changes.push("subjects");
  }
  setValue("scoreInput", "score", extracted.score);
  setValue("majorInput", "major", extracted.major);
  if (extracted.avoid) {
    setValue("avoidInput", "avoid", mergeKeywordText(before.avoid, extracted.avoid));
  }
  if (extracted.region && !before.region) {
    setValue("regionInput", "region", extracted.region);
  }
  if (extracted.family && !before.family) {
    setValue("familyInput", "family", extracted.family);
  }
  if (extracted.goal) {
    const mergedGoal = appendUniqueText(before.goal, extracted.goal);
    setValue("goalInput", "goal", mergedGoal);
  }
  if (extracted.rank) {
    setValue("rankInput", "rank", extracted.rank);
  } else {
    const scoreChanged = extracted.score && toInt(extracted.score) !== before.score;
    const provinceChanged = extracted.province && extracted.province !== before.province;
    const subjectsChanged = extracted.subjects && extracted.subjects !== before.subjects;
    if ((scoreChanged || provinceChanged || subjectsChanged) && $("rankInput").value) {
      $("rankInput").value = "";
      changes.push("rank");
    }
  }
  handleProfileCommit(changes);
  return [...new Set(changes)];
}

function selectedReportTier() {
  return document.querySelector('input[name="reportTier"]:checked')?.value || "basic";
}

function updateReportTierUI() {
  const tier = selectedReportTier();
  document.querySelectorAll(".report-tier-card").forEach((card) => {
    card.classList.toggle("selected", Boolean(card.querySelector("input:checked")));
  });
  $("reportTierHint").textContent = tier === "deep"
    ? "当前生成深度版；深度变量没有多源依据时会明确标注“暂无可靠数据”，不会补写结论。"
    : "当前生成基础版；包含 7 项核心风险、A/B/C 档、最坏情况和家长核验清单。";
  if ($("collectEvidenceBtn")) $("collectEvidenceBtn").hidden = tier !== "deep";
  if (state.lastReport && state.lastReportTier && state.lastReportTier !== tier) {
    $("reportTierHint").textContent = `已切换到${tier === "deep" ? "深度版" : "基础版"}，请点击“生成当前档位报告”；旧报告不会被误当作当前档位导出。`;
    $("reportMetric").textContent = "需重生成";
    $("copyReportBtn").disabled = true;
    $("printReportBtn").disabled = true;
  }
}

async function collectDeepEvidence() {
  const profile = getProfile();
  const missing = reportInputIssues(profile);
  if (missing.length) {
    $("reportTierHint").textContent = `核验证据前请补齐：${missing.join("、")}。`;
    return;
  }
  if (!state.recommendations.source_registry) await fetchRecommendations();
  const pools = (state.recommendations.focus_candidates || []).slice(0, 15);
  const candidates = [];
  const seen = new Set();
  pools.forEach((item) => {
    const key = `${item.school}|${item.major}`;
    if (!seen.has(key)) {
      seen.add(key);
      candidates.push(item);
    }
  });
  if (candidates.length < 10) {
    $("reportTierHint").textContent = `当前只有 ${candidates.length} 个可核验主候选，深度版至少需要 10 个；请先补充满足硬约束的候选。`;
    return;
  }
  const button = $("collectEvidenceBtn");
  button.disabled = true;
  const cfg = getClientConfig();
  let verified = 0;
  let structured = 0;
  try {
    for (let index = 0; index < candidates.length; index += 1) {
      const item = candidates[index];
      button.textContent = `核验中 ${index + 1}/${candidates.length}`;
      $("reportTierHint").textContent = `正在核验 ${index + 1}/${candidates.length}：${item.school} ${item.major}。每项执行 7 组候选级检索；宿舍信息直接读取本地数据库。`;
      const response = await fetch("/api/evidence-collect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          candidate: item,
          profile,
          api_key: cfg.tavily || undefined,
          ...webSearchRequestFields()
        })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
      if (data.status === "verified") verified += 1;
      const fields = data.structured_fields || {};
      if (["plan_count", "campus", "tuition", "subject_requirement"].every((key) => fields[key])) structured += 1;
    }
    await fetchRecommendations();
    $("reportTierHint").textContent = `候选级核验完成：${verified}/${candidates.length} 个取得 S/A 级来源，${structured}/${candidates.length} 个从官方摘要补齐计划数、校区、学费和选科四项字段。未补齐者仍会被深度交付门槛拦截。`;
  } catch (error) {
    $("reportTierHint").textContent = `候选级核验中断：${error.message}。已写入的证据会保留，可修正联网 API 后继续。`;
  } finally {
    button.disabled = false;
    button.textContent = "核验10个重点候选";
  }
}

function reportInputIssues(profile) {
  const required = {
    province: "省份",
    subjects: "选科/科类",
    rank: "全省位次",
    batch: "批次",
    major: "目标专业",
    postgrad_intent: "读研倾向",
    civil_service_intent: "考公倾向",
    accept_adjustment: "是否接受调剂",
    budget_level: "四项预算边界"
  };
  if (profile.province === "重庆" && profile.batch === "本科批") {
    delete required.accept_adjustment;
  }
  return Object.entries(required).filter(([key]) => !profile[key]).map(([, label]) => label);
}

async function buildReport() {
  const profile = getProfile();
  const reportTier = selectedReportTier();
  const missing = reportInputIssues(profile);
  if (missing.length) {
    const message = `生成报告前请补齐：${missing.join("、")}。`;
    state.reportDeliveryStatus = "blocked";
    $("reportOutput").textContent = message;
    $("reportMetric").textContent = "资料待补";
    $("copyReportBtn").disabled = true;
    $("printReportBtn").disabled = true;
    updateReportDeliveryUI("missing", message);
    setActiveCategory("report");
    return "";
  }
  try {
    if (profile.major && !state.adi) {
      await refreshAdi();
    }
    if (!state.recommendations.source_registry) {
      await fetchRecommendations();
    }
    const response = await fetch("/api/report", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ report_tier: reportTier, profile, recommendations: state.recommendations, adi: state.adi, major_trend: state.majorTrend, campus_insight: state.campusInsight, conversation: currentChatMessages() })
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
    state.lastReport = data.report || "报告生成失败。";
    state.lastReportTier = data.report_tier || reportTier;
    state.reportDeliveryStatus = data.delivery_status || "blocked";
    $("reportOutput").textContent = state.lastReport;
    $("reportMetric").textContent = data.delivery_status === "ready"
      ? `${reportTier === "deep" ? "深度版" : "基础版"}可复核`
      : `${reportTier === "deep" ? "深度版" : "基础版"}已拦截`;
    if (data.delivery_status !== "ready") {
      const issues = (data.review?.issues || []).map((issue) => issue.description).slice(0, 5).join("；");
      $("reportTierHint").textContent = `当前报告未达到交付门槛：${issues || "候选数量或证据链不足"}。请补充候选证据后重新生成。`;
    }
    $("copyReportBtn").disabled = data.delivery_status !== "ready";
    $("printReportBtn").disabled = !state.lastReport || state.lastReport === "报告生成失败。";
    updateReportDeliveryUI(state.reportDeliveryStatus, state.lastReport);
    updateDashboard();
    saveAppState();
    setActiveCategory("report");
    return state.lastReport;
  } catch (error) {
    state.reportDeliveryStatus = "blocked";
    $("reportOutput").textContent = `报告生成失败：${error.message}`;
    $("copyReportBtn").disabled = true;
    $("printReportBtn").disabled = true;
    updateReportDeliveryUI("error", error.message);
    return "";
  }
}

function updateReportDeliveryUI(status = "", detail = "") {
  const banner = $("reportDeliveryBanner");
  if (!banner) return;
  const hasReport = Boolean(state.lastReport && state.lastReport !== "报告会显示在这里。");
  const modes = {
    ready: ["ready", "报告已通过交付审核", "可复制，也可直接导出为 PDF。"],
    blocked: ["warning", "报告已生成，当前为核验草稿", "仍可导出 PDF，但会带有“核验草稿”标识，不能直接照表填报。"],
    missing: ["warning", "档案信息尚未补齐", String(detail || "请补齐必要字段后再生成报告。")],
    error: ["error", "报告生成失败", String(detail || "请检查服务状态后重试。")],
    empty: ["neutral", "尚未生成报告", "生成后可导出 PDF；未通过审核的版本会自动标注为“核验草稿”。"]
  };
  const selected = modes[status] || (hasReport ? modes.blocked : modes.empty);
  banner.className = `report-delivery-banner ${selected[0]}`;
  setText("reportDeliveryTitle", selected[1]);
  setText("reportDeliveryDetail", selected[2]);
}

function printableReportBody(reportText) {
  const lines = String(reportText || "").split(/\r?\n/);
  const parts = [];
  let listOpen = false;
  const closeList = () => {
    if (listOpen) {
      parts.push("</ul>");
      listOpen = false;
    }
  };
  lines.forEach((rawLine) => {
    const line = rawLine.trim();
    if (!line) {
      closeList();
      return;
    }
    if (line.startsWith("# ")) {
      closeList();
      parts.push(`<h1>${escapeHtml(line.slice(2))}</h1>`);
      return;
    }
    if (line.startsWith("## ")) {
      closeList();
      parts.push(`<h2>${escapeHtml(line.slice(3))}</h2>`);
      return;
    }
    if (line.startsWith("- ")) {
      if (!listOpen) {
        parts.push("<ul>");
        listOpen = true;
      }
      parts.push(`<li>${escapeHtml(line.slice(2))}</li>`);
      return;
    }
    closeList();
    parts.push(`<p>${escapeHtml(line)}</p>`);
  });
  closeList();
  return parts.join("\n");
}

function printableReportHtml(reportText, options = {}) {
  const profile = getProfile();
  const reportTier = options.tier || state.lastReportTier || selectedReportTier();
  const tierLabel = reportTier === "deep" ? "深度版" : "基础版";
  const isDraft = Boolean(options.draft);
  const generatedAt = new Date().toLocaleString("zh-CN", { hour12: false });
  return `<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <title>高考志愿风险决策报告｜${tierLabel}</title>
  <style>
    @page { size: A4; margin: 16mm 14mm; }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      color: #0f172a;
      font: 12pt/1.65 "PingFang SC", "Microsoft YaHei", "Segoe UI", sans-serif;
      background: #fff;
    }
    .cover {
      border-bottom: 2px solid #2563eb;
      padding-bottom: 12px;
      margin-bottom: 18px;
    }
    .document-status {
      display: inline-block;
      margin-bottom: 10px;
      padding: 5px 9px;
      border: 1px solid ${isDraft ? "#f59e0b" : "#34d399"};
      border-radius: 5px;
      color: ${isDraft ? "#92400e" : "#065f46"};
      background: ${isDraft ? "#fffbeb" : "#ecfdf5"};
      font-size: 9pt;
      font-weight: 700;
    }
    .eyebrow {
      color: #2563eb;
      font-size: 10pt;
      font-weight: 700;
      letter-spacing: 0;
      margin-bottom: 4px;
    }
    h1 {
      margin: 0 0 8px;
      font-size: 22pt;
      line-height: 1.25;
    }
    h2 {
      margin: 18px 0 8px;
      padding-bottom: 5px;
      border-bottom: 1px solid #d8e3ef;
      font-size: 15pt;
      line-height: 1.35;
    }
    p {
      margin: 5px 0;
    }
    ul {
      margin: 6px 0 12px 0;
      padding-left: 18px;
      break-inside: auto;
    }
    li {
      margin: 4px 0;
      break-inside: auto;
    }
    .meta {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-top: 12px;
    }
    .meta div {
      min-height: 48px;
      padding: 8px;
      border: 1px solid #d8e3ef;
      border-radius: 6px;
      background: #f8fbff;
    }
    .meta span {
      display: block;
      color: #64748b;
      font-size: 9pt;
    }
    .meta strong {
      display: block;
      margin-top: 2px;
      font-size: 11pt;
    }
    .report-body {
      max-width: 100%;
    }
    .footer {
      margin-top: 20px;
      padding-top: 10px;
      border-top: 1px solid #d8e3ef;
      color: #64748b;
      font-size: 9pt;
    }
    .pdf-document { width: 100%; }
    body { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
    h1, h2, .meta div, tr { break-inside: avoid; page-break-inside: avoid; }
  </style>
</head>
<body>
  <div class="pdf-document">
  <section class="cover">
    <div class="document-status">${isDraft ? "核验草稿｜尚未通过交付审核" : "可复核版本｜已通过系统交付审核"}</div>
    <div class="eyebrow">高考志愿风险决策智能体</div>
    <h1>高考志愿风险决策报告｜${tierLabel}</h1>
    <div class="meta">
      <div><span>省份</span><strong>${escapeHtml(profile.province || "未填写")}</strong></div>
      <div><span>分数</span><strong>${escapeHtml(profile.score || "未填写")}</strong></div>
      <div><span>位次</span><strong>${escapeHtml(profile.rank || "未填写")}</strong></div>
      <div><span>档位 / 时间</span><strong>${escapeHtml(tierLabel)}｜${escapeHtml(generatedAt)}</strong></div>
    </div>
  </section>
  <main class="report-body">
    ${printableReportBody(reportText)}
  </main>
  <footer class="footer">
    本报告仅供志愿填报辅助复核，不构成录取承诺。最终填报以当年省教育考试院、院校招生章程和官方招生计划为准。
  </footer>
  </div>
</body>
</html>`;
}

async function printReportPdf() {
  let reportText = state.lastReport || $("reportOutput")?.textContent || "";
  if (!reportText || reportText === "报告会显示在这里。" || reportText.startsWith("报告生成失败")) {
    reportText = await buildReport();
  }
  if (!reportText) {
    $("reportTierHint").textContent = "PDF 生成失败：请先补齐档案并生成报告。";
    return;
  }
  const dialog = $("reportPdfDialog");
  const frame = $("reportPdfPreviewFrame");
  const downloadButton = $("downloadReportPdfBtn");
  const tier = state.lastReportTier || selectedReportTier();
  setText("reportPdfTitle", `${tier === "deep" ? "深度版" : "基础版"} PDF 预览`);
  setText("reportPdfStatus", "正在生成真实 PDF 预览…");
  downloadButton.disabled = true;
  frame.srcdoc = printableReportHtml(reportText, {
    tier,
    draft: state.reportDeliveryStatus !== "ready"
  });
  if (!dialog.open) dialog.showModal();
  try {
    const response = await fetch("/api/report-pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        report: reportText,
        report_tier: tier,
        profile: getProfile(),
        draft: state.reportDeliveryStatus !== "ready"
      })
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.error || `HTTP ${response.status}`);
    }
    const blob = await response.blob();
    if (state.reportPdfUrl) URL.revokeObjectURL(state.reportPdfUrl);
    state.reportPdfUrl = URL.createObjectURL(blob);
    frame.removeAttribute("srcdoc");
    frame.src = state.reportPdfUrl;
    downloadButton.disabled = false;
    setText(
      "reportPdfStatus",
      state.reportDeliveryStatus === "ready"
        ? "真实 PDF 已生成；可在此预览，或点击下载保存。"
        : "核验草稿 PDF 已生成并保留审核标识；可预览或下载保存。"
    );
    $("reportTierHint").textContent = "PDF 预览已打开；确认内容后点击“下载 PDF”，不会弹出系统打印面板。";
  } catch (error) {
    setText("reportPdfStatus", `PDF 预览生成失败：${error.message}`);
    $("reportTierHint").textContent = `PDF 生成失败：${error.message}`;
  }
}

function safeReportFilename() {
  const profile = getProfile();
  const tierLabel = (state.lastReportTier || selectedReportTier()) === "deep" ? "深度版" : "基础版";
  const parts = [profile.province, profile.rank ? `${profile.rank}位` : "", profile.major, tierLabel]
    .filter(Boolean)
    .join("-")
    .replace(/[\\/:*?"<>|\s]+/g, "-")
    .slice(0, 80);
  return `高考志愿风险决策报告-${parts || tierLabel}.pdf`;
}

async function downloadReportPdf() {
  if (!state.reportPdfUrl) {
    setText("reportPdfStatus", "PDF 尚未生成，请关闭预览后重试。");
    return;
  }
  const anchor = document.createElement("a");
  anchor.href = state.reportPdfUrl;
  anchor.download = safeReportFilename();
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setText("reportPdfStatus", `已提交下载：${safeReportFilename()}`);
  $("reportTierHint").textContent = "PDF 已提交下载，可继续在预览中核对内容。";
}

async function saveSettings() {
  const providerId = $("apiProviderInput").value || "custom";
  const webProviderId = $("webApiProviderInput").value || "qwen";
  const rawBaseUrl = $("apiBaseInput").value.trim();
  const rawWebBaseUrl = $("webApiBaseInput").value.trim();
  const status = $("settingsStatus");
  if (!rawBaseUrl) {
    status.className = "settings-status error";
    status.textContent = "请填写 Base URL。";
    return;
  }
  const baseUrl = resolveBaseUrl(rawBaseUrl);
  const key = $("apiKeyInput").value.trim();
  const model = $("modelInput").value.trim();
  const webKey = $("webApiKeyInput").value.trim();
  const webModel = $("webModelInput").value.trim();
  const tavily = $("tavilyInput").value.trim();
  if (webKey && (!rawWebBaseUrl || !webModel)) {
    status.className = "settings-status error";
    status.textContent = "已填写联网 API Key，请同时填写联网 Base URL 和 Model。";
    return;
  }
  $("apiBaseInput").value = baseUrl;
  localStorage.setItem("cf_provider", providerId);
  localStorage.setItem("cf_url", baseUrl);
  localStorage.setItem("cf_url_user_touched", "1");
  if (key) localStorage.setItem("cf_key", key); else localStorage.removeItem("cf_key");
  if (model) localStorage.setItem("cf_model", model); else localStorage.removeItem("cf_model");
  localStorage.setItem("web_cf_provider", webProviderId);
  if (rawWebBaseUrl) localStorage.setItem("web_cf_url", rawWebBaseUrl); else localStorage.removeItem("web_cf_url");
  if (webKey) localStorage.setItem("web_cf_key", webKey); else localStorage.removeItem("web_cf_key");
  if (webModel) localStorage.setItem("web_cf_model", webModel); else localStorage.removeItem("web_cf_model");
  if (tavily) localStorage.setItem("cf_tav", tavily); else localStorage.removeItem("cf_tav");
  const profiles = readApiProviderProfiles();
  profiles[providerId] = { baseUrl, model, key };
  writeApiProviderProfiles(profiles);
  $("apiProviderInput").dataset.activeProvider = providerId;
  renderApiStatus();
  status.className = "settings-status";
  status.textContent = "测试中...";
  const messages = [];
  let hasError = false;
  try {
    if (key || state.serverCfg.llm_server_configured) {
      if (!model) throw new Error("请填写所选服务商后台显示的模型名 / Model ID。");
      await callLLM([{ role: "user", content: "hi" }], 8);
      messages.push("模型 API 可用");
    } else {
      messages.push("模型 API 未配置");
    }
  } catch (error) {
    hasError = true;
    messages.push(`模型 API 失败：${error.message}`);
  }
  try {
    if (webKey) {
      const response = await fetch("/api/model-search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: "教育部官网 本科专业设置",
          api_key: webKey,
          base_url: rawWebBaseUrl,
          model: webModel,
          provider: webProviderId,
          max_results: 1
        })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
      if (!(data.results || []).length) throw new Error("模型未返回可追溯来源，请确认该模型支持联网搜索");
      messages.push("独立联网模型可用");
    } else {
      messages.push("联网模型未配置");
    }
  } catch (error) {
    hasError = true;
    messages.push(`联网模型失败：${error.message}`);
  }
  try {
    if (tavily || state.serverCfg.tavily_server_configured) {
      const response = await fetch("/api/tavily-search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query: "教育部 本科专业 设置",
          api_key: tavily || undefined,
          max_results: 1
        })
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
      if (!(data.results || []).length) throw new Error("未返回搜索结果，请检查 Tavily Key 或额度");
      messages.push("Tavily 备用检索可用");
    } else {
      messages.push("Tavily 备用检索未配置");
    }
  } catch (error) {
    hasError = true;
    messages.push(`Tavily 失败：${error.message}`);
  }
  renderApiStatus();
  status.className = `settings-status ${hasError ? "error" : "ok"}`;
  status.textContent = messages.join("；");
}

function bindEvents() {
  document.querySelectorAll(".category-button").forEach((button) => {
    button.addEventListener("click", () => setActiveCategory(button.dataset.category || "consult"));
  });
  document.querySelectorAll(".tab-button").forEach((button) => {
    button.addEventListener("click", () => {
      setActiveWorkTab(button.dataset.tab || "advisor");
    });
  });
  document.querySelectorAll("[data-target-category]").forEach((button) => {
    button.addEventListener("click", () => setActiveCategory(button.dataset.targetCategory || "profile"));
  });
  document.querySelectorAll(".segment[data-bucket]").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".segment[data-bucket]").forEach((b) => b.classList.remove("active"));
      button.classList.add("active");
      state.activeBucket = button.dataset.bucket;
      state.showAllRecommendations = false;
      renderRecommendations();
      saveAppState();
    });
  });
  document.querySelectorAll(".segment[data-ranking]").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".segment[data-ranking]").forEach((b) => b.classList.remove("active"));
      button.classList.add("active");
      state.rankingMode = button.dataset.ranking || "probability";
      state.showAllRecommendations = false;
      renderRecommendations();
      saveAppState();
    });
  });
  $("subjectDropdownBtn").addEventListener("click", () => {
    setSubjectDropdown($("subjectDropdown").hidden);
  });
  document.addEventListener("click", (event) => {
    const field = document.querySelector(".subject-field");
    if (field && !field.contains(event.target)) setSubjectDropdown(false);
  });
  document.querySelectorAll(".subject-preset").forEach((button) => {
    button.addEventListener("click", () => {
      setSubjects(button.dataset.subjectPreset || "");
      handleProfileCommit(["subjects"]);
      setSubjectDropdown(false);
    });
  });
	  document.querySelectorAll(".subject-chip").forEach((button) => {
	    button.addEventListener("click", () => {
	      if (!button.classList.contains("active") && selectedSubjects().length >= MAX_ELECTIVE_SUBJECTS) {
	        return;
	      }
	      button.classList.toggle("active");
	      document.querySelectorAll(".subject-preset").forEach((preset) => preset.classList.remove("active"));
	      syncSubjectsFromChips();
	    });
  });
  const profileFieldKeys = {
    provinceInput: "province",
    subjectsInput: "subjects",
    scoreInput: "score",
    rankInput: "rank",
    batchInput: "batch",
    majorInput: "major",
    avoidInput: "avoid",
    regionInput: "region",
    familyInput: "family",
    goalInput: "goal",
    postgradIntentInput: "postgrad_intent",
    civilServiceIntentInput: "civil_service_intent",
    acceptAdjustmentInput: "accept_adjustment",
    acceptPrivateInput: "accept_private",
    acceptCooperativeInput: "accept_cooperative",
    acceptMetroCostInput: "accept_metro_cost",
    payForMajorInput: "pay_for_major"
  };
  ["provinceInput", "subjectsInput", "scoreInput", "rankInput", "batchInput", "majorInput", "avoidInput", "regionInput", "familyInput", "goalInput", "postgradIntentInput", "civilServiceIntentInput", "acceptAdjustmentInput", "acceptPrivateInput", "acceptCooperativeInput", "acceptMetroCostInput", "payForMajorInput"].forEach((id) => {
    $(id).addEventListener("change", () => handleProfileCommit([profileFieldKeys[id]]));
    $(id).addEventListener("input", updateDashboard);
  });
  $("provinceInput").addEventListener("change", refreshPolicy);
  $("majorInput").addEventListener("change", refreshAdi);
  $("clearProfileBtn").addEventListener("click", clearProfile);
  $("runAnalysisBtn").addEventListener("click", () => {
    setActiveCategory("consult");
    runIntegratedAnalysis();
  });
  $("lookupDataBtn").addEventListener("click", async () => {
    await refreshPolicy();
    await refreshAdi();
    await fetchRecommendations();
    setActiveCategory("recommend");
  });
  $("refreshRecommendBtn").addEventListener("click", fetchRecommendations);
  $("syncConsultationBtn")?.addEventListener("click", async () => {
    setActiveCategory("consult");
    await runIntegratedAnalysis("请严格基于当前推荐页的同一候选池，重新同步咨询结论，并优先引用本轮联网核验来源。", { profileChanges: ["recommendation_sync"] });
  });
  $("showAllRecommendBtn").addEventListener("click", () => {
    openAllCandidatesDialog();
  });
  $("newChatBtn").addEventListener("click", newChatSession);
  $("sendQuestionBtn").addEventListener("click", sendFreeQuestion);
  $("clearChatBtn").addEventListener("click", clearChatHistory);
  $("questionInput").addEventListener("input", () => {
    const counter = document.querySelector(".char-count");
    if (counter) counter.textContent = `${$("questionInput").value.length}/300`;
  });
  $("questionInput").addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendFreeQuestion();
    }
  });
  $("buildReportBtn").addEventListener("click", buildReport);
  $("quickReportBtn")?.addEventListener("click", () => setActiveCategory("report"));
  $("collectEvidenceBtn")?.addEventListener("click", collectDeepEvidence);
  document.querySelectorAll('input[name="reportTier"]').forEach((input) => {
    input.addEventListener("change", () => {
      updateReportTierUI();
      saveAppState();
    });
  });
  $("printReportBtn").addEventListener("click", printReportPdf);
  $("downloadReportPdfBtn")?.addEventListener("click", downloadReportPdf);
  $("closeReportPdfBtn")?.addEventListener("click", () => $("reportPdfDialog")?.close());
  $("copyReportBtn").addEventListener("click", async () => {
    if (state.reportDeliveryStatus !== "ready") {
      $("reportTierHint").textContent = "当前报告未通过交付审核，不能复制为交付件。";
      return;
    }
    const text = $("reportOutput").textContent || "";
    await navigator.clipboard.writeText(text);
    $("reportMetric").textContent = "已复制";
    saveAppState();
  });
  $("openSettingsBtn").addEventListener("click", () => {
    const dialog = $("settingsDialog");
    renderApiProviderInfo($("apiProviderInput").value || "custom");
    if (typeof dialog.showModal === "function") dialog.showModal();
  });
  $("apiProviderInput").addEventListener("change", (event) => switchApiProvider(event.target.value));
  $("webApiProviderInput").addEventListener("change", (event) => switchWebApiProvider(event.target.value));
  $("resetSystemBtn").addEventListener("click", resetSystemState);
  $("saveSettingsBtn").addEventListener("click", saveSettings);
  renderIcons();
}

async function init() {
  fillProvinceOptions();
  renderPromptChips();
  restoreProfile();
  state.lastProfileSignature = profileSignature();
  restoreConversation();
  bindEvents();
  restoreAppState();
  state.lastProfileSignature = profileSignature();
  setActiveCategory(document.querySelector(".exam-layout")?.dataset.section || "profile", { scroll: false });
  await loadConfig();
  updateDashboard();
  renderIcons();
}

init();
