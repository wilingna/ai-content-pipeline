import json
import os
import sys
from datetime import datetime
from pathlib import Path
from agents.all_agents import (
    run_trend_agent, run_topic_agent, run_structure_agent,
    run_script_agent, run_emotion_agent, run_review_agent, run_publish_agent,
    _load_profile, USAGE_LOG
)
from agents.lean import run_writer_agent, run_checker_agent
from utils.validators import (
    validate_trend, validate_topic, validate_structure, validate_script, validate_review,
    validate_publish, count_chars, max_script_chars, LENGTH_TOLERANCE,
)
from utils.routers import route_after_review, hard_fail_reasons
from utils.json_io import save_state

MAX_REWRITE = 2

class PipelineError(RuntimeError):
    """A stage produced output that failed its schema check."""


def _check(stage, result):
    ok, errors = result
    if not ok:
        raise PipelineError(f"{stage} 校验失败: {errors}")


STAGES = ["trend", "topic", "structure", "script", "emotion", "review", "publish"]


def new_run_id():
    return datetime.now().strftime("%Y-%m-%d-%H%M%S")


def _status(run_dir, stage, state, **extra):
    """Write runs/<id>/status.json so the Web UI (or anyone) can follow a run."""
    save_state(run_dir / "status.json", {
        "stage": stage, "state": state, "updated": datetime.now().isoformat(timespec="seconds"),
        **extra,
    })


def run_pipeline(runs_root="runs", run_id=None, mode="lean", trend=None):
    """mode: "lean" = one writer + one checker, "full" = the original seven agents.

    Pass `trend` to skip the search and work from an existing result.
    """
    run_dir = Path(runs_root) / (run_id or new_run_id())
    run_dir.mkdir(parents=True, exist_ok=True)
    stage = "start"
    try:
        runner = {"full": _run, "lean": _run_lean}[mode]
        result = runner(run_dir, lambda s, **kw: _status(run_dir, s, "running", mode=mode, **kw), trend)
    except Exception as e:
        current = json.loads((run_dir / "status.json").read_text(encoding="utf-8")) \
            if (run_dir / "status.json").exists() else {}
        failed_stage = current.get("stage", stage)
        extra = {}
        raw = getattr(e, "raw", "")
        if raw:  # keep the model's exact reply so a bad output can be diagnosed
            raw_file = run_dir / f"raw_{failed_stage}.txt"
            raw_file.write_text(raw, encoding="utf-8")
            extra["raw_file"] = raw_file.name
        _status(run_dir, failed_stage, "failed", mode=mode, error=str(e), **extra)
        raise
    finally:  # a failed run costs money too, so always keep the usage
        save_state(run_dir / "usage.json", {"calls": len(USAGE_LOG), "log": USAGE_LOG})
    _status(run_dir, "publish", "done", mode=mode, action=result["action"], attempts=result["attempts"])
    return result


def recent_topics(runs_root, limit=20):
    """Topics already produced in earlier runs, newest first, so the trend agent avoids repeats."""
    out = []
    root = Path(runs_root)
    if root.is_dir():
        for d in sorted(root.iterdir(), reverse=True):
            f = d / "02_topic.json"
            if f.is_file():
                try:
                    t = json.loads(f.read_text(encoding="utf-8")).get("topic")
                except (OSError, ValueError):
                    continue
                if t:
                    out.append(t)
            if len(out) >= limit:
                break
    return out


def _search(run_dir, mark, trend):
    mark("trend")
    if trend is None:
        trend = run_trend_agent(recent_topics(run_dir.parent))
    save_state(run_dir / "01_trend.json", trend)
    _check("趋势情报", validate_trend(trend))
    return trend


def _add_length_check(review, script, char_limit):
    if char_limit:  # length is judged in code, not by the models
        review["length_check"] = {"chars": count_chars(script.get("script")),
                                  "limit": char_limit, "tolerance": LENGTH_TOLERANCE}


def _rewrite_notes(review):
    parts = [review.get("rewrite_instruction") or ""] + hard_fail_reasons(review)
    return "；".join(p for p in parts if p)


def _run_lean(run_dir, mark, trend=None):
    """Two agents: one writes, a different model checks. Same code gate as the full version."""
    profile = _load_profile()
    ending, banned = profile.get("signature_ending"), profile.get("banned_words", [])
    char_limit = max_script_chars(profile.get("script_length"))
    USAGE_LOG.clear()
    print(f"\n🚀 FLUX\n📁 {run_dir}\n")

    print("【搜索】近期真实发生的事...")
    trend = _search(run_dir, mark, trend)
    previous = problems = None
    for attempt in range(MAX_REWRITE + 1):
        mark("script", attempt=attempt + 1)
        print(f"【1/2】写作{'（重写）' if attempt else ''}...")
        draft = run_writer_agent(trend, previous, problems)
        script = draft["script"]
        save_state(run_dir / "02_topic.json", draft["topic"])
        save_state(run_dir / f"04_script_v{attempt+1}.json", script)
        save_state(run_dir / "07_publish.json", draft["publish"])
        _check("选题", validate_topic(draft["topic"]))
        _check("脚本", validate_script(script, ending=ending, banned=banned))
        _check("多平台物料", validate_publish(draft["publish"]))

        mark("review", attempt=attempt + 1)
        print(f"【2/2】审稿（第{attempt+1}次）...")
        review = run_checker_agent(script, draft["topic"].get("sources"))
        _add_length_check(review, script, char_limit)
        save_state(run_dir / f"06_review_v{attempt+1}.json", review)
        _check("质检", validate_review(review))
        action = route_after_review(review)
        print(f"  评分: {review.get('total_score')}/10 → {action}  {'；'.join(hard_fail_reasons(review))}")
        if action == "publish":
            break
        previous, problems = script["script"], _rewrite_notes(review)
    mark("publish")
    if action != "publish":
        print("  ⚠️ 最后一稿仍未通过质检，发布前请自己看一遍")
    print(f"\n🎉 完成 📁 {run_dir}\n")
    return {"run_dir": str(run_dir), "action": action, "attempts": attempt + 1, "publish": draft["publish"]}


def _run(run_dir, mark, trend=None):
    profile = _load_profile()
    ending = profile.get("signature_ending")
    banned = profile.get("banned_words", [])
    char_limit = max_script_chars(profile.get("script_length"))
    USAGE_LOG.clear()
    print(f"\n{'='*50}\n🚀 FLUX（7 Agent）\n📁 {run_dir}\n{'='*50}\n")

    print("【1/7】趋势情报官 自动搜索今日趋势...")
    trend = _search(run_dir, mark, trend)
    print(f"  ✅ 找到 {len(trend.get('candidate_topics', []))} 个候选选题")
    for i, t in enumerate(trend.get('candidate_topics', []), 1):
        print(f"     {i}. {t['title']} (潜力分: {t.get('viral_score', '?')})")
    print()

    mark("topic")
    print("【2/7】选题总监 结合创作者画像选出最优选题...")
    topic = run_topic_agent(trend)
    save_state(run_dir / "02_topic.json", topic)
    _check("选题", validate_topic(topic))
    print(f"  ✅ 选定：{topic.get('topic', '')}")
    print(f"  原因：{topic.get('selection_reason', '')[:50]}\n")

    mark("structure")
    print("【3/7】结构架构师...")
    structure = run_structure_agent(topic)
    save_state(run_dir / "03_structure.json", structure)
    _check("结构", validate_structure(structure))
    print(f"  ✅ 结构完成\n")

    rewrite_instruction = None
    script = None
    emotion_script = None

    for attempt in range(MAX_REWRITE + 1):
        mark("script", attempt=attempt + 1)
        print(f"【4/7】脚本工程师{'（重写）' if attempt > 0 else ''}...")
        script = run_script_agent(structure, rewrite_instruction)
        save_state(run_dir / f"04_script_v{attempt+1}.json", script)
        _check("脚本", validate_script(script, ending=ending, banned=banned))
        print(f"  ✅ 脚本完成 ({script.get('word_count', '?')}字)\n")

        mark("emotion", attempt=attempt + 1)
        print(f"【5/7】情绪导演...")
        emotion_script = run_emotion_agent(script)
        save_state(run_dir / f"05_emotion_v{attempt+1}.json", emotion_script)
        _check("情绪优化", validate_script(emotion_script, ending=ending, banned=banned))
        changes = emotion_script.get('emotion_changes', [])
        print(f"  ✅ 情绪优化: {'; '.join(changes[:2])}\n")

        mark("review", attempt=attempt + 1)
        print(f"【6/7】AI编辑部 三方质检（第{attempt+1}次）...")
        review = run_review_agent(emotion_script)
        _add_length_check(review, emotion_script, char_limit)
        save_state(run_dir / f"06_review_v{attempt+1}.json", review)
        _check("质检", validate_review(review))

        score = review.get("total_score", 0)
        action = route_after_review(review)
        print(f"  评分: {score}/10 | {review.get('review_summary', '')}")
        print(f"  → 决策: {action}")
        for reason in hard_fail_reasons(review):
            print(f"     硬性退回: {reason}")

        if action == "publish":
            print("  ✅ 质检通过\n")
            break
        elif attempt < MAX_REWRITE:
            rewrite_instruction = _rewrite_notes(review)
            print(f"  🔁 退回重写: {rewrite_instruction[:60]}...\n")
        else:
            print("  ⚠️ 达到最大重写次数，强制继续\n")

    mark("publish")
    print("【7/7】发布总监...")
    publish = run_publish_agent(emotion_script, topic)
    save_state(run_dir / "07_publish.json", publish)
    _check("多平台物料", validate_publish(publish))
    print("  ✅ 四平台物料完成\n")

    print(f"{'='*50}\n🎉 完成\n📁 {run_dir}\n{'='*50}\n")

    for platform, content in publish.get("platforms", {}).items():
        print(f"【{platform}】")
        print(f"  标题: {content.get('title', '')}")
        print(f"  Tags: {' '.join(content.get('tags', []))}")
        print()

    return {"run_dir": str(run_dir), "action": action, "attempts": attempt + 1, "publish": publish}


if __name__ == "__main__":
    try:
        run_pipeline(mode="full" if "--full" in sys.argv[1:] else "lean")
    except PipelineError as e:
        print(f"  ❌ {e}")
        sys.exit(1)
