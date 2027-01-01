**English** · [中文](README.zh-CN.md)

# FLUX

**One command. Four platforms.**

FLUX finds a topic, writes the script, argues with itself about whether it's any good, and hands you posts for Xiaohongshu, WeChat Channels, Bilibili and Douyin.

![FLUX Web UI](docs/web-ui.png)

## Why three models

A model that reviews its own writing will approve its own writing. So three different models do it: Claude scores, Gemini picks it apart, GPT rules.

Then code gets the last word. A draft goes back if it:

- makes up a personal story or a product claim
- says "just ask AI" without saying how
- opens weakly
- runs more than 20% too long
- scores below 7

It gets two rewrites, each with the exact reasons. If the last one still falls short, FLUX says so and carries on, so read before you post.

## Quick start

```bash
git clone https://github.com/wilingna/ai-content-pipeline
cd ai-content-pipeline
pip install -r requirements.txt
cp .env.template .env          # add your OpenRouter key
python3 web/app.py             # open http://127.0.0.1:5050
```

Just looking? This makes a sample run. No key, no cost:

```bash
python3 scripts/demo_run.py
```

## Make it yours

Edit `user_profile.json`, or open the creator profile in the web UI. Tell it what you write about, who reads it, how you sound, and what has really happened to you. FLUX only tells stories you gave it.

The output and the interface are in Chinese.

## How it works

```
Trend -> Topic -> Structure -> Script -> Pacing -> Review -> Publish
                                 ^                   |
                                 +---- rewrite ------+
```

Seven agents, one job each. Every step saves a JSON file in `runs/`, so you can see exactly where something went wrong.

![Review board](docs/web-ui-review.png)

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

No key needed. See the [changelog](CHANGELOG.md).

---

## License

MIT
