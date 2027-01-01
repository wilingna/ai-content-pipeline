[English](README.md) · **中文**

# FLUX

**一个写，一个审，代码拍板。**

想每周发点 AI 内容，可光想选题就耗掉一晚上。FLUX 替你找选题、写口播稿，再让另一家公司的模型来挑刺，最后给你小红书、视频号、B 站、抖音四份文案。

![FLUX](docs/web-ui-zh.png)

## 你会得到

- **一份能直接念的口播稿**，选题来自最近真实发生的事，附信源
- **四个平台的文案**，各按各的写法
- **审稿意见**，哪里被退回、为什么，一眼能看到

## 怎么用

```bash
git clone https://github.com/wilingna/ai-content-pipeline
cd ai-content-pipeline
pip install -r requirements.txt
cp .env.template .env          # 填入 OpenRouter Key
python3 web/app.py             # 打开 http://127.0.0.1:5050/?lang=zh
```

然后点「开始新一轮」。只想看看？`python3 scripts/demo_run.py` 会生成一份示例，不需要 Key，也不花钱。

想让它像你，就点「创作者档案」，告诉它你写什么、写给谁、真实经历过什么。FLUX 只讲你给过它的故事。

## 工作方式

```
搜索 -> 写稿 -> 审稿 -> 四个平台
         ^       |
         +-------+  最多重写两次
```

让一个模型审自己写的东西，它一定会通过。所以审稿的是另一家公司的模型，最后由写死在代码里的规则拍板。出现下面任何一条，直接退回：

- 编造个人经历或产品信息
- 只说"问问 AI"，不说怎么问
- 开头没抓住人
- 超出字数 20% 以上

![被退回的一稿](docs/web-ui-review-zh.png)

## 它原来有七个 Agent

后来我让两个版本写同样的三个选题，隐去来源盲选。2 个 Agent 赢了两题，费用只有大约三分之一。三个选题样本很小，你可以自己再比一次：

```bash
python3 scripts/compare.py run
```

七个 Agent 的版本还在：`python3 main.py --full`。

## 你的数据

FLUX 在你自己的电脑上运行。Key 只存在 `.env` 里。创作者档案和稿子会发给 OpenRouter，不会发到别处。

## 先说清楚

- 重写两次还不达标，FLUX 会提醒你，但稿子照给。发布前请自己看一遍
- 它不会替你发布

---

## License

MIT
