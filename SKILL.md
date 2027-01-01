---
name: flux-content-pipeline
description: 用 FLUX 生成短视频口播稿和四个平台（小红书、视频号、B 站、抖音）的发布文案：搜索近期 AI 话题，一个模型写，另一家公司的模型审，代码把关。当用户想跑一轮 FLUX、自动找选题写口播稿、修改创作者档案，或对比 2 Agent 和 7 Agent 版本时使用。
---

# FLUX

在本仓库根目录操作。需要 Python 3 和 OpenRouter Key。

## 第一次使用

```bash
pip install -r requirements.txt
cp .env.template .env
```

让用户自己把 Key 填进 `.env`，不要让他发在对话里。

## 跑一轮

- 有界面：`python3 web/app.py`，打开 http://127.0.0.1:5050
- 命令行：`python3 main.py`
- 只看示例，不花钱：`python3 scripts/demo_run.py`

真实运行会花 OpenRouter 额度，先告诉用户。结果在 `runs/<时间>/`：

| 文件 | 内容 |
|---|---|
| `01_trend.json` | 搜到的候选选题和信源 |
| `02_topic.json` | 选中的选题 |
| `04_script_v*.json` | 每一稿口播稿，数字最大的是最后一稿 |
| `06_review_v*.json` | 审稿意见 |
| `07_publish.json` | 四个平台的文案 |
| `usage.json` | 每次调用的模型、费用和耗时 |

`status.json` 里 `action` 是 `rewrite`，说明最后一稿仍未通过质检，要提醒用户。

## 调整

- 写什么、写给谁、真实经历：`user_profile.json`。没写进 `real_experiences` 的经历，稿子里不会出现
- 换模型：`.env` 里的 `LEAN_WRITER_MODEL` 和 `LEAN_CHECKER_MODEL`，两个要用不同公司的
- 质检松紧：`utils/routers.py` 里的 `PASS_THRESHOLD`

## 对比两个版本

`python3 scripts/compare.py run --topics 3` 会让 2 Agent 和 7 Agent 写同样的选题。先让用户看 `blind.md` 选 A 或 B，再运行 `reveal`。揭晓前不要透露 `key.json`。
