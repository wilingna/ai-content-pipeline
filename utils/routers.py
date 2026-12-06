"""Review routing: hard rules live in code, judgment lives in the models.

The editorial board (3 models) produces scores and critiques. Whether a draft
ships is decided here, deterministically, so the gate can be unit-tested and
cannot be talked out of its rules by a model.
"""

PASS_THRESHOLD = 7.0
MIN_APPLICABILITY = 1.5
MIN_HOOK = 1.5


def _non_empty(items):
    return [x for x in (items or []) if str(x).strip()]


def hard_fail_reasons(review_result):
    """Reasons that force a rewrite no matter what the total score says."""
    reasons = []
    editor = review_result.get("editor_score") or {}
    critic = review_result.get("critic_feedback") or {}

    dims = editor.get("dimension_scores") or {}
    for name, floor in (("可应用", MIN_APPLICABILITY), ("开头抓力", MIN_HOOK)):
        value = dims.get(name)
        if value is None:
            continue
        try:
            if float(value) < floor:
                reasons.append(f"{name}维度 {value} < {floor}")
        except (TypeError, ValueError):
            reasons.append(f"{name}维度分数无法解析: {value!r}")

    if _non_empty(editor.get("vague_tool_expressions")):
        reasons.append("主编发现模糊工具表达")
    if _non_empty(critic.get("vague_tool_issues")):
        reasons.append("毒舌编辑发现模糊工具问题")
    if _non_empty(critic.get("fabricated_claims")):
        reasons.append("发现编造的经历或无法核实的产品信息")

    length = review_result.get("length_check") or {}
    chars, limit = length.get("chars"), length.get("limit")
    if chars and limit and chars > limit * length.get("tolerance", 1.2):
        reasons.append(f"字数 {chars} 超过上限 {limit} 的 20%，请精简到 {limit} 字以内")
    return reasons


def route_after_review(review_result):
    """Return "publish" or "rewrite".

    Order of precedence:
    1. Any hard rule violated -> rewrite.
    2. The final judge said passed: False -> rewrite (a high score cannot override it).
    3. passed: True, or no verdict but score >= threshold -> publish.
    """
    if hard_fail_reasons(review_result):
        return "rewrite"

    passed = review_result.get("passed")
    if passed is False:
        return "rewrite"

    try:
        score = float(review_result.get("total_score", 0) or 0)
    except (TypeError, ValueError):
        score = 0.0

    if passed is True and "total_score" not in review_result:
        return "publish"
    return "publish" if score >= PASS_THRESHOLD else "rewrite"
