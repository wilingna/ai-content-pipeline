"""The original seven-agent version: runs of main.run_pipeline with every agent mocked."""
import json
import pytest

import main
from agents import all_agents
from conftest import make_script

TREND = {"hot_angle": "x", "audience_anxiety": ["y"],
         "candidate_topics": [{"title": "AI 周报", "viral_score": 8}]}
TOPIC = {"topic": "t", "audience": "a", "core_conflict": "c", "angle": "g", "hook": "h",
         "selection_reason": "r"}
STRUCTURE = {"hook": "h", "screen_text": "s", "promise": "p", "steps": ["第1步"], "cta": "c"}
GOOD_REVIEW = {"passed": True, "total_score": 8.5, "review_summary": "ok",
               "editor_score": {"dimension_scores": {"可应用": 2}, "vague_tool_expressions": []},
               "critic_feedback": {"vague_tool_issues": []}}
BAD_REVIEW = {"passed": False, "total_score": 9, "rewrite_instruction": "第3段工具写具体",
              "review_summary": "no",
              "editor_score": {"dimension_scores": {"可应用": 1}, "vague_tool_expressions": ["扔给AI"]},
              "critic_feedback": {"vague_tool_issues": []}}
PUBLISH = {"platforms": {
    name: {"title": f"{name}标题", "cover_text": "封面", "description": "简介", "tags": ["AI"]}
    for name in ["小红书", "视频号", "Bilibili", "抖音"]}}


@pytest.fixture
def agents(monkeypatch):
    calls = {"script": [], "reviews": []}
    reviews = []

    def script_agent(structure, rewrite_instruction=None):
        calls["script"].append(rewrite_instruction)
        return make_script()

    def review_agent(_):
        r = reviews.pop(0)
        calls["reviews"].append(r)
        return r

    monkeypatch.setattr(main, "run_trend_agent", lambda past=None: TREND)
    monkeypatch.setattr(main, "run_topic_agent", lambda t: TOPIC)
    monkeypatch.setattr(main, "run_structure_agent", lambda t: STRUCTURE)
    monkeypatch.setattr(main, "run_script_agent", script_agent)
    monkeypatch.setattr(main, "run_emotion_agent", lambda s: {**s, "emotion_changes": ["更口语"]})
    monkeypatch.setattr(main, "run_review_agent", review_agent)
    monkeypatch.setattr(main, "run_publish_agent", lambda s, t: PUBLISH)
    return calls, reviews


def test_happy_path_writes_every_stage(agents, tmp_path):
    _, reviews = agents
    reviews.append(GOOD_REVIEW)
    result = main.run_pipeline(runs_root=tmp_path, mode="full")
    assert result["action"] == "publish" and result["attempts"] == 1
    files = sorted(p.name for p in (tmp_path).glob("*/*.json"))
    assert files == ["01_trend.json", "02_topic.json", "03_structure.json", "04_script_v1.json",
                     "05_emotion_v1.json", "06_review_v1.json", "07_publish.json", "status.json", "usage.json"]
    status = json.loads(next(tmp_path.glob("*/status.json")).read_text(encoding="utf-8"))
    assert status["state"] == "done" and status["action"] == "publish"


def test_rejection_triggers_rewrite_with_instruction(agents, tmp_path):
    calls, reviews = agents
    reviews.extend([BAD_REVIEW, GOOD_REVIEW])
    result = main.run_pipeline(runs_root=tmp_path, mode="full")
    assert result["attempts"] == 2
    first, second = calls["script"]
    assert first is None
    # the judge's instruction plus every code-rule reason, so the writer knows exactly what to fix
    assert second.startswith("第3段工具写具体") and "可应用维度" in second and "模糊工具表达" in second


def test_overlong_script_is_sent_back_by_code(agents, monkeypatch, tmp_path):
    calls, reviews = agents
    reviews.extend([GOOD_REVIEW, GOOD_REVIEW])
    drafts = iter([make_script(chars=1200), make_script(chars=500)])
    monkeypatch.setattr(main, "run_script_agent", lambda s, r=None: (calls["script"].append(r), next(drafts))[1])
    monkeypatch.setattr(main, "_load_profile", lambda: {
        "signature_ending": "", "banned_words": [], "script_length": "450–750 字（约 2–3 分钟口播）"})
    result = main.run_pipeline(runs_root=tmp_path, mode="full")
    assert result["attempts"] == 2
    assert "超过上限 750" in calls["script"][1]


def test_stops_after_max_rewrites(agents, tmp_path):
    calls, reviews = agents
    reviews.extend([BAD_REVIEW] * (main.MAX_REWRITE + 1))
    result = main.run_pipeline(runs_root=tmp_path, mode="full")
    assert result["attempts"] == main.MAX_REWRITE + 1
    assert result["action"] == "rewrite"


def test_bad_topic_fails_fast(agents, monkeypatch, tmp_path):
    monkeypatch.setattr(main, "run_topic_agent", lambda t: {"topic": "only a title"})
    with pytest.raises(main.PipelineError, match="选题"):
        main.run_pipeline(runs_root=tmp_path, mode="full")
    status = json.loads(next(tmp_path.glob("*/status.json")).read_text(encoding="utf-8"))
    assert status["state"] == "failed" and status["stage"] == "topic" and "选题" in status["error"]


def test_review_agent_sees_whole_script(monkeypatch):
    # Regression: reviewers used to get only the first 600 characters.
    prompts = []

    def fake_llm(prompt, model=None, max_retries=3):
        prompts.append(prompt)
        return json.dumps({"passed": True, "total_score": 8, "vague_tool_expressions": [],
                           "vague_tool_issues": []})

    monkeypatch.setattr(all_agents, "_call_llm", fake_llm)
    s = make_script(chars=2500)
    all_agents.run_review_agent(s)
    assert "乾坤未定，下期见" in prompts[0]  # editor saw the ending
    assert "乾坤未定，下期见" in prompts[1]  # critic saw the ending


def test_incomplete_publish_kit_fails(agents, monkeypatch, tmp_path):
    _, reviews = agents
    reviews.append(GOOD_REVIEW)
    monkeypatch.setattr(main, "run_publish_agent", lambda s, t: {"platforms": {"小红书": {"title": "t"}}})
    with pytest.raises(main.PipelineError, match="多平台物料"):
        main.run_pipeline(runs_root=tmp_path, mode="full")
