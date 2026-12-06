<div align="center">

# ⚡ FLUX

### A 7-Agent AI Content Pipeline
### 7 个 AI Agent 组成的内容生产流水线

**One command. From trending topic to multi-platform publish-ready content.**
**一条命令，从选题到多平台成稿。**

[![tests](https://github.com/wilingna/ai-content-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/wilingna/ai-content-pipeline/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![OpenRouter](https://img.shields.io/badge/Powered%20by-OpenRouter-purple)](https://openrouter.ai/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](#-contributing)
[![Stars](https://img.shields.io/github/stars/wilingna/ai-content-pipeline?style=social)](https://github.com/wilingna/ai-content-pipeline/stargazers)

[English](#-english) · [中文](#-中文) · [Quick Start](#-quick-start) · [Web UI](#-web-ui) · [Architecture](#-architecture) · [Roadmap](#-roadmap)

</div>

---

## 🎯 TL;DR

**EN** — FLUX is not a prompt. It's a production pipeline where 7 specialized AI agents (powered by Claude, GPT, Gemini, and Perplexity via OpenRouter) hand work off to each other through structured JSON, with a multi-model editorial board that scores, critiques, and auto-rewrites content — and a quality gate **written in code**, so the hard rules can't be talked around.

**中文** — FLUX 不是一个提示词，而是一条生产流水线。7 个专业化 AI Agent（通过 OpenRouter 调用 Claude、GPT、Gemini、Perplexity）以结构化 JSON 接力协作，多模型编辑委员会负责打分、批评、自动重写——**硬性规则写在代码里**，模型说了不算。

```bash
python3 web/app.py
# ☕ Grab a coffee. Come back to publish-ready content for 4 platforms.
# ☕ 喝杯咖啡，回来就是 4 个平台的成品内容。
```

![FLUX Web UI](docs/web-ui.png)

---

## 🌍 English

### The Problem

Most "AI content tools" are just ChatGPT with a system prompt. You ask, it answers, you edit, you repeat. That's not automation — that's typing with extra steps.

And when the same model writes *and* judges, it happily approves its own made-up stories and vague advice.

### The FLUX Approach

**Define → Route → Generate → Review → Rewrite → Publish**

FLUX treats content production like software: composable agents, isolated context, deterministic handoffs, automatic retries, and tests. Each agent does one job well, then passes a structured artifact to the next.

> **Judgment lives in the models. Rules live in the code.**

### Why It's Different

| | Single-Prompt Tools | FLUX |
|---|---|---|
| Execution | One chat window | Multi-node pipeline |
| Context | Mixed in one thread | Isolated per agent |
| Review | Self-check | 3-model editorial board + code-enforced gate |
| Retry | Manual copy-paste | Automatic (≤2 rounds), with the exact reasons |
| Honesty | Invents "I tested 5 tools…" | Made-up experiences are rejected |
| Output | One blob of text | 4 platform kits in each platform's own style |
| Traceability | None | JSON log per step + token usage per call |
| Quality | Hope | 82 tests + CI on every push |

## 🇨🇳 中文

### 痛点

市面上大多数"AI 内容工具"本质都是套了壳的 ChatGPT：你问，它答，你改，你再问。这不是自动化，这只是换种方式打字。

更糟的是，同一个模型既写又审，它会心安理得地通过自己编的故事和空话。

### FLUX 的思路

**定义 → 路由 → 生成 → 审核 → 重写 → 发布**

FLUX 把内容生产当软件工程来做：模块化 Agent、隔离上下文、确定性交接、自动重试，再加上测试。每个 Agent 只做一件事，做到位，然后把结构化产物交给下一个。

> **判断交给模型，规则交给代码。**

### 和单提示词工具的对比

| | 单提示词工具 | FLUX |
|---|---|---|
| 执行方式 | 一个对话框 | 多节点流水线 |
| 上下文 | 全混在一起 | 每个 Agent 独立 |
| 审核 | 自己审自己 | 3 模型编委会 + 代码把关 |
| 重试 | 手动复制粘贴 | 自动（最多 2 轮），带着具体原因 |
| 真实性 | 编"我测了 5 个工具……" | 编造经历直接退回 |
| 输出 | 一坨文本 | 4 个平台，各自的风格 |
| 可追溯 | 无 | 每步 JSON 日志 + 每次调用的用量 |
| 质量 | 靠运气 | 82 个测试 + 每次提交自动跑 |

---

## 🤖 The 7 Agents · 7 个 Agent

| # | Role · 角色 | Model · 模型 | Job · 职责 |
|---|---|---|---|
| 1 | Trend Analyst · 趋势分析 | Perplexity Sonar | Live web search: 5 sourced topics across AI directions · 联网搜索，5 个带信源的候选，覆盖不同方向 |
| 2 | Creative Director · 创意总监 | GPT Sol (latest) | Pick the angle with the best heat × usefulness × voice fit · 选出热度 × 实用 × 契合度最高的角度 |
| 3 | Structure Architect · 结构设计 | Claude Sonnet (latest) | 3-second hook, cover text, tool stack, steps · 黄金 3 秒、首帧大字、工具分工、步骤 |
| 4 | Script Builder · 文案编写 | Claude Sonnet (latest) | Full spoken script, no invented stories · 完整口播稿，不编造经历 |
| 5 | Pacing Editor · 节奏编辑 | GPT Sol (latest) | Result first, cut set-up and filler · 结果前置，删铺垫和废话 |
| 6 | Editorial Board · 编辑委员会 | Claude + Gemini + GPT | Score, critique, decide · 打分、批评、决策 |
| 7 | Distribution Manager · 分发经理 | Claude Sonnet (latest) | Title, cover text, description, tags per platform · 每个平台单独写标题、封面、简介、标签 |

Models use OpenRouter's `~vendor/family-latest` aliases, so FLUX picks up new releases automatically; the UI shows the exact model behind every call.
模型使用 OpenRouter 的"最新版别名"，新模型发布后自动跟进；界面会显示每次实际调用的具体模型。

---

## 🧪 The Secret Sauce: Editorial Board + Code Gate

Single-AI review is just an echo chamber. FLUX uses **three different models with three different jobs**:

- **Claude** scores the draft on a rubric (hook, density, actionability, architecture thinking, voice)
- **Gemini** plays devil's advocate — boring parts, AI-sounding lines, made-up claims
- **GPT** makes the final ship/rewrite call

Then the **code** has the last word. These rules are enforced in `utils/routers.py`, not in a prompt:

| Hard rule · 硬规则 | → |
|---|---|
| Final judge says `passed: false` (even with a score of 9) · 总编判不通过，分数再高也不行 | rewrite |
| Hook or actionability below 1.5 · 开头抓力或可应用低于 1.5 | rewrite |
| Vague tool phrase ("just ask AI") · 模糊工具表达 | rewrite |
| Invented first-person story or unverifiable product claim · 编造经历或无法核实的产品信息 | rewrite |
| More than 20% over the target length · 字数超出目标 20% | rewrite |
| Total score below 7 · 总分低于 7 | rewrite |

单一模型审稿等于自我表扬。FLUX 用 **3 个不同模型干 3 件不同的事**：Claude 打分、Gemini 挑刺、GPT 拍板。最后由**代码**把关，不达标自动带着具体原因重写，最多 2 轮。

---

## 🏗 Architecture

```
                    ┌─────────────────────┐
                    │  user_profile.json  │  niche · voice · real experiences · tool preference
                    └──────────┬──────────┘
                               │
        ┌──────────────────────▼──────────────────────┐
        │  1. Trend Analyst        (Perplexity Sonar) │
        └──────────────────────┬──────────────────────┘
                               ▼ 01_trend.json
        ┌─────────────────────────────────────────────┐
        │  2. Creative Director    (GPT Sol)          │
        └──────────────────────┬──────────────────────┘
                               ▼ 02_topic.json
        ┌─────────────────────────────────────────────┐
        │  3. Structure Architect  (Claude Sonnet)    │
        └──────────────────────┬──────────────────────┘
                               ▼ 03_structure.json
        ┌─────────────────────────────────────────────┐
        │  4. Script Builder       (Claude Sonnet)    │◄──────────┐
        └──────────────────────┬──────────────────────┘           │
                               ▼ 04_script_vN.json                │
        ┌─────────────────────────────────────────────┐           │
        │  5. Pacing Editor        (GPT Sol)          │           │
        └──────────────────────┬──────────────────────┘           │
                               ▼ 05_emotion_vN.json               │
        ┌─────────────────────────────────────────────┐           │
        │  6. Editorial Board                         │           │
        │     ├─ Claude  → score                      │           │
        │     ├─ Gemini  → critique                   │           │
        │     └─ GPT     → decide                     │           │
        └──────────────────────┬──────────────────────┘           │
                               ▼ 06_review_vN.json                │
                    ┌─────────────────────┐   fail    rewrite     │
                    │  Quality gate (code)│───────────────────────┘
                    │  utils/routers.py   │   (≤2x, with reasons)
                    └──────────┬──────────┘
                               ▼ pass
        ┌─────────────────────────────────────────────┐
        │  7. Distribution Manager (Claude Sonnet)    │
        └──────────────────────┬──────────────────────┘
                               ▼ 07_publish.json
                ┌──────────────┴──────────────┐
                ▼        ▼          ▼          ▼
            小红书     视频号     Bilibili     抖音
```

Every step writes a JSON artifact to `runs/`, and every hand-off is schema-checked, so you can inspect, debug, or replay any stage. If a model reply can't be parsed, it gets one automatic repair and one fresh retry; if it still fails, the raw reply is saved next to the run.

每一步都会在 `runs/` 下生成 JSON 产物，每次交接都有格式校验，可以随时查看、调试或重跑某个环节。模型回复格式出错会自动修复一次、重新生成一次；仍然失败就把原始回复存下来，方便定位。

---

## 🚀 Quick Start

### 1. Clone & install · 克隆并安装

```bash
git clone https://github.com/wilingna/ai-content-pipeline
cd ai-content-pipeline
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure API · 配置 API

```bash
cp .env.template .env
```

Edit `.env` and paste your key · 编辑 `.env`，填入你的 key：

```env
OPENROUTER_API_KEY=sk-or-...
```

Every agent's model is already set to the latest version in `.env.template`; change any line to pin a specific model. Upgrading from an older version? Run `python scripts/update_models.py` (your key is kept).

每个 Agent 的模型在 `.env.template` 里已经设好最新版；想固定某个版本，改对应那一行即可。从旧版本升级的，运行 `python scripts/update_models.py`（会保留你的 key）。

> 💡 Get an OpenRouter key at [openrouter.ai](https://openrouter.ai/) — one key, all models.
> 💡 在 openrouter.ai 申请一个 key 即可调用所有模型。

### 3. Customize your creator profile · 设置创作者档案

Edit `user_profile.json`, or click **创作者档案** in the Web UI · 编辑 `user_profile.json`，或在网页上点「创作者档案」：

```json
{
  "creator": "Your Name",
  "content_niche": "What you post about",
  "target_audience": "Who you want to reach",
  "tone": "Your voice and style",
  "signature_ending": "",
  "script_length": "450–750 字（约 2–3 分钟口播）",
  "tool_preference": "Tools your audience can actually use",
  "real_experiences": ["Things that really happened to you — the only first-person stories scripts may tell"],
  "banned_words": ["Words the script must never contain"]
}
```

### 4. Run · 运行

```bash
python3 web/app.py      # Web UI → http://127.0.0.1:5050
# or · 或者
python3 main.py         # command line · 命令行
```

Total runtime: ~2–5 minutes · 全程约 2–5 分钟

No local setup? Add `OPENROUTER_API_KEY` as a repository secret and run the **real run** workflow from the Actions tab.
不想在本地配环境？在仓库 Settings 里添加 `OPENROUTER_API_KEY` secret，到 Actions 页面手动运行 **real run**。

---

## 🖥 Web UI

```bash
python3 web/app.py                 # → http://127.0.0.1:5050
python3 scripts/demo_run.py        # a demo run with canned data — no API key, no cost · 零成本演示数据
```

- Start a run and watch the 7 stages light up live · 一键开跑，实时看 7 个阶段的进度
- Trend candidates with heat score, sources, and the one that was picked · 候选选题的热度分、信源和最终选中项
- Compare drafts v1 / v2 / v3, before and after the pacing pass · 对比每一稿、优化前后
- See each review: scores, critiques, and which **code rule** stopped a draft · 看清每一轮审稿，以及被哪条代码规则拦下
- Copy each platform's kit in one click, then open its creator center · 一键复制各平台物料并打开创作中心
- Tokens, time, and the exact model behind every call · 每次调用的 token、耗时和具体模型

![Editorial board view](docs/web-ui-review.png)

Runs on your own computer only (`127.0.0.1`). The API key stays in `.env`; the page only shows whether one is set.
界面只在你自己的电脑上运行，API key 只保存在 `.env` 里。

---

## 📂 Output Structure

```
runs/
└── 2026-12-06-143208/
    ├── 01_trend.json          # Trending topics + sources
    ├── 02_topic.json          # Selected angle + reasoning
    ├── 03_structure.json      # Hook, cover text, tool stack, steps
    ├── 04_script_v1.json      # Full draft (v2, v3 if rewritten)
    ├── 05_emotion_v1.json     # Paced version
    ├── 06_review_v1.json      # Scores + critiques + decision
    ├── 07_publish.json        # 4 platform kits
    ├── status.json            # Current stage / error
    └── usage.json             # Model, tokens, seconds per call
```

---

## ✅ Quality

```bash
pip install -r requirements-dev.txt
python -m pytest -q        # 82 tests, < 1 s, no API key, no network
```

Every model call is mocked, so the whole pipeline — the quality gate, the rewrite loop, JSON repair, length rules, the Web API — is tested on every push by GitHub Actions.

所有模型调用都是模拟的，整条流水线（质量关、重写循环、JSON 修复、字数规则、网页接口）在每次提交时都会自动测试。

---

## 🎯 Who This Is For · 适合谁

- **Solo creators** tired of staring at a blank page · 对着空白页发呆的独立创作者
- **AI builders** who want a real reference for multi-agent pipelines — with tests · 想看真实多 Agent 流水线代码（还带测试）的开发者
- **Content teams** that want consistency at scale · 追求规模化一致性的内容团队
- **Anyone** who believes AI should be a system, not a chatbot · 任何认同"AI 应该是系统而非聊天机器人"的人

---

## 🛣 Roadmap

- [x] Web UI dashboard (run + monitor pipelines visually) · 可视化界面
- [x] Cost tracking per run · 每轮用量记录
- [x] Tests + CI · 测试与持续集成
- [x] Code-enforced quality gate · 代码把守质量关
- [x] Per-platform publishing kits · 各平台单独物料
- [ ] Shot list: line-by-line visuals, captions, timing · 分镜表：逐句画面、字幕、时长
- [ ] 60-second short version alongside the full script · 同时生成 60 秒短版
- [ ] Voice-over + video draft · 配音与视频初剪
- [ ] Plug-in agents (BYO custom step) · 可插拔 Agent
- [ ] Eval set to compare model configs · 评估集，对比不同模型配置

Have an idea? [Open an issue](https://github.com/wilingna/ai-content-pipeline/issues) · 有想法？提个 issue

Full history: [CHANGELOG.md](CHANGELOG.md) · 更新记录见 CHANGELOG

---

## 🤝 Contributing

PRs welcome. The agent system is designed to be extensible — adding a new agent means a function in `agents/all_agents.py`, a model line in `.env.template`, a validator in `utils/validators.py`, a step in `main.py`, and a test. Run `python -m pytest -q` before opening a PR.

欢迎 PR。Agent 系统设计成可扩展的：加一个新 Agent 只需要在 `agents/all_agents.py` 写函数、在 `.env.template` 加模型、在 `utils/validators.py` 加校验、在 `main.py` 加一步，再补一个测试。

---

## 💡 Core Idea · 核心理念

> **AI is not a tool. It's a system you design.**
> **AI 不是工具，是你设计出来的系统。**

---

## 📜 License

[MIT](LICENSE) — do whatever you want, just don't blame me.

---

## 👋 About the Author

Built by **会灵那 (wilingna)**

- 📍 Xiaohongshu · 小红书: 会灵那
- 📍 Douyin · 抖音: 会灵那
- 📍 Bilibili · B 站: 会灵那

<div align="center">

⭐ **If FLUX saved you time, give it a star.**
⭐ **如果 FLUX 帮你省了时间，点个 star 吧。**

Better yet — fork it, run it, and replace your workflow.
更好的方式——fork、运行、然后替换掉你的旧工作流。

</div>
