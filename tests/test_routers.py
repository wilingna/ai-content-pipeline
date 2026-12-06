import pytest
from utils.routers import route_after_review, hard_fail_reasons


def review(**kw):
    base = {
        "passed": True,
        "total_score": 8,
        "editor_score": {"dimension_scores": {"可应用": 2}, "vague_tool_expressions": []},
        "critic_feedback": {"vague_tool_issues": []},
    }
    base.update(kw)
    return base


def test_clean_pass_publishes():
    assert route_after_review(review()) == "publish"


def test_judge_rejection_beats_high_score():
    # Regression: the old router published any draft scoring >= 7,
    # even when the final judge had explicitly said passed: false.
    assert route_after_review(review(passed=False, total_score=9)) == "rewrite"


def test_vague_tool_expression_forces_rewrite():
    r = review(editor_score={"dimension_scores": {"可应用": 2}, "vague_tool_expressions": ["扔给AI处理"]})
    assert route_after_review(r) == "rewrite"
    assert hard_fail_reasons(r) == ["主编发现模糊工具表达"]


def test_critic_vague_issue_forces_rewrite():
    r = review(critic_feedback={"vague_tool_issues": ["某AI工具"]})
    assert route_after_review(r) == "rewrite"


def test_empty_strings_are_not_issues():
    r = review(critic_feedback={"vague_tool_issues": ["", "  "]})
    assert route_after_review(r) == "publish"


@pytest.mark.parametrize("score,expected", [(0, "rewrite"), (1, "rewrite"), (1.5, "publish"), (2, "publish")])
def test_applicability_floor(score, expected):
    r = review(editor_score={"dimension_scores": {"可应用": score}, "vague_tool_expressions": []})
    assert route_after_review(r) == expected


def test_passed_true_but_low_score_rewrites():
    assert route_after_review(review(total_score=6.5)) == "rewrite"


def test_no_verdict_falls_back_to_threshold():
    r = review()
    del r["passed"]
    assert route_after_review(r) == "publish"
    assert route_after_review({**r, "total_score": 6.9}) == "rewrite"


def test_weak_hook_forces_rewrite():
    r = review(editor_score={"dimension_scores": {"可应用": 2, "开头抓力": 1}, "vague_tool_expressions": []})
    assert route_after_review(r) == "rewrite"
    assert hard_fail_reasons(r) == ["开头抓力维度 1 < 1.5"]


def test_fabricated_claims_force_rewrite():
    r = review(critic_feedback={"vague_tool_issues": [], "fabricated_claims": ["我上周测了五个AI"]})
    assert route_after_review(r) == "rewrite"
    assert "发现编造的经历或无法核实的产品信息" in hard_fail_reasons(r)


@pytest.mark.parametrize("chars,expected", [(900, "publish"), (901, "rewrite")])
def test_length_rule_allows_twenty_percent(chars, expected):
    r = review(length_check={"chars": chars, "limit": 750, "tolerance": 1.2})
    assert route_after_review(r) == expected
