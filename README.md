**English** · [中文](README.zh-CN.md)

# FLUX

**One writes. One checks. Code decides.**

You want to post about AI every week, and the topic is the part that eats your evening. FLUX finds one, writes the script, has another company's model pick it apart, and hands you posts for Xiaohongshu, WeChat Channels, Bilibili and Douyin.

![FLUX](docs/web-ui.png)

## What you get

- **A script you can read out loud**, built from things that really happened this week, with sources
- **Four versions of the post**, each written for its platform
- **The reviewer's notes**, so you can see what was sent back and why

## How to use it

```bash
git clone https://github.com/wilingna/ai-content-pipeline
cd ai-content-pipeline
pip install -r requirements.txt
cp .env.template .env          # add your OpenRouter key
python3 web/app.py             # open http://127.0.0.1:5050
```

Then start a run with the button in the top right. Just looking? `python3 scripts/demo_run.py` makes a sample run. No key, no cost.

To make it yours, open the creator profile on the page. Say what you write about, who reads it, and what has really happened to you. FLUX only tells stories you gave it.

## How it works

```
Search -> Write -> Check -> Four posts
            ^        |
            +--------+  up to two rewrites
```

A model that reviews its own writing will approve its own writing. So the checker comes from a different company, and fixed rules in code get the last word. A draft goes back if it:

- makes up a personal story or a product claim
- says "just ask AI" without saying how
- opens weakly
- runs more than 20% too long

![A draft sent back](docs/web-ui-review.png)

## It used to be seven agents

Then I ran both versions on the same three topics and picked the drafts blind. Two agents won two of three, at about a third of the cost. Three topics is a small test, so you can run your own:

```bash
python3 scripts/compare.py run
```

The seven-agent version is still here: `python3 main.py --full`.

## Your data

FLUX runs on your computer. Your key stays in `.env`. Your profile and the drafts go to OpenRouter and nowhere else.

## Good to know

- If the last rewrite still falls short, FLUX says so and gives it to you anyway. Read before you post
- It doesn't publish for you
- It writes in Chinese, for four Chinese platforms. The interface is in English

---

## License

MIT
