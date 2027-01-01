[English](README.md) · **中文**

# FLUX

**一条命令，四个平台。**

FLUX 自己找选题、写脚本，再自己跟自己争一轮"这稿行不行"，最后给你小红书、视频号、B 站、抖音四份成稿。

![FLUX 界面](docs/web-ui.png)

## 为什么要三个模型

让一个模型审自己写的东西，它一定会通过。所以换三个不同的模型来：Claude 打分，Gemini 挑刺，GPT 裁决。

最后由代码把关。出现下面任何一条，直接退回：

- 编造个人经历或产品信息
- 只说"问问 AI"，不说怎么问
- 开头没抓住人
- 超出字数 20% 以上
- 总分低于 7

最多重写两次，每次都带着具体原因。如果最后一稿仍然不达标，FLUX 会提示你，然后继续往下走，所以发布前请自己看一遍。

## 快速开始

```bash
git clone https://github.com/wilingna/ai-content-pipeline
cd ai-content-pipeline
pip install -r requirements.txt
cp .env.template .env          # 填入 OpenRouter Key
python3 web/app.py             # 打开 http://127.0.0.1:5050
```

只想看看？下面这条会生成一份示例，不需要 Key，也不花钱：

```bash
python3 scripts/demo_run.py
```

## 变成你的

编辑 `user_profile.json`，或在网页上点「创作者档案」。告诉它你写什么、写给谁、怎么说话、真实经历过什么。FLUX 只讲你给过它的故事。

## 工作方式

```
趋势 -> 选题 -> 结构 -> 脚本 -> 节奏 -> 审稿 -> 发布
                         ^              |
                         +---- 重写 ----+
```

七个 Agent，各做一件事。每一步都在 `runs/` 里留一个 JSON，哪里出错一眼就能看到。

![审稿界面](docs/web-ui-review.png)

## 测试

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

不需要 Key。更新记录见 [CHANGELOG](CHANGELOG.md)。

---

## License

MIT
