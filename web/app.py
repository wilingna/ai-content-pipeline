"""FLUX Web UI — run the pipeline and inspect every stage in the browser.

    python3 web/app.py        # then open http://127.0.0.1:5050

Runs on your own computer only (127.0.0.1). The API key stays in .env; the UI
only reports whether one is set, never its value.
"""
import json
import os
import re
import sys
import threading
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_from_directory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import main  # noqa: E402
from agents import all_agents  # noqa: E402

RUNS = ROOT / "runs"
PROFILE = ROOT / "user_profile.json"
RUN_ID = re.compile(r"^\d{4}-\d{2}-\d{2}-\d{6}$")
MODEL_VARS = ["TREND_MODEL", "TOPIC_MODEL", "STRUCTURE_MODEL", "SCRIPT_MODEL", "EMOTION_MODEL",
              "REVIEW_EDITOR_MODEL", "REVIEW_CRITIC_MODEL", "REVIEW_FINAL_MODEL", "PUBLISH_MODEL"]

_lock = threading.Lock()
_active = {"id": None}


def _read(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def create_app(runs_root=RUNS, profile_path=PROFILE, runner=None):
    """runner(run_id) runs the pipeline; tests pass a fake one."""
    app = Flask(__name__, static_folder=None)
    app.json.sort_keys = False  # keep the order the models wrote (dimensions, platforms)
    runs_root = Path(runs_root)
    runner = runner or (lambda run_id: main.run_pipeline(runs_root=runs_root, run_id=run_id))

    def run_dir(run_id):
        if not RUN_ID.match(run_id or ""):
            abort(404)
        d = runs_root / run_id
        if not d.is_dir():
            abort(404)
        return d

    @app.get("/")
    def index():
        return send_from_directory(Path(__file__).parent, "index.html")

    @app.get("/api/config")
    def config():
        return jsonify({
            "api_key_set": bool(os.environ.get("OPENROUTER_API_KEY")),
            "models": {k: all_agents.model_for(k) for k in MODEL_VARS},
            "max_rewrite": main.MAX_REWRITE,
        })

    @app.get("/api/profile")
    def get_profile():
        return jsonify(_read(Path(profile_path)) or {})

    @app.put("/api/profile")
    def put_profile():
        data = request.get_json(silent=True)
        required = ["creator", "content_niche", "target_audience", "tone", "signature_ending"]
        if not isinstance(data, dict) or any(not data.get(k) for k in required):
            return jsonify({"error": f"必须填写: {', '.join(required)}"}), 400
        Path(profile_path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return jsonify({"ok": True})

    @app.get("/api/runs")
    def list_runs():
        out = []
        if runs_root.is_dir():
            for d in sorted(runs_root.iterdir(), reverse=True):
                if d.is_dir() and RUN_ID.match(d.name):
                    status = _read(d / "status.json") or {}
                    topic = _read(d / "02_topic.json") or {}
                    out.append({"id": d.name, "state": status.get("state", "unknown"),
                                "stage": status.get("stage"), "topic": topic.get("topic")})
        return jsonify(out[:50])

    @app.post("/api/runs")
    def start_run():
        if not _lock.acquire(blocking=False):
            return jsonify({"error": "已有一轮正在运行", "id": _active["id"]}), 409
        run_id = main.new_run_id()
        (runs_root / run_id).mkdir(parents=True, exist_ok=True)
        main._status(runs_root / run_id, "start", "running")
        _active["id"] = run_id

        def work():
            try:
                runner(run_id)
            except Exception:
                pass  # run_pipeline already wrote the failure to status.json
            finally:
                _active["id"] = None
                _lock.release()

        threading.Thread(target=work, daemon=True).start()
        return jsonify({"id": run_id}), 202

    @app.get("/api/runs/<run_id>")
    def get_run(run_id):
        d = run_dir(run_id)
        files = {p.stem: _read(p) for p in sorted(d.glob("*.json")) if p.name != "status.json"}
        gate = {k: main.hard_fail_reasons(v) for k, v in files.items()
                if k.startswith("06_review") and isinstance(v, dict)}
        return jsonify({"id": run_id, "status": _read(d / "status.json") or {}, "files": files,
                        "gate": gate})

    return app


if __name__ == "__main__":
    port = int(os.environ.get("FLUX_PORT", "5050"))
    print(f"FLUX Web UI → http://127.0.0.1:{port}")
    create_app().run(host="127.0.0.1", port=port, debug=False)
