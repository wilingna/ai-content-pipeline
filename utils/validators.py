"""Schema checks between agents. Each returns (ok: bool, errors: list[str])."""
import re

DEFAULT_ENDING = ""  # no fixed closing line unless the profile sets one
DEFAULT_BANNED = ["评论区扣", "扣1", "扣个1", "发给你", "私信我领", "私信领取", "评论领取"]
MIN_SCRIPT_CHARS = 200


def _missing(data, required):
    return [f"缺少字段: {k}" for k in required if not (data or {}).get(k)]


def validate_trend(data):
    errors = _missing(data, ["hot_angle", "audience_anxiety", "candidate_topics"])
    for i, t in enumerate((data or {}).get("candidate_topics") or [], 1):
        if not isinstance(t, dict) or not t.get("title"):
            errors.append(f"候选选题{i}缺少title")
    return len(errors) == 0, errors


def validate_topic(data):
    # The fields run_structure_agent relies on.
    required = ["topic", "audience", "angle", "hook"]
    errors = _missing(data, required)
    return len(errors) == 0, errors


def validate_structure(data):
    required = ["hook", "screen_text", "promise", "steps", "cta"]
    errors = _missing(data, required)
    steps = (data or {}).get("steps")
    if steps is not None and not isinstance(steps, list):
        errors.append("steps 必须是列表")
    return len(errors) == 0, errors


def validate_script(data, ending=DEFAULT_ENDING, banned=None):
    errors = []
    banned = list(dict.fromkeys(DEFAULT_BANNED + list(banned or [])))
    script = (data or {}).get("script", "")
    if not script:
        errors.append("缺少脚本正文")
    elif len(script) < MIN_SCRIPT_CHARS:
        errors.append(f"脚本过短({len(script)}字)")
    if ending and ending not in script:
        errors.append("缺少固定结尾语")
    for word in banned:
        if word and word in script:
            errors.append(f"包含违规引导语: {word}")
    return len(errors) == 0, errors


def validate_review(data):
    errors = []
    data = data or {}
    if "passed" not in data:
        errors.append("缺少passed字段")
    if "total_score" not in data:
        errors.append("缺少total_score字段")
    if data.get("passed") is False and not data.get("rewrite_instruction"):
        errors.append("未通过时必须有rewrite_instruction")
    return len(errors) == 0, errors


LENGTH_TOLERANCE = 1.2  # a script may run 20% over the target before it is sent back


def count_chars(text):
    """字数 = characters excluding whitespace, the way Chinese scripts are counted."""
    return len(re.sub(r"\s", "", text or ""))


def max_script_chars(script_length):
    """Upper bound from a profile string like "450–750 字（约 2–3 分钟口播）" -> 750."""
    head = re.split(r"[（(]", script_length or "", maxsplit=1)[0]
    numbers = [int(n) for n in re.findall(r"\d+", head)]
    return max(numbers) if numbers else None


PLATFORMS = ["小红书", "视频号", "Bilibili", "抖音"]


def validate_publish(data):
    errors = []
    platforms = (data or {}).get("platforms") or {}
    for name in PLATFORMS:
        kit = platforms.get(name)
        if not isinstance(kit, dict):
            errors.append(f"缺少平台: {name}")
            continue
        for field in ("title", "cover_text", "description"):
            if not kit.get(field):
                errors.append(f"{name} 缺少 {field}")
    titles = [(platforms.get(n) or {}).get("title") for n in PLATFORMS]
    titles = [t for t in titles if t]
    if len(titles) != len(set(titles)):
        errors.append("各平台标题不能完全相同")
    return len(errors) == 0, errors
