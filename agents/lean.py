"""The two-agent version: one model writes everything, a different model checks it.

The search is a tool call, and the pass/fail rules are the same code used by the
seven-agent version (utils/routers.py), so the two can be compared fairly.
"""
import json
import os

from agents import all_agents as base
from utils.validators import count_chars

LEAN_MODELS = {
    "LEAN_WRITER_MODEL": "~anthropic/claude-sonnet-latest",
    # A different vendor on purpose: a model tends to approve its own writing.
    "LEAN_CHECKER_MODEL": "~google/gemini-pro-latest",
}

_MARKS = ("===选题===", "===口播稿===", "===发布===")


def _model(var):
    return os.environ.get(var) or LEAN_MODELS[var]


def _split(raw):
    """Read the writer's three sections. The script stays plain text, so quotes can't break it."""
    positions = [raw.find(m) for m in _MARKS]
    if -1 in positions or positions != sorted(positions):
        raise base.ModelOutputError("写作 Agent 的回复缺少分段标记", raw)
    a, b, c = positions
    topic = base._parse_json(raw[a + len(_MARKS[0]):b])
    script = base._clean_script(raw[b + len(_MARKS[1]):c])
    publish = base._parse_json(raw[c + len(_MARKS[2]):])
    if not script:
        raise base.ModelOutputError("写作 Agent 返回了空脚本", raw)
    return topic, script, publish


def run_writer_agent(trend, previous=None, problems=None):
    """Pick the topic, write the script and the four platform kits in one go."""
    profile = base._load_profile()
    exp_text, length = base._profile_extras(profile)
    styles = "\n".join(f"- {n}：{r}" for n, r in base.PLATFORM_STYLES.items())
    rewrite = ""
    if previous:
        rewrite = f"""
【这是重写】上一稿：
{previous}

审稿人指出的问题，必须逐条解决；没有问题的地方不要改：
{problems}
"""

    prompt = f"""你是一位短视频创作者的主笔。从选题到发布文案，由你一个人完成。

创作者：{profile['creator']}
定位：{profile['content_niche']}
受众：{profile['target_audience']}
风格：{profile['tone']}
语言特点：{'; '.join(profile.get('language_style') or [])}
{base._tool_rule(profile)}

创作者真实经历（只有这里的才能用第一人称讲成发生过的事）：
{exp_text}

搜索到的候选选题和信源：
{json.dumps(trend.get('candidate_topics') or [], ensure_ascii=False, indent=2)}
{rewrite}
先想清楚再动笔：选最值得讲的一个选题；观众看完能带走什么；每一步能不能照做。思考过程不要输出。

{base.HOOK_RULES}

{base.HONESTY_RULES}

{base.TOOL_RULES}

{base.SPOKEN_RULES}

口播稿要求：
- 长度 {length}
- 每句不超过 20 字，每句一行，像和朋友说话；没有空话、套话和重复
- {base._ending_rule(profile)}
- 严禁出现：{', '.join(profile.get('banned_words') or [])}

四个平台的发布文案，标题和简介必须明显不同：
{styles}
cover_text 是封面大字，12 字内，每个平台都要有。不做标题党，不编造数据，不写免责声明。

严格按下面三段输出，保留三行标记，不要代码块，不要其他说明。JSON 字符串里引用原文用「」：
{_MARKS[0]}
{{"topic": "选题标题", "audience": "受众", "angle": "角度", "hook": "开头第一句", "payoff": "观众带走什么", "sources": [{{"title": "...", "url": "...", "date": "..."}}]}}
{_MARKS[1]}
（口播稿正文，纯文本）
{_MARKS[2]}
{{"platforms": {{"小红书": {{"title": "...", "cover_text": "...", "description": "...", "tags": ["..."]}}, "视频号": {{...}}, "Bilibili": {{...}}, "抖音": {{...}}}}}}"""

    model = _model("LEAN_WRITER_MODEL")
    try:
        topic, text, publish = _split(base._call_llm(prompt, model))
    except base.ModelOutputError:  # one fresh try, then let the run fail with the raw reply
        topic, text, publish = _split(base._call_llm(prompt, model))
    text = base._apply_ending(text, profile)
    return {"topic": topic, "publish": publish,
            "script": {"script": text, "word_count": count_chars(text)}}


def run_checker_agent(script, sources=None):
    """One reviewer, same fields as the three-model board, so the same code gate applies."""
    profile = base._load_profile()
    exp_text, length = base._profile_extras(profile)

    prompt = f"""你是严格的审稿人，稿子不是你写的。替观众和创作者把关，只说真问题，不凑数。

目标受众：{profile['target_audience']}
风格：{profile['tone']}
目标长度：{length}
{base._tool_rule(profile)}

创作者真实经历（只有这些可以用第一人称讲成发生过的事）：
{exp_text}

信源：{json.dumps(sources or [], ensure_ascii=False)}

口播稿：
{script['script'][:base.REVIEW_MAX_CHARS]}

一、打分，每项 0–2 分：
- 开头抓力：前 3 句直接给结果、反常识或悬念；有铺垫最多 1 分，第 1 句就是铺垫给 0 分
- 信息密度：没有废话、重复、套话
- 可应用：2 分＝工具有真名、说了为什么用它、步骤能照做；1 分＝缺一样；0 分＝"扔给AI"这类空话
- 架构思路：观众能把这个思路用到别处
- 风格：像和朋友说话，场景真实，专业词有解释，符合创作者风格

二、找硬伤，没有就留空数组：
- vague_tool_issues：看完仍不知道用什么、怎么做的句子
- fabricated_claims：真实经历里没有的第一人称经历、测试或数据；信源不支持、也不是常识的产品信息
- drop_points：观众会划走的地方
- vague_tool_issues 里同时列出：步骤顺序和实际操作对不上、念不出来的代码或命令、还没补完的占位内容
- tool_access_issues：海外工具没说明使用条件

三、裁决：开头抓力或可应用低于 1.5、有 vague_tool_issues、有 fabricated_claims、总分低于 7，任一成立就 passed: false。
不通过时，rewrite_instruction 逐条写清改哪一句、改成什么方向。

只输出JSON：
{{"passed": true或false, "total_score": 总分, "dimension_scores": {{"开头抓力": 分, "信息密度": 分, "可应用": 分, "架构思路": 分, "风格": 分}},
"vague_tool_issues": [], "fabricated_claims": [], "drop_points": [], "tool_access_issues": [], "rewrite_instruction": "", "review_summary": "一句话总结"}}"""

    r = base._ask_json(prompt, _model("LEAN_CHECKER_MODEL"), required=["passed", "total_score", "dimension_scores"])
    if r.get("passed") is False and not r.get("rewrite_instruction"):
        r["rewrite_instruction"] = r.get("review_summary") or "按硬伤清单逐条修改"
    return {
        "passed": r["passed"], "total_score": r["total_score"],
        "rewrite_instruction": r.get("rewrite_instruction", ""),
        "review_summary": r.get("review_summary", ""),
        "editor_score": {"score": r["total_score"], "dimension_scores": r["dimension_scores"],
                         "weak_points": [], "vague_tool_expressions": []},
        "critic_feedback": {k: r.get(k) or [] for k in
                            ("vague_tool_issues", "fabricated_claims", "drop_points", "tool_access_issues")},
    }
