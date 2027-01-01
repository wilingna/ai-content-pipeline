"""The two-agent version and the blind comparison, with every model call faked."""
import json
import types

import pytest

import main
from agents import all_agents, lean
from conftest import make_script
from scripts import compare
from test_pipeline import GOOD_REVIEW, PUBLISH, STRUCTURE, TOPIC, TREND

TOPIC_JSON = json.dumps(TOPIC, ensure_ascii=False)
BODY = make_script(500, "")["script"].strip()
WRITER = f"===选题===\n{TOPIC_JSON}\n===口播稿===\n{BODY}\n===发布===\n{json.dumps(PUBLISH, ensure_ascii=False)}"
OK = {"passed": True, "total_score": 8.5, "dimension_scores": {"开头抓力": 2, "可应用": 2}, "review_summary": "可以"}
BAD = {**OK, "fabricated_claims": ["我上周测了五个工具"], "rewrite_instruction": "删掉编造的测试"}


@pytest.fixture
def models(monkeypatch):
    """Queue replies per role and record prompts."""
    state = {"writer": [], "checker": [], "prompts": [], "models": []}

    def fake(prompt, model=None, max_retries=3):
        role = "checker" if "你是严格的审稿人" in prompt else "writer"
        state["prompts"].append((role, prompt))
        state["models"].append((role, model))
        main.USAGE_LOG.append({"model": model, "cost": 0.01, "seconds": 2})
        r = state[role].pop(0)
        return r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)

    monkeypatch.setattr(all_agents, "_call_llm", fake)
    monkeypatch.setattr(main, "run_trend_agent", lambda past=None: TREND)
    return state


def test_lean_run_uses_two_calls_and_two_vendors(models, tmp_path):
    models["writer"], models["checker"] = [WRITER], [OK]
    r = main.run_pipeline(tmp_path, "x", mode="lean")
    assert (r["action"], r["attempts"]) == ("publish", 1)
    assert [m[0] for m in models["models"]] == ["writer", "checker"]
    assert models["models"][0][1].split("/")[0] != models["models"][1][1].split("/")[0]
    assert {p.name for p in (tmp_path / "x").iterdir()} == {
        "01_trend.json", "02_topic.json", "04_script_v1.json", "06_review_v1.json",
        "07_publish.json", "status.json", "usage.json"}


def test_code_gate_overrules_a_lenient_checker(models, tmp_path):
    # The checker says passed, but it also listed a made-up claim: code sends it back.
    models["writer"], models["checker"] = [WRITER, WRITER], [BAD, OK]
    r = main.run_pipeline(tmp_path, "x", mode="lean")
    assert r["attempts"] == 2
    rewrite = models["prompts"][2][1]
    assert BODY in rewrite and "删掉编造的测试" in rewrite and "编造的经历" in rewrite


def test_writer_retries_once_when_sections_are_missing(models, tmp_path):
    models["writer"], models["checker"] = ["好的，下面是稿子", WRITER], [OK]
    assert main.run_pipeline(tmp_path, "x", mode="lean")["action"] == "publish"
    models["writer"] = ["没有标记", "还是没有"]
    with pytest.raises(all_agents.ModelOutputError):
        main.run_pipeline(tmp_path, "y", mode="lean")
    assert (tmp_path / "y" / "raw_script.txt").exists()
    assert json.loads((tmp_path / "y" / "usage.json").read_text())["calls"] == 2


def test_quotes_in_the_script_do_not_break_the_writer(models, tmp_path):
    models["writer"] = [WRITER.replace(BODY, BODY + '\n他说"直接开始"，然后{点发送}')]
    models["checker"] = [OK]
    main.run_pipeline(tmp_path, "x", mode="lean")
    assert '"直接开始"' in json.loads((tmp_path / "x" / "04_script_v1.json").read_text(encoding="utf-8"))["script"]


def _full_agents(monkeypatch):
    monkeypatch.setattr(main, "run_topic_agent", lambda t: TOPIC)
    monkeypatch.setattr(main, "run_structure_agent", lambda t: STRUCTURE)
    monkeypatch.setattr(main, "run_script_agent", lambda s, r=None: make_script())
    monkeypatch.setattr(main, "run_emotion_agent", lambda s: {**s, "emotion_changes": []})
    monkeypatch.setattr(main, "run_review_agent", lambda s: dict(GOOD_REVIEW))
    monkeypatch.setattr(main, "run_publish_agent", lambda s, t: PUBLISH)


def test_compare_is_blind_and_survives_a_failed_run(models, monkeypatch, tmp_path, capsys):
    _full_agents(monkeypatch)
    trend = {**TREND, "candidate_topics": [{"title": f"题{i}", "category": f"c{i}"} for i in range(3)]}
    monkeypatch.setattr(main, "run_trend_agent", lambda past=None: trend)
    models["writer"], models["checker"] = [WRITER, "坏", "坏", WRITER], [OK, OK]
    assert compare.run(types.SimpleNamespace(out=tmp_path, topics=3, max_cost=3)) == 0
    root = next(tmp_path.iterdir())
    page = (root / "blind.md").read_text(encoding="utf-8")
    assert "### 1A" in page and "### 3B" in page and "### 2A" not in page
    assert not any(w in page for w in ("Agent", "full", "lean"))
    key = json.loads((root / "key.json").read_text(encoding="utf-8"))
    picks = [next(l for l, m in r["order"].items() if m == "lean") for r in key["rounds"] if r["round"] != 2]
    assert compare.tally(key, picks) == {"full": 0, "lean": 2, "tie": 0}
    assert "| 跑完 | 3/3 | 2/3 |" in compare.report(key, compare.tally(key, ["tie", "平"]))


def test_compare_stops_at_the_cost_limit(models, monkeypatch, tmp_path):
    _full_agents(monkeypatch)
    trend = {**TREND, "candidate_topics": [{"title": f"题{i}", "category": f"c{i}"} for i in range(3)]}
    monkeypatch.setattr(main, "run_trend_agent", lambda past=None: trend)
    models["writer"], models["checker"] = [WRITER] * 3, [OK] * 3
    compare.run(types.SimpleNamespace(out=tmp_path, topics=3, max_cost=0.02))
    key = json.loads(next(tmp_path.glob("*/key.json")).read_text(encoding="utf-8"))
    assert len(key["rounds"]) == 1


def test_wrong_number_of_picks_is_refused():
    with pytest.raises(SystemExit):
        compare.tally({"rounds": []}, ["A"])
