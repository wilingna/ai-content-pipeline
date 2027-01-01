"""Model defaults and the .env updater."""
import types

import pytest

from agents import all_agents
from scripts.update_models import template_models, update, main as update_main


def test_defaults_use_latest_aliases():
    for var, slug in all_agents.DEFAULT_MODELS.items():
        assert slug.startswith("~") or var == "TREND_MODEL", f"{var} is pinned: {slug}"


def test_env_overrides_default(monkeypatch):
    monkeypatch.setenv("SCRIPT_MODEL", "anthropic/claude-opus-5.5")
    assert all_agents.model_for("SCRIPT_MODEL") == "anthropic/claude-opus-5.5"
    monkeypatch.setenv("SCRIPT_MODEL", "")
    assert all_agents.model_for("SCRIPT_MODEL") == all_agents.DEFAULT_MODELS["SCRIPT_MODEL"]


def test_usage_log_records_resolved_model(monkeypatch):
    class FakeClient:
        def __init__(self, **kw):
            self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

        def create(self, **kw):
            msg = types.SimpleNamespace(content="ok")
            return types.SimpleNamespace(
                model="anthropic/claude-sonnet-5.5-20260928",
                usage=types.SimpleNamespace(prompt_tokens=1, completion_tokens=2),
                choices=[types.SimpleNamespace(message=msg)])

    monkeypatch.setattr(all_agents, "OpenAI", FakeClient)
    all_agents.USAGE_LOG.clear()
    assert all_agents._call_llm("hi", "~anthropic/claude-sonnet-latest") == "ok"
    row = all_agents.USAGE_LOG[-1]
    assert row["model"] == "~anthropic/claude-sonnet-latest"
    assert row["resolved"] == "anthropic/claude-sonnet-5.5-20260928"


def test_update_replaces_models_and_keeps_key():
    models = template_models("OPENROUTER_API_KEY=sk-or-...\nSCRIPT_MODEL=~anthropic/claude-sonnet-latest\nTOPIC_MODEL=~openai/gpt-sol-latest\n")
    env = "OPENROUTER_API_KEY=sk-or-real\nSCRIPT_MODEL=anthropic/claude-sonnet-4.6\n# note\n"
    new, changes = update(env, models)
    assert "OPENROUTER_API_KEY=sk-or-real" in new and "# note" in new
    assert "SCRIPT_MODEL=~anthropic/claude-sonnet-latest" in new
    assert "TOPIC_MODEL=~openai/gpt-sol-latest" in new  # missing line added
    assert ("SCRIPT_MODEL", "anthropic/claude-sonnet-4.6", "~anthropic/claude-sonnet-latest") in changes


def test_update_main_on_files(tmp_path):
    (tmp_path / ".env.template").write_text("X_MODEL=~a/b-latest\n", encoding="utf-8")
    (tmp_path / ".env").write_text("OPENROUTER_API_KEY=k\nX_MODEL=a/b-1\n", encoding="utf-8")
    assert update_main(tmp_path / ".env", tmp_path / ".env.template") == 0
    assert (tmp_path / ".env").read_text(encoding="utf-8") == "OPENROUTER_API_KEY=k\nX_MODEL=~a/b-latest\n"
    assert update_main(tmp_path / "missing.env", tmp_path / ".env.template") == 1


def test_rate_limit_is_retried_but_bad_request_is_not(monkeypatch):
    import types
    import pytest

    class ApiError(Exception):
        def __init__(self, code):
            super().__init__(f"HTTP {code}")
            self.status_code = code

    reply = types.SimpleNamespace(
        model="m", usage=None,
        choices=[types.SimpleNamespace(message=types.SimpleNamespace(content="ok"))])
    calls = []

    def fake_client(outcomes):
        def create(**kwargs):
            calls.append(1)
            result = outcomes.pop(0)
            if isinstance(result, Exception):
                raise result
            return result
        return lambda **kw: types.SimpleNamespace(
            chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=create)))

    monkeypatch.setattr(all_agents.time, "sleep", lambda s: None)
    monkeypatch.setattr(all_agents, "OpenAI", fake_client([ApiError(429), ApiError(503), reply]))
    assert all_agents._call_llm("hi", "m") == "ok"
    assert len(calls) == 3

    calls.clear()
    monkeypatch.setattr(all_agents, "OpenAI", fake_client([ApiError(400)]))
    with pytest.raises(ApiError):
        all_agents._call_llm("hi", "m")
    assert len(calls) == 1
