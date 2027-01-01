"""Web UI API, with the pipeline itself mocked (see test_pipeline.py fixtures)."""
import json
import time

import pytest

pytest.importorskip("flask")

import main  # noqa: E402
from web.app import create_app  # noqa: E402
from test_pipeline import GOOD_REVIEW, BAD_REVIEW, agents  # noqa: E402,F401


@pytest.fixture
def client(tmp_path, agents):  # noqa: F811
    _, reviews = agents
    reviews.extend([BAD_REVIEW, GOOD_REVIEW])
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps({"creator": "x", "content_niche": "AI", "target_audience": "HR",
                                   "tone": "real", "signature_ending": "下期见"}, ensure_ascii=False),
                       encoding="utf-8")
    runs = tmp_path / "runs"
    app = create_app(runs_root=runs, profile_path=profile,
                     runner=lambda run_id: main.run_pipeline(runs, run_id, mode="full"))
    return app.test_client(), tmp_path


def wait_done(c, run_id, timeout=5):
    end = time.time() + timeout
    while time.time() < end:
        st = c.get(f"/api/runs/{run_id}").get_json()["status"]
        if st.get("state") in ("done", "failed"):
            return st
        time.sleep(0.05)
    raise AssertionError("run did not finish")


def test_index_served(client):
    c, _ = client
    r = c.get("/")
    assert r.status_code == 200 and "FLUX" in r.get_data(as_text=True)


def test_config_never_returns_the_key(client, monkeypatch):
    c, _ = client
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-secret-value")
    body = c.get("/api/config").get_data(as_text=True)
    assert "sk-or-secret-value" not in body
    assert json.loads(body)["api_key_set"] is True


def test_start_run_then_read_every_stage(client):
    c, _ = client
    r = c.post("/api/runs")
    assert r.status_code == 202
    run_id = r.get_json()["id"]
    status = wait_done(c, run_id)
    assert status["state"] == "done" and status["attempts"] == 2
    run = c.get(f"/api/runs/{run_id}").get_json()
    assert {"01_trend", "07_publish", "06_review_v1", "06_review_v2", "usage"} <= set(run["files"])
    assert run["gate"]["06_review_v1"]  # first draft was stopped by the hard rules
    assert run["gate"]["06_review_v2"] == []
    listed = c.get("/api/runs").get_json()
    assert listed[0]["id"] == run_id and listed[0]["state"] == "done"


def test_failed_run_reports_stage_and_error(client, monkeypatch):
    c, _ = client
    monkeypatch.setattr(main, "run_topic_agent", lambda t: {"topic": "only a title"})
    run_id = c.post("/api/runs").get_json()["id"]
    status = wait_done(c, run_id)
    assert status["state"] == "failed" and status["stage"] == "topic"


@pytest.mark.parametrize("bad", ["../../etc", "2026-11-28-120000x", "nope"])
def test_run_ids_are_validated(client, bad):
    c, _ = client
    assert c.get(f"/api/runs/{bad}").status_code == 404


def test_profile_round_trip_and_validation(client):
    c, tmp = client
    assert c.get("/api/profile").get_json()["creator"] == "x"
    assert c.put("/api/profile", json={"creator": ""}).status_code == 400
    new = {"creator": "小林", "content_niche": "AI", "target_audience": "创作者", "tone": "真实",
           "signature_ending": ""}  # an empty closing line is allowed
    assert c.put("/api/profile", json=new).status_code == 200
    saved = json.loads((tmp / "profile.json").read_text(encoding="utf-8"))
    assert saved["creator"] == "小林"


def test_page_script_has_no_syntax_errors(tmp_path):
    import shutil
    import subprocess
    from pathlib import Path
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    html = (Path(__file__).resolve().parent.parent / "web" / "index.html").read_text(encoding="utf-8")
    js = html[html.index("<script>") + len("<script>"):html.index("</script>")]
    f = tmp_path / "page.js"
    f.write_text(js, encoding="utf-8")
    result = subprocess.run([node, "--check", str(f)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_web_runs_two_agents_by_default(tmp_path, monkeypatch):
    from test_pipeline import PUBLISH, TOPIC, TREND
    from conftest import make_script
    monkeypatch.setattr(main, "run_trend_agent", lambda past=None: TREND)
    monkeypatch.setattr(main, "run_writer_agent", lambda *a: {"topic": TOPIC, "script": make_script(), "publish": PUBLISH})
    monkeypatch.setattr(main, "run_checker_agent", lambda *a: dict(GOOD_REVIEW))
    c = create_app(runs_root=tmp_path).test_client()
    run_id = c.post("/api/runs").get_json()["id"]
    status = wait_done(c, run_id)
    assert status["state"] == "done" and status["mode"] == "lean"
