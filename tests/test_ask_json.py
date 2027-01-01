"""Self-repair: a malformed reply gets one repair round trip before the run fails."""
import json
import pytest

import main
from agents import all_agents
from agents.all_agents import ModelOutputError, _ask_json


def scripted(monkeypatch, replies):
    calls = []

    def fake(prompt, model=None, max_retries=3):
        calls.append(prompt)
        return replies.pop(0)

    monkeypatch.setattr(all_agents, "_call_llm", fake)
    return calls


def test_valid_reply_needs_one_call(monkeypatch):
    calls = scripted(monkeypatch, ['{"script": "ok"}'])
    assert _ask_json("p", "m", required=["script"]) == {"script": "ok"}
    assert len(calls) == 1


def test_malformed_reply_is_repaired_once(monkeypatch):
    bad = '{"script": "他说"你好"", "word_count": 约1200字}'
    calls = scripted(monkeypatch, [bad, '{"script": "他说\\"你好\\""}'])
    assert _ask_json("p", "m", required=["script"]) == {"script": '他说"你好"'}
    assert len(calls) == 2 and bad in calls[1]  # the repair prompt carries the bad reply


def test_failure_after_repair_and_retry_keeps_raw_reply(monkeypatch):
    calls = scripted(monkeypatch, ["not json", "still not json", "nope"])
    with pytest.raises(ModelOutputError) as e:
        _ask_json("p", "m")
    assert e.value.raw == "not json" and len(calls) == 3


def test_fresh_generation_after_failed_repair(monkeypatch):
    calls = scripted(monkeypatch, ["not json", "still not json", '{"ok": 1}'])
    assert _ask_json("p", "m") == {"ok": 1}
    assert calls[2] == calls[0]  # the third call is a fresh run of the original prompt


def test_prompt_asks_for_corner_quotes(monkeypatch):
    calls = scripted(monkeypatch, ['{"ok": 1}'])
    _ask_json("p", "m")
    assert "「」" in calls[0]


def test_missing_required_field(monkeypatch):
    scripted(monkeypatch, ['{"other": 1}'])
    with pytest.raises(ModelOutputError, match="script"):
        _ask_json("p", "m", required=["script"])


STRUCT = {"hook": "h", "screen_text": "s", "promise": "p", "steps": ["a"], "cta": "c", "facts": []}


def test_script_agent_takes_plain_text(monkeypatch):
    # Long scripts are plain text: quotes and line breaks can't break anything.
    reply = '```\n他说"这招真好用"\n第二行\n```'
    calls = scripted(monkeypatch, [reply])
    monkeypatch.setattr(all_agents, "_load_profile", lambda: {
        "creator": "c", "tone": "t", "signature_ending": "", "banned_words": []})
    result = all_agents.run_script_agent(STRUCT)
    assert result["script"] == '他说"这招真好用"\n第二行'
    from utils.validators import count_chars
    assert result["word_count"] == count_chars(result["script"])
    assert "不要 JSON" in calls[0] and "不编造亲身经历" in calls[0]


def test_script_agent_rewrite_instruction_in_prompt(monkeypatch):
    calls = scripted(monkeypatch, ["正文"])
    monkeypatch.setattr(all_agents, "_load_profile", lambda: {
        "creator": "c", "tone": "t", "signature_ending": "", "banned_words": []})
    all_agents.run_script_agent(STRUCT, rewrite_instruction="删掉第二段编造的测试")
    assert "删掉第二段编造的测试" in calls[0]


def test_emotion_agent_splits_script_and_notes(monkeypatch):
    scripted(monkeypatch, ["第一句直接给结果\n第二句\n===改动说明===\n- 删掉了铺垫\n- 前移了结果"])
    monkeypatch.setattr(all_agents, "_load_profile", lambda: {
        "tone": "t", "signature_ending": "", "banned_words": []})
    out = all_agents.run_emotion_agent({"script": "原稿"})
    assert out["script"] == "第一句直接给结果\n第二句"
    assert out["emotion_changes"] == ["删掉了铺垫", "前移了结果"]


def test_signature_ending_added_only_when_set(monkeypatch):
    scripted(monkeypatch, ["正文", "正文"])
    monkeypatch.setattr(all_agents, "_load_profile", lambda: {
        "creator": "c", "tone": "t", "signature_ending": "下期见。", "banned_words": []})
    assert all_agents.run_script_agent(STRUCT)["script"].endswith("下期见。")
    monkeypatch.setattr(all_agents, "_load_profile", lambda: {
        "creator": "c", "tone": "t", "signature_ending": "", "banned_words": []})
    assert all_agents.run_script_agent(STRUCT)["script"] == "正文"


def test_trend_prompt_is_broad_and_lists_past_topics(monkeypatch):
    calls = scripted(monkeypatch, ['{"candidate_topics": [{"title": "t"}]}'])
    all_agents.run_trend_agent(["上次做过的题"])
    assert "不限行业" in calls[0] and "上次做过的题" in calls[0]
    assert "变现" in calls[0] and "组合" in calls[0]


def test_failed_stage_saves_raw_reply(monkeypatch, tmp_path):
    def broken(_trend):
        raise ModelOutputError("JSON解析失败", raw="模型的原始回复")
    monkeypatch.setattr(main, "run_trend_agent", lambda past=None: {
        "hot_angle": "x", "audience_anxiety": ["y"], "candidate_topics": [{"title": "t"}]})
    monkeypatch.setattr(main, "run_topic_agent", broken)
    with pytest.raises(ModelOutputError):
        main.run_pipeline(runs_root=tmp_path, mode="full")
    run = next(tmp_path.iterdir())
    status = json.loads((run / "status.json").read_text(encoding="utf-8"))
    assert status["raw_file"] == "raw_topic.txt"
    assert (run / "raw_topic.txt").read_text(encoding="utf-8") == "模型的原始回复"


def test_recent_topics_newest_first(tmp_path):
    for run_id, topic in [("2026-11-01-000000", "旧题"), ("2026-11-02-000000", "新题")]:
        (tmp_path / run_id).mkdir()
        (tmp_path / run_id / "02_topic.json").write_text(json.dumps({"topic": topic}), encoding="utf-8")
    assert main.recent_topics(tmp_path) == ["新题", "旧题"]


def test_tool_preference_reaches_script_and_critic(monkeypatch):
    calls = scripted(monkeypatch, ["正文"])
    profile = {"creator": "c", "tone": "t", "signature_ending": "", "banned_words": [],
               "tool_preference": "优先用国内能直接用的工具（DeepSeek、飞书）"}
    monkeypatch.setattr(all_agents, "_load_profile", lambda: profile)
    all_agents.run_script_agent(STRUCT)
    assert "DeepSeek、飞书" in calls[0]


def test_publish_prompt_has_each_platform_style(monkeypatch):
    calls = scripted(monkeypatch, ['{"platforms": {}}'])
    monkeypatch.setattr(all_agents, "_load_profile", lambda: {"creator": "c"})
    all_agents.run_publish_agent({"script": "正文"}, {"topic": "t"})
    for name, rule in all_agents.PLATFORM_STYLES.items():
        assert name in calls[0] and rule in calls[0]
    assert "不写免责声明" in calls[0]
