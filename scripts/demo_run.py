"""Create one demo run in runs/ with canned outputs — no API key, no cost.

    python3 scripts/demo_run.py && python3 web/app.py

Useful for previewing the Web UI, recording a demo, or screenshots.
The first draft is deliberately sent back by the quality gate so the rewrite loop shows.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import openai  # noqa: F401
except ImportError:  # the demo never calls a model
    import types
    sys.modules["openai"] = types.SimpleNamespace(OpenAI=None)

import main  # noqa: E402

TREND = {
    "hot_angle": "【演示数据】会用一个 AI 不稀奇，会把几个 AI 串成自己的系统才拉开差距",
    "audience_anxiety": ["工具太多不知道先学哪个", "学了一堆提示词还是没产出", "想用 AI 做点小产品赚钱但不知道从哪开始"],
    "blue_ocean": ["用工具组合讲清 AI 架构思路", "从 0 到第一笔收入的小闭环"],
    "candidate_topics": [
        {"title": "用 Obsidian + Claude 搭一个会自己整理的知识库", "category": "工具组合", "reason": "收藏党痛点强，组合思路可迁移", "viral_score": 9,
         "sources": [{"title": "示例信源（演示数据）", "url": "https://example.com/demo", "date": "2026-11-28"}]},
        {"title": "普通人用 AI 编程工具一个周末做出第一个小产品", "category": "AI 做产品", "reason": "门槛下降，好奇心强", "viral_score": 8},
        {"title": "AI 小技巧：让 AI 先问你三个问题再动笔", "category": "日常技巧", "reason": "马上能用", "viral_score": 7},
        {"title": "AI 代理能替你登录下单了，普通人怎么安全上手", "category": "新功能", "reason": "讨论集中", "viral_score": 10},
    ],
}
TOPIC = {
    "selected_from": "用 Obsidian + Claude 搭一个会自己整理的知识库",
    "topic": "【演示】收藏了 500 篇文章却一篇都想不起来？两个工具搭个会自己整理的知识库",
    "audience": "爱收藏、想系统学 AI 的普通人",
    "core_conflict": "大多数人只收藏不整理，知识库变成坟场",
    "angle": "用 AI 架构师思路：一个工具负责存，一个负责想",
    "hook": "你收藏的东西，90% 再也不会打开。",
    "payoff": "一套可以照搭的个人知识库组合",
    "selection_reason": "痛点普遍，工具组合思路可迁移",
}
STRUCTURE = {
    "hook": "你收藏的东西，大部分再也不会打开。",
    "screen_text": "收藏≠学会",
    "pain": "文章越存越多，要用的时候一篇都找不到。",
    "promise": "今天用两个工具，搭一个会自己整理的知识库。",
    "stack": [
        {"tool": "Obsidian", "strength": "本地 Markdown 笔记，文件在你自己电脑上", "role": "负责存：所有资料的仓库"},
        {"tool": "Claude", "strength": "长文理解和归纳强", "role": "负责想：总结、打标签、找关联"},
    ],
    "steps": ["新建一个 Obsidian 仓库，只建三个文件夹：收件箱、主题、输出",
              "每周把收件箱里的文章交给 Claude，按固定提示词出摘要和标签",
              "把摘要放进对应主题，让 Claude 找出和旧笔记的关联"],
    "payoff": "每篇收藏都变成一条能搜到、能关联的笔记",
    "cta": "今晚只做第一步：建好三个文件夹。",
    "facts": ["Obsidian 以本地 Markdown 文件存储笔记"],
}


def script(n, weak=False):
    if weak:
        body = ("【演示第 1 稿】上周我整理资料，整整花了三个小时。\n"
                "我测了五款笔记软件，最后发现只有一个组合真的好用。\n"
                "今天就跟你聊聊这件事。\n"
                "其实很多人都有这个问题，收藏了很多，用的时候找不到。\n"
                "我一开始也以为是软件不好用，换了好几个。\n"
                "后来才发现，问题不在软件，在于没有分工。\n"
                "用 Obsidian 存，用 Claude 整理。\n"
                "Obsidian 把笔记放在你自己电脑里。\n"
                "Claude 帮你把长文章变成几行摘要。\n"
                "两个配合起来，收藏就不再是坟场。\n"
                "具体怎么搭，你可以自己试试看。")
    else:
        body = ("【演示第 2 稿】你收藏的东西，大部分再也不会打开。\n"
                "文章越存越多，要用的时候一篇都找不到。\n"
                "今天用两个工具，搭一个会自己整理的知识库。\n"
                "Obsidian 负责存。它把笔记存成你电脑里的文件，换软件也带得走。\n"
                "Claude 负责想。它长文归纳强，适合帮你出摘要、打标签。\n"
                "第一步，在 Obsidian 新建三个文件夹：收件箱、主题、输出。\n"
                "第二步，每周打开 Claude，新建对话，把收件箱里的文章贴进去。\n"
                "输入：每篇写三行摘要，给两个标签，说出它和哪个主题有关。\n"
                "第三步，把结果放回对应主题文件夹。\n"
                "一个存，一个想。这就是最小的个人知识系统。\n"
                "今晚只做第一步：建好三个文件夹。")
    return {"script": body, "word_count": len(body)}


REVIEWS = [
    {"passed": False, "total_score": 7.2, "review_summary": "开头在铺垫，且有无法核实的亲身测试",
     "rewrite_instruction": "第 1 句改成直接给结果（收藏≠学会）；删掉'我测了五款笔记软件'这类编造内容；补上每个工具的强项和操作步骤",
     "editor_score": {"score": 7.2, "dimension_scores": {"开头抓力": 1, "信息密度": 1.4, "可应用": 1, "架构思路": 1.6, "风格": 2},
                      "weak_points": ["第 1 句是背景铺垫", "步骤不够具体"], "vague_tool_expressions": []},
     "critic_feedback": {"boring_parts": ["前三句在讲自己"], "ai_sounding": [],
                         "drop_points": ["第 2 秒还没说要讲什么"], "vague_tool_issues": [],
                         "fabricated_claims": ["上周整理资料花了三个小时", "测了五款笔记软件"]}},
    {"passed": True, "total_score": 8.8, "review_summary": "开头直接给结果，组合思路清楚，可以照做",
     "editor_score": {"score": 8.8, "dimension_scores": {"开头抓力": 2, "信息密度": 1.8, "可应用": 2, "架构思路": 2, "风格": 1.8},
                      "weak_points": ["结尾可以加一句下一步"], "vague_tool_expressions": []},
     "critic_feedback": {"boring_parts": [], "ai_sounding": [], "drop_points": [], "vague_tool_issues": [], "fabricated_claims": []}},
]
PUBLISH = {"platforms": {
    "小红书": {"title": "收藏500篇想不起一篇？两个工具搭知识库📚", "cover_text": "收藏≠学会", "description": "【演示】Obsidian 负责存，Claude 负责想，三步搭好会自己整理的知识库。",
            "tags": ["知识库", "Obsidian", "Claude", "AI工具", "个人成长"]},
    "视频号": {"title": "收藏不等于学会", "cover_text": "收藏≠学会", "description": "【演示】两个工具，三步搭个人知识库。", "tags": ["AI工具", "知识管理", "效率"]},
    "Bilibili": {"title": "【实操】Obsidian + Claude 搭一个会自己整理的个人知识库", "cover_text": "一个存，一个想", "description": "【演示】工具分工、三步搭建、每周维护的提示词。",
                 "tags": ["Obsidian", "Claude", "知识库", "AI"]},
    "抖音": {"title": "收藏党必看", "cover_text": "收藏≠学会", "description": "【演示】两个工具搭知识库。", "tags": ["AI", "知识库", "效率"]},
}}


def install_fakes():
    drafts, reviews = iter([script(1, weak=True), script(2)]), iter(REVIEWS)
    main.run_trend_agent = lambda past=None: TREND
    main.run_topic_agent = lambda t: TOPIC
    main.run_structure_agent = lambda t: STRUCTURE
    main.run_script_agent = lambda s, r=None: next(drafts)
    main.run_emotion_agent = lambda s: {**s, "emotion_changes": ["删掉开头铺垫", "结果前移到第一句"]}
    main.run_review_agent = lambda s: next(reviews)
    main.run_publish_agent = lambda s, t: PUBLISH


# Illustrative rows so the usage table has something to show (not real measurements).
DEMO_USAGE = [
    {"model": m, "prompt_tokens": p, "completion_tokens": c, "seconds": sec} for m, p, c, sec in [
        ("perplexity/sonar", 620, 540, 6.1), ("openai/gpt-5.4", 980, 410, 7.4),
        ("anthropic/claude-sonnet-4.6", 720, 380, 5.2)]]


if __name__ == "__main__":
    install_fakes()
    result = main.run_pipeline(runs_root=ROOT / "runs")
    main.save_state(Path(result["run_dir"]) / "usage.json", {"calls": len(DEMO_USAGE), "log": DEMO_USAGE})
    print(f"Demo run written to {result['run_dir']}")
