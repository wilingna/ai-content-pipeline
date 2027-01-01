import json
import re
import os
import time
from datetime import datetime
from openai import OpenAI

from utils.validators import count_chars

def _load_env():
    env_path = os.path.join(os.path.dirname(__file__), '..', '.env')
    if os.path.exists(env_path):
        with open(env_path) as f:
            for line in f:
                line = line.strip()
                if line and '=' in line and not line.startswith('#'):
                    k, v = line.split('=', 1)
                    os.environ.setdefault(k.strip(), v.strip())

_load_env()

def _load_profile():
    profile_path = os.path.join(os.path.dirname(__file__), '..', 'user_profile.json')
    with open(profile_path, 'r', encoding='utf-8') as f:
        return json.load(f)

# Default model per agent. "~vendor/family-latest" is an OpenRouter alias that always
# points at the newest model in that family, so the pipeline never silently goes stale.
# Override any of them in .env; usage.json records the concrete model that answered.
DEFAULT_MODELS = {
    "TREND_MODEL": "perplexity/sonar",
    "TOPIC_MODEL": "~openai/gpt-sol-latest",
    "STRUCTURE_MODEL": "~anthropic/claude-sonnet-latest",
    "SCRIPT_MODEL": "~anthropic/claude-sonnet-latest",
    "EMOTION_MODEL": "~openai/gpt-sol-latest",
    "REVIEW_EDITOR_MODEL": "~anthropic/claude-sonnet-latest",
    "REVIEW_CRITIC_MODEL": "~google/gemini-pro-latest",
    "REVIEW_FINAL_MODEL": "~openai/gpt-luna-latest",
    "PUBLISH_MODEL": "~anthropic/claude-sonnet-latest",
}


def model_for(var):
    return os.environ.get(var) or DEFAULT_MODELS[var]


# Characters of the script each downstream agent sees. The old hard-coded
# 600/1000 limits meant reviewers never read the ending and the emotion pass
# silently dropped everything after 1000 chars.
EMOTION_MAX_CHARS = int(os.environ.get("EMOTION_MAX_CHARS", "4000"))
REVIEW_MAX_CHARS = int(os.environ.get("REVIEW_MAX_CHARS", "4000"))

# Token usage per call, filled by _call_llm and written by main.py to usage.json.
USAGE_LOG = []

def _call_llm(prompt, model=None, max_retries=3):
    model = model or DEFAULT_MODELS["SCRIPT_MODEL"]
    for attempt in range(max_retries):
        try:
            client = OpenAI(
                api_key=os.environ.get("OPENROUTER_API_KEY"),
                base_url="https://openrouter.ai/api/v1",
                timeout=240.0  # one call may write a whole script and four platform kits
            )
            started = time.time()
            response = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
            )
            usage = getattr(response, "usage", None)
            USAGE_LOG.append({
                "model": model,
                "resolved": getattr(response, "model", None) or model,  # concrete model behind an alias
                "prompt_tokens": getattr(usage, "prompt_tokens", None),
                "completion_tokens": getattr(usage, "completion_tokens", None),
                "cost": getattr(usage, "cost", None),  # US dollars, reported by OpenRouter
                "seconds": round(time.time() - started, 2),
            })
            content = response.choices[0].message.content
            if not content:
                raise ValueError("模型返回空内容")
            return content.strip()
        except Exception as e:
            msg = str(e).lower()
            status = getattr(e, "status_code", None)  # 429 限流和 5xx 服务端错误也值得重试
            retryable = status == 429 or (status or 0) >= 500 or "timeout" in msg or "connect" in msg or "空内容" in msg
            if attempt < max_retries - 1 and retryable:
                wait = 5 * 2 ** attempt
                print(f"  ⚠️ 请求失败，{wait}秒后重试（第{attempt+1}次）...")
                time.sleep(wait)
            else:
                raise

_FENCE = re.compile(r"```(?:json|JSON)?\s*(.*?)(?:```|$)", re.S)


class ModelOutputError(ValueError):
    """A model reply that could not be turned into JSON, even after one repair attempt."""

    def __init__(self, message, raw=""):
        super().__init__(message)
        self.raw = raw


def _escape_inner_quotes(text):
    """Escape ASCII double quotes that sit inside a JSON string value.

    Models writing Chinese often quote phrases with ASCII quotes, e.g.
    "weak_points": ["第1句"你收藏的东西"太长"], which breaks JSON. A quote is treated as
    structural only when the previous non-space char is one of { [ , : (opening a string)
    or the next non-space char is one of : , } ] (closing a string); others are escaped.
    """
    out, in_str, i, n = [], False, 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and in_str and i + 1 < n:
            out.append(text[i:i + 2]); i += 2; continue
        if ch == '"':
            if not in_str:
                in_str = True; out.append(ch)
            else:
                j = i + 1
                while j < n and text[j] in " \t\r\n":
                    j += 1
                nxt = text[j] if j < n else ""
                if nxt in ":,}]" or nxt == "":
                    in_str = False; out.append(ch)
                else:
                    out.append('\\"')
            i += 1; continue
        out.append(ch); i += 1
    return "".join(out)


def _parse_json(raw):
    """Parse a model reply into a dict.

    Accepts plain JSON, a fenced block (closed or not), JSON wrapped in prose, and
    strings containing real line breaks (strict=False), which models often emit.
    """
    if raw is None:
        raise ModelOutputError("JSON解析失败: 空回复", "")
    cleaned = raw.strip()
    candidates = [cleaned]
    m = _FENCE.search(cleaned)
    if m:
        candidates.append(m.group(1).strip())
    if "{" in cleaned and "}" in cleaned:
        candidates.append(cleaned[cleaned.index("{"):cleaned.rindex("}") + 1])
    candidates += [_escape_inner_quotes(c) for c in list(candidates)]
    for c in candidates:
        for strict in (True, False):
            try:
                data = json.loads(c, strict=strict)
            except Exception:
                continue
            if isinstance(data, dict):
                return data
    raise ModelOutputError(f"JSON解析失败: {raw[:300]}", raw)


_REPAIR_PROMPT = """下面这段文字本应是一个合法的 JSON 对象，但格式有误（可能是引号没转义、多了说明文字、被截断或数值写成了文字）。
请只输出修正后的合法 JSON 对象：保留原有字段和内容，字符串里的双引号用 \\" 转义，换行用 \\n，数字字段只写数字。
不要输出任何解释，不要用代码块。

原文：
{raw}"""


JSON_STYLE = "\n\n（输出格式要求：只输出一个合法 JSON 对象；字符串里引用原文时用「」，不要用英文双引号。）"


def _ask_json(prompt, model, required=()):
    """Call a model and return a dict.

    Malformed reply -> the same model repairs it once -> if still bad, one fresh generation.
    """
    raw = _call_llm(prompt + JSON_STYLE, model)
    try:
        data = _parse_json(raw)
    except ModelOutputError:
        try:
            data = _parse_json(_call_llm(_REPAIR_PROMPT.format(raw=raw[:12000]), model))
        except ModelOutputError:
            try:
                data = _parse_json(_call_llm(prompt + JSON_STYLE, model))
            except ModelOutputError:
                raise ModelOutputError(f"模型 {model} 的回复不是合法 JSON（自动修复和重新生成都失败）", raw)
    missing = [k for k in required if k not in data]
    if missing:
        raise ModelOutputError(f"模型 {model} 的回复缺少字段: {missing}", raw)
    return data


# ── Agent 1：趋势情报官（联网搜索，不预设行业）──────────────
def run_trend_agent(past_topics=None):
    profile = _load_profile()
    today = datetime.now().strftime("%Y年%m月%d日")
    seen = list(dict.fromkeys(list(past_topics or []) + list(profile.get('past_topics') or [])))
    past = '、'.join(seen[:20]) or '暂无'

    prompt = f"""今天是{today}。你是一个 AI 领域的趋势分析师，请联网搜索最近 7 天真实发生的事。

搜索范围：AI 领域此刻大家最关注、普通人最想学的东西，不限行业、不限人群。重点方向：
- 普通人马上能用的 AI 小技巧和新玩法（日常工作、学习、生活）
- 多个 AI 工具/模型的组合用法：搭个人知识库、自动化工作流、个人 AI 系统、用 AI 编程工具做东西
- 用 AI 做小产品、副业、创业，以及真实的商业化变现案例（怎么从 0 到第一笔收入）
- 新发布的模型、产品、功能和值得一看的开源项目——要能落到"普通人怎么用"
- 引发广泛讨论的 AI 事件和争议

要求：
1. 只选有真实信源、近期发生的事，不要编造；每个候选给出信源链接和日期
2. 候选选题要覆盖至少 3 个不同方向，不要都集中在同一个领域
3. 创作者已做过的选题（避免重复）：{past}
4. {_tool_rule(profile) or "工具不限"}；以海外工具为主的选题，要能讲出国内可用的做法

只输出JSON：
{{
  "search_date": "{today}",
  "hot_angle": "此刻 AI 领域最有传播潜力的核心看点（一句话）",
  "trending_topics": ["话题1", "话题2", "话题3", "话题4", "话题5"],
  "audience_anxiety": ["大众对 AI 当下的焦虑或好奇1", "2", "3"],
  "blue_ocean": ["还没被大量创作者覆盖的角度1", "角度2"],
  "content_patterns": ["近期爆款规律1", "规律2"],
  "avoid": ["已被说烂的角度1", "角度2"],
  "candidate_topics": [
    {{"title": "候选选题（有冲突感）", "category": "所属方向", "reason": "为什么现在值得做", "viral_score": 8,
      "sources": [{{"title": "信源标题", "url": "https://...", "date": "YYYY-MM-DD"}}]}}
  ]
}}
candidate_topics 给 5 个。"""

    model = model_for("TREND_MODEL")
    return _ask_json(prompt, model, required=["candidate_topics"])

# ── 共用写作规则（脚本、情绪、审稿都用同一套，保证标准一致）────────────
HOOK_RULES = """开头规则（黄金 3 秒，最重要）：
- 第 1 句直接抛出结果、反常识或悬念，不铺垫、不讲背景、不讲"我上周遇到一件事"
- 第 2 句点出观众的痛点或好处："你是不是也……"/"学会这个你就能……"
- 第 3 句预告价值：今天讲清楚什么、看完能得到什么
- 10 秒内必须开始兑现承诺（进入第一个技巧或第一个工具）
- 不要按"背景→问题→方法→结果"的顺序讲，要先给结果"""

HONESTY_RULES = """真实性规则（违反视为不合格）：
- 不编造亲身经历、测试过程或数据（如"我上周……""我测了五个AI……""帮我省了80%时间"），
  除非这些经历写在下方"创作者真实经历"里
- 可以用"你可以这样做""我的做法是"来讲方法，但不能虚构发生过的事件和结果
- 产品名、模型名、版本号、功能名只用"可用事实"里有的，或确定长期存在的常识；不确定的不写具体版本
- 不确定的东西就不写，而不是写了再加免责声明；全篇"要自己核对/没实测/看版本"这类提醒最多一句"""

TOOL_RULES = """工具具体化规则：凡涉及工具操作，必须说出真实产品名 + 一句话说明为什么用它（它最擅长什么）
+ 听完就能照做的步骤；严禁"某AI工具""扔给AI处理""交给AI就好"之类无法操作的表达。
如果是多个工具的组合，要讲清楚每个工具在系统里负责哪一环、它们怎么接起来——像 AI 架构师一样讲组合思路。"""


SPOKEN_RULES = """口播和步骤规则（来自创作者盲评时的选择）：
- 从普通人真会遇到的场景开头，说中具体的难受：什么时候、正在做什么、卡在哪；不用"很多人效率低"这种概括
- 像当面教朋友：说大白话，长句拆开，专业词第一次出现就用一句话解释，解释不了就不用
- 步骤按人真正的操作顺序写：先打开什么、点哪里、贴什么、看到什么算成功；一步只做一件事
- 需要复制的提示词写成一两句能直接念出来的话；不念代码、不念命令行
- 一条只讲一个主线，步骤不超过 5 步；每一步都要让人觉得"我现在就能试"
- 成稿必须能直接念：不留待补内容、录制说明、括号备注或代码块"""


def _profile_extras(profile):
    exp = profile.get("real_experiences") or []
    exp_text = "\n".join(f"- {x}" for x in exp) if exp else "（暂无，禁止虚构）"
    length = profile.get("script_length", "450–750 字（约 2–3 分钟口播）")
    return exp_text, length


def _tool_rule(profile):
    pref = (profile.get("tool_preference") or "").strip()
    return f"工具偏好（观众主要在国内平台）：{pref}" if pref else ""


def _ending_rule(profile):
    ending = (profile.get("signature_ending") or "").strip()
    return f"最后一句必须是：{ending}" if ending else "不要固定结束语，用一句具体可执行的行动收尾"


def _apply_ending(text, profile):
    ending = (profile.get("signature_ending") or "").strip()
    if ending and ending not in text:
        text = text.rstrip() + "\n\n" + ending
    return text


def _clean_script(text):
    """Plain-text script from a model: strip code fences / labels, keep real line breaks."""
    t = (text or "").strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
        t = re.sub(r"\s*```\s*$", "", t)
    t = re.sub(r"^(口播稿|脚本|正文)[:：]\s*", "", t)
    return t.replace("\\n", "\n").strip()


# ── Agent 2：选题总监（结合用户画像选最优选题）──────────────
def run_topic_agent(trend):
    profile = _load_profile()

    prompt = f"""你是选题总监，负责从候选选题中选出最适合这位创作者的一个，并深化优化。

创作者画像：
- 名称：{profile['creator']}
- 内容定位：{profile['content_niche']}
- 受众：{profile['target_audience']}
- 内容风格：{profile['tone']}

当前趋势情报：
- 最热角度：{trend.get('hot_angle', '')}
- 大众焦虑/好奇：{'; '.join(trend.get('audience_anxiety') or [])}
- 候选选题（含信源）：
{json.dumps(trend['candidate_topics'], ensure_ascii=False, indent=2)}

任务：
1. 选出"热度 × 普通人看完马上能用/想学 × 创作者能讲出独特价值"综合最高的一个
2. 优先能落到具体技巧、工具组合、搭个人系统、做小产品或变现闭环的选题；纯新闻要转成"普通人能怎么用"
3. 创作者的契合度看视角（亲手搭建 AI 系统的实践者、AI 架构师思路），不看行业
4. 把所选候选的信源原样带上
5. {_tool_rule(profile)}

只输出JSON：
{{
  "selected_from": "选择了哪个候选（原标题）",
  "selection_reason": "为什么选这个",
  "topic": "优化后的选题标题（具体、有结果感）",
  "audience": "精准受众",
  "core_conflict": "大多数人在做什么低效/错误的事",
  "angle": "差异化角度（AI 架构师视角能多讲出什么）",
  "hook": "开头第一句（直接给结果/反常识/悬念，20字内）",
  "payoff": "观众看完能带走的具体东西（一个技巧/一套组合/一个可复制的小系统）",
  "sources": [{{"title": "...", "url": "...", "date": "..."}}]
}}"""

    return _ask_json(prompt, model_for("TOPIC_MODEL"), required=["topic"])

# ── Agent 3：结构架构师────────────────────────────────────
def run_structure_agent(topic):
    profile = _load_profile()
    _, length = _profile_extras(profile)

    prompt = f"""你是短视频结构架构师，为一条 AI 实操类口播搭骨架。

选题：{topic['topic']}
受众：{topic.get('audience', '')}
核心矛盾：{topic.get('core_conflict', '')}
角度：{topic.get('angle', '')}
参考开头：{topic.get('hook', '')}
观众要带走的东西：{topic.get('payoff', '')}
信源：{json.dumps(topic.get('sources') or [], ensure_ascii=False)}
目标长度：{length}

{HOOK_RULES}

骨架要求：
- 主体是"技巧"或"工具组合"：如果用多个工具，每个工具一句话说清它的强项和在系统里的角色，再讲怎么串起来
- 每一步都是观众能照做的动作，不讲空泛道理
- facts 只写从信源或常识里能确认的产品事实，后面写脚本只能用这些
- {_tool_rule(profile)}

只输出JSON：
{{
  "hook": "第1句：结果/反常识/悬念（20字内）",
  "screen_text": "首帧屏幕大字（12字内，静音也能看懂）",
  "pain": "第2句：痛点或好处",
  "promise": "第3句：今天讲清楚什么",
  "stack": [{{"tool": "工具名", "strength": "它最擅长什么（一句话）", "role": "在这套组合里负责哪一环"}}],
  "steps": ["第1步：具体动作", "第2步：……"],
  "payoff": "做完之后得到什么（具体结果）",
  "cta": "结尾行动指令（具体可执行，不是互动引导）",
  "facts": ["可用于脚本的产品事实1（来自信源）", "事实2"]
}}
stack 不涉及工具组合时可以为空数组。"""

    return _ask_json(prompt, model_for("STRUCTURE_MODEL"),
                     required=["hook", "steps"])

# ── Agent 4：脚本工程师（输出纯文本，不用 JSON）──────────────
def run_script_agent(structure, rewrite_instruction=None):
    profile = _load_profile()
    exp_text, length = _profile_extras(profile)
    rewrite_note = f"\n【本次是重写，必须解决】{rewrite_instruction}\n" if rewrite_instruction else ""

    prompt = f"""你是脚本工程师，把骨架写成一条完整的口播稿。

创作者：{profile['creator']}
风格：{profile['tone']}
语言特点：{'; '.join(profile.get('language_style') or [])}
目标长度：{length}

骨架：
{json.dumps(structure, ensure_ascii=False, indent=2)}

创作者真实经历（只有这里的才能用第一人称讲成发生过的事）：
{exp_text}
{rewrite_note}
{HOOK_RULES}

{HONESTY_RULES}
可用事实：{json.dumps(structure.get('facts') or [], ensure_ascii=False)}

{TOOL_RULES}
{_tool_rule(profile)}

{SPOKEN_RULES}

其他要求：
- 每句不超过 20 字，口语化，像和朋友说话；不说"原来如此""说白了就一句话"这类套话
- {_ending_rule(profile)}
- 严禁出现：{', '.join(profile.get('banned_words') or [])}

直接输出口播稿正文（纯文本，每句一行），不要 JSON，不要标题，不要任何说明。"""

    model = model_for("SCRIPT_MODEL")
    text = _apply_ending(_clean_script(_call_llm(prompt, model)), profile)
    if not text:
        raise ModelOutputError(f"模型 {model} 返回了空脚本", "")
    return {"script": text, "word_count": count_chars(text)}

# ── Agent 5：节奏编辑（输出纯文本 + 改动说明）────────────────
_CHANGES_MARK = "===改动说明==="


def run_emotion_agent(script):
    profile = _load_profile()

    prompt = f"""你是短视频节奏编辑，把下面的口播稿改得更抓人、更紧凑。

风格：{profile['tone']}

原稿：
{script['script'][:EMOTION_MAX_CHARS]}

{HOOK_RULES}

改稿要求：
1. 先检查前 3 句：不是直接给结果/反常识/悬念的，重写到是为止；删掉所有铺垫和背景故事
2. 删掉重复、空话和"原来如此"式套话，信息密度优先
3. 保留所有工具名、"为什么用它"的说明和具体操作步骤，不能模糊化
4. 不新增任何事实、经历或数据
   同时遵守：
{SPOKEN_RULES}
5. {_ending_rule(profile)}
6. 严禁出现：{', '.join(profile.get('banned_words') or [])}

输出格式：先输出改好的口播稿正文（纯文本，每句一行），然后单独一行写 {_CHANGES_MARK}，
再用 2–3 行写你改了什么。不要 JSON，不要其他说明。"""

    model = model_for("EMOTION_MODEL")
    raw = _call_llm(prompt, model)
    body, _, notes = raw.partition(_CHANGES_MARK)
    text = _apply_ending(_clean_script(body), profile)
    if not text:
        raise ModelOutputError(f"模型 {model} 返回了空脚本", raw)
    changes = [ln.strip(" -•\t") for ln in notes.splitlines() if ln.strip(" -•\t")]
    return {"script": text, "word_count": count_chars(text), "emotion_changes": changes[:5]}

# ── Agent 6：三方质检────────────────────────────────────
def run_review_agent(script):
    profile = _load_profile()
    script_text = script['script'][:REVIEW_MAX_CHARS]
    exp_text, length = _profile_extras(profile)

    editor_prompt = f"""你是内容主编，审核一条 AI 实操类短视频口播稿。

目标受众：{profile['target_audience']}
创作者风格：{profile['tone']}
目标长度：{length}

脚本：
{script_text}

5 个维度打分（每项 0–2 分）：
1. 开头抓力：前 3 句是否直接给结果/反常识/悬念，10 秒内开始兑现；有铺垫或背景故事最多 1 分，第 1 句是铺垫给 0 分
2. 信息密度：有没有废话、重复、套话；是否在目标长度内
3. 可应用：2 分＝每个工具都有真实名称+为什么用它+照做步骤；1 分＝缺"为什么"或步骤模糊；
   0 分＝出现"某AI工具""扔给AI处理""交给AI"等模糊表达
4. 架构思路：是否讲清工具/方法的组合逻辑，让人觉得"这个思路可以迁移"
5. 风格：是否符合创作者风格

检查违规词：{', '.join(profile.get('banned_words') or [])}

只输出JSON：{{"score": 总分, "dimension_scores": {{"开头抓力": 分, "信息密度": 分, "可应用": 分, "架构思路": 分, "风格": 分}}, "weak_points": ["弱点"], "vague_tool_expressions": ["发现的模糊工具表达（如有）"]}}"""

    critic_prompt = f"""你是毒舌编辑，只找硬伤。

创作者真实经历（只有这些可以用第一人称讲成发生过的事）：
{exp_text}

脚本：
{script_text}

找出：哪里无聊、哪里像 AI 写的、观众会在哪里划走。
另外严格检查两件事：
1. 模糊工具表达："某AI""扔给AI""交给AI"之类看完还不知道用什么、怎么做的
2. 编造内容：上面真实经历里没有的第一人称经历/测试/数据（如"我上周""我测了""我每周少做X小时"），
   以及看起来过时或无法核实的产品名、版本号、功能名
3. 工具是否适合国内观众：{_tool_rule(profile) or "无特别要求"}；海外工具没说明使用条件的，列进 tool_access_issues

只输出JSON：{{"boring_parts": [], "ai_sounding": [], "drop_points": [], "vague_tool_issues": [], "fabricated_claims": [], "tool_access_issues": []}}"""

    editor_result = _ask_json(editor_prompt, model_for("REVIEW_EDITOR_MODEL"))
    critic_result = _ask_json(critic_prompt, model_for("REVIEW_CRITIC_MODEL"))

    final_prompt = f"""你是总编，综合两份审稿给出最终裁决。

主编打分：{json.dumps(editor_result, ensure_ascii=False)}
毒舌反馈：{json.dumps(critic_result, ensure_ascii=False)}

裁决规则（以下任一条成立就必须 passed: false）：
- "可应用"或"开头抓力"维度低于 1.5
- 有模糊工具表达，或有编造内容（fabricated_claims 非空）
- 总分低于 7
不通过时，rewrite_instruction 要逐条写清楚改哪里、改成什么（开头怎么改、删掉哪段编造内容、哪个工具补什么）。

只输出JSON：{{"passed": true或false, "total_score": 分, "fail_reasons": ["原因"], "rewrite_instruction": "重写指令", "review_summary": "一句话总结"}}"""

    final_result = _ask_json(final_prompt, model_for("REVIEW_FINAL_MODEL"))
    final_result["editor_score"] = editor_result
    final_result["critic_feedback"] = critic_result
    return final_result

# ── Agent 7：发布总监（每个平台单独写，风格各不相同）────────────
PLATFORM_STYLES = {
    "小红书": "笔记体：标题 20 字内带 1 个 emoji、有结果感；简介 3–5 行，每行一个要点，可用 emoji 开头，像在给朋友安利；标签 5 个，含 1–2 个大流量词",
    "视频号": "朋友圈熟人语气：标题 16 字内，平实可信、不夸张；简介 1–2 句，说清看完能得到什么；标签 3 个",
    "Bilibili": "干货 UP 主：标题 30 字内，可用【实操】【保姆级】等前缀，写清工具组合和结果；简介 100 字左右，按「工具 / 步骤 / 适合谁」分行，末尾留一行「章节：」再列 3–5 个章节名；标签 4–6 个",
    "抖音": "强节奏短句：标题 15 字内，第一眼就有冲突或结果；简介 1 句话；标签 3 个热门词",
}
PLATFORMS = list(PLATFORM_STYLES)


def run_publish_agent(script, topic):
    profile = _load_profile()
    styles = "\n".join(f"- {name}：{rule}" for name, rule in PLATFORM_STYLES.items())

    prompt = f"""你是多平台发布总监。口播稿四个平台共用，你负责为每个平台单独写发布时要填的内容。

脚本：
{script['script'][:1500]}
选题：{topic.get('topic', '')}
创作者：{profile['creator']}

各平台风格（四个平台的标题和简介必须明显不同，不能只是长短不同）：
{styles}

通用要求：
- cover_text 是封面/首帧大字，12 字内，每个平台都必须有
- 不做标题党，不编造数据
- 简介里不写免责声明（如"非实测""数据为假设"），这类提醒只在口播里出现一次

只输出JSON：
{{
  "platforms": {{
    "小红书": {{"title": "...", "cover_text": "...", "description": "...", "tags": ["..."]}},
    "视频号": {{"title": "...", "cover_text": "...", "description": "...", "tags": ["..."]}},
    "Bilibili": {{"title": "...", "cover_text": "...", "description": "...", "tags": ["..."]}},
    "抖音": {{"title": "...", "cover_text": "...", "description": "...", "tags": ["..."]}}
  }}
}}"""

    return _ask_json(prompt, model_for("PUBLISH_MODEL"), required=["platforms"])
