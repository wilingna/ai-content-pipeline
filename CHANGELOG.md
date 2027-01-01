# Changelog · 更新记录

### v2.0 — 2026-12

**Changed · 调整**
- **Two agents by default.** One model picks the topic and writes the script and the four posts. A model from a different company checks it. The same code rules decide. In a blind test on three topics the two-agent drafts won two, at about a third of the cost. · 默认改为 2 个 Agent：一个写，一个审
- The seven-agent version is still available: `python3 main.py --full`. · 7 Agent 版本保留
- Writing rules from the blind test: start from a real moment, plain speech, steps in the order people actually click, nothing left to fill in. · 根据盲评加入的写作规则

**Added · 新增**
- `scripts/compare.py` and the "compare" and "reveal" workflows: same topics, drafts shown blind, cost and time measured. · 盲评工具
- The usage table shows the cost of each call, and usage is kept when a run fails. · 显示每次调用的费用

**Fixed · 修复**
- The profile could not be saved in the web UI when the closing line was empty. · 结尾语留空时，网页上无法保存档案

### v1.7 — 2026-12

**Changed · 调整**
- Platform kits are written to each platform's own style (小红书 note-style, 视频号 plain and credible, B站 dry how-to with chapters, 抖音 punchy) and checked in code: all four platforms, a cover text each, no identical titles. · 四个平台按各自风格单独写，代码校验完整性
- Scripts say at most one "double-check this" line; uncertain facts are left out instead of hedged. · 免责提醒全篇最多一句
- Trend cards label the 1–10 heat score, sort by it, and mark the candidate that was picked. · 趋势卡片标注热度分、排序并标出已选中

### v1.6 — 2026-11

**Changed · 调整**
- Default models are now OpenRouter "latest" aliases (`~anthropic/claude-sonnet-latest`, `~openai/gpt-sol-latest`, `~openai/gpt-luna-latest`, `~google/gemini-pro-latest`) instead of pinned versions that had gone stale. · 默认模型改为自动跟随最新版本
- Each call logs the concrete model behind an alias (`resolved` in `usage.json`, shown in the UI). · 用量表显示实际调用的具体模型
- `scripts/update_models.py` switches an existing `.env` to the new defaults and keeps the key. · 一键更新 .env 里的模型配置

### v1.5 — 2026-11

**Added · 新增**
- **Length rule in code:** a script more than 20% over the profile's `script_length` upper bound goes back with "精简到 N 字以内". Characters are counted without whitespace. · 字数超出 20% 由代码退回
- **Tool preference in the profile** (`tool_preference`), passed to the trend, topic, structure, script and critic agents; the critic lists overseas tools used without saying what they need. · 工具偏好：优先国内可用工具
- Rewrite instructions now combine the judge's notes with every code-rule reason. · 重写指令合并模型意见与代码规则
- The creator profile carries the author's real experiences. · 档案写入真实经历

### v1.4.1 — 2026-11

**Fixed · 修复**
- Review replies that quoted the script with ASCII quotes inside Chinese text (`"第1句"你收藏的东西"太长"`) broke JSON parsing. Inner quotes are now escaped in code, prompts ask for 「」, and a reply that still fails gets one fresh generation after the repair attempt. · 审稿回复里的英文引号导致解析失败

### v1.4 — 2026-11

**Changed · 调整**
- **Hook-first scripts.** Line 1 gives the result, a counter-intuitive claim or a cliffhanger; line 2 the pain or gain; line 3 what you'll learn; the payoff starts within 10 seconds. A new "开头抓力" score below 1.5 forces a rewrite. · 黄金 3 秒：先给结果，不铺垫
- **Tool-stack structure.** When a video combines tools, each gets one line on its strength and its role in the system — the AI-architect angle. · 工具组合：每个工具的强项与分工
- **No made-up experiences.** Scripts may only tell first-person stories listed in `real_experiences` in the profile; product facts come from the trend sources. The critic flags anything invented, and the gate sends it back. · 禁止编造亲身经历
- **Scripts are plain text,** not JSON, so quotes and line breaks in long copy can no longer break a run. · 脚本改为纯文本输出
- Trend search now covers everyday AI tips, tool combinations, building small products and turning them into income. · 趋势方向加入：小技巧、工具组合、做小产品、变现
- The fixed closing line is optional (`signature_ending` empty = none); target length via `script_length`. · 固定结尾语可选
- Platform kits include on-cover text. · 各平台增加封面大字

### v1.3 — 2026-11

**Fixed · 修复**
- A script reply that wasn't strict JSON (real line breaks, unescaped quotes, "约1200字" as a number) stopped the whole run. Replies now parse leniently, and a malformed one gets **one automatic repair round trip** before the run fails. · 模型回复格式不严格会导致整轮失败，现在会自动修复一次
- The trend search was hard-wired to workplace/HR topics, so every run drifted to HR. It now searches across AI directions with no industry filter, returns 5 sourced candidates from at least 3 directions, and the topic director judges fit by the creator's perspective, not her job. · 趋势搜索不再锁定职场/HR

**Added · 新增**
- On failure the model's exact reply is saved to `runs/<id>/raw_<stage>.txt` and shown in the UI · 失败时保存模型原始回复
- Topics from earlier runs are passed to the trend agent to avoid repeats · 自动避免重复选题
- Word counts are computed in code, not asked of the model · 字数由代码统计
- Trend cards show each candidate's direction and source links · 趋势卡片显示方向与信源

### v1.2 — 2026-11

**Added · 新增**
- Web UI (`web/`): live pipeline view, draft comparison, editorial board view, one-click copy per platform, usage table, profile editor · 可视化界面
- `status.json` per run, so any tool can follow progress · 每轮运行的状态文件
- `scripts/demo_run.py`: a full demo run with no API calls · 零成本演示数据
- 8 Web API tests (43 total) · 新增 8 个界面接口测试

### v1.1 — 2026-11

**Fixed · 修复**
- **Gate could ship rejected drafts.** A draft the final judge marked `passed: false` was still published if its score was ≥ 7, which defeated the "vague tool phrase = always rewrite" rule. The gate now lives in code and is tested. · 总编判"不通过"但分数 ≥7 的稿子会被直接发布，硬性退回规则形同虚设。
- **Reviewers only read the first 600 characters**, and the emotion pass silently dropped everything after 1,000. Both now read up to 4,000 (configurable). · 审稿只看前 600 字、情绪优化会丢掉 1000 字之后的内容。
- Topic validation checked fields the topic agent never produced; it now checks what the structure agent actually reads. · 选题校验字段与实际产出不一致。
- Script checks now use the signature ending and banned words from `user_profile.json`. · 结尾语和禁用词改为读取用户档案。
- Docs matched to code: platforms, `.env.template`, `requirements.txt`, `perplexity/sonar` default, LICENSE file. · 文档与代码对齐。

**Added · 新增**
- 35 tests + GitHub Actions CI · 35 个测试 + 持续集成
- Per-call token and latency log (`usage.json`) · 每次调用的 token 与耗时记录
- Schema checks after every stage, with clear fail-fast errors · 每一步都有格式校验
