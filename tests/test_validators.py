from utils.validators import (
    validate_trend, validate_topic, validate_structure, validate_script, validate_review,
    count_chars, max_script_chars, validate_publish,
)
from conftest import ENDING, make_script


def test_script_ok(script):
    assert validate_script(script, ending=ENDING) == (True, [])


def test_script_too_short():
    ok, errors = validate_script({"script": "太短了" + ENDING}, ending=ENDING)
    assert not ok and any("过短" in e for e in errors)


def test_script_missing_ending():
    ok, errors = validate_script(make_script(ending=""), ending=ENDING)
    assert not ok and "缺少固定结尾语" in errors


def test_script_uses_profile_banned_words():
    s = make_script()
    s["script"] = "我的独家词" + s["script"]
    ok, errors = validate_script(s, ending=ENDING, banned=["我的独家词"])
    assert not ok and any("我的独家词" in e for e in errors)


def test_script_default_banned_words_still_apply():
    s = make_script()
    s["script"] = "评论区扣1" + s["script"]
    assert validate_script(s, ending=ENDING)[0] is False


def test_topic_requires_fields_structure_agent_reads():
    good = {"topic": "t", "audience": "a", "angle": "g", "hook": "h"}
    assert validate_topic(good) == (True, [])
    ok, errors = validate_topic({**good, "hook": ""})
    assert not ok and errors == ["缺少字段: hook"]


def test_structure_requires_hook_first_fields():
    good = {"hook": "h", "screen_text": "s", "promise": "p", "steps": ["a"], "cta": "c"}
    assert validate_structure(good) == (True, [])
    ok, errors = validate_structure({**good, "screen_text": ""})
    assert not ok and errors == ["缺少字段: screen_text"]
    assert validate_structure({**good, "steps": "一步"})[0] is False


def test_no_fixed_ending_by_default():
    s = make_script(ending="")
    assert validate_script(s) == (True, [])


def test_trend_candidates_need_titles():
    data = {"hot_angle": "x", "audience_anxiety": ["y"], "candidate_topics": [{"title": "a"}, {}]}
    ok, errors = validate_trend(data)
    assert not ok and errors == ["候选选题2缺少title"]


def test_review_failure_needs_instruction():
    assert validate_review({"passed": False, "total_score": 5})[0] is False
    assert validate_review({"passed": False, "total_score": 5, "rewrite_instruction": "改开头"})[0] is True
    assert validate_review({"passed": True, "total_score": 8})[0] is True


def test_count_chars_ignores_whitespace():
    assert count_chars("你好 世界\n第二行") == 7


def test_max_script_chars_reads_profile_string():
    assert max_script_chars("450–750 字（约 2–3 分钟口播）") == 750
    assert max_script_chars("最多 600 字") == 600
    assert max_script_chars("") is None


def _kit(**over):
    kits = {n: {"title": f"{n}标题", "cover_text": "封面", "description": "简介"}
            for n in ["小红书", "视频号", "Bilibili", "抖音"]}
    kits.update(over)
    return {"platforms": kits}


def test_publish_kit_complete():
    assert validate_publish(_kit()) == (True, [])


def test_publish_kit_needs_cover_text():
    ok, errors = validate_publish(_kit(抖音={"title": "t", "description": "d"}))
    assert not ok and "抖音 缺少 cover_text" in errors


def test_publish_titles_must_differ():
    same = {"title": "一样", "cover_text": "c", "description": "d"}
    ok, errors = validate_publish(_kit(小红书=same, 视频号=dict(same)))
    assert not ok and "各平台标题不能完全相同" in errors
