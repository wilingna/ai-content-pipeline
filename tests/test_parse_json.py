import pytest
from agents.all_agents import _parse_json


@pytest.mark.parametrize("raw", [
    '{"a": 1}',
    '```json\n{"a": 1}\n```',
    '```\n{"a": 1}\n```',
    '```json\n{"a": 1}\n```\n希望对你有帮助！',
    '好的，这是结果：{"a": 1} 以上。',
])
def test_parses_common_model_reply_shapes(raw):
    assert _parse_json(raw) == {"a": 1}


def test_keeps_chinese_and_nested_values():
    raw = '{"script": "第一句\\n第二句", "tags": ["AI", "职场"]}'
    assert _parse_json(raw)["tags"] == ["AI", "职场"]


@pytest.mark.parametrize("raw", ["not json at all", "[1, 2, 3]", "", None])
def test_rejects_non_object_replies(raw):
    with pytest.raises(ValueError):
        _parse_json(raw)


def test_accepts_real_line_breaks_inside_strings():
    # Models often put real newlines in a JSON string; strict JSON rejects them.
    raw = '{"script": "第一句\n第二句"}'
    assert _parse_json(raw)["script"] == "第一句\n第二句"


def test_accepts_unclosed_code_fence():
    assert _parse_json('```json\n{"a": 1}') == {"a": 1}


@pytest.mark.parametrize("raw,key,expected", [
    ('{"weak_points": ["第1句"你收藏的东西"太长", "结尾弱"], "score": 7}', "weak_points",
     ['第1句"你收藏的东西"太长', "结尾弱"]),
    ('{"a": "他说"好"", "b": ["x"]}', "a", '他说"好"'),
    ('```json\n{"v": ["把内容"扔给AI"处理"]}\n```', "v", ['把内容"扔给AI"处理']),
])
def test_unescaped_quotes_inside_chinese_strings(raw, key, expected):
    # Regression: review replies quoting the script with ASCII quotes broke the run.
    assert _parse_json(raw)[key] == expected


def test_properly_escaped_quotes_untouched():
    assert _parse_json('{"ok": "a \\"b\\" c"}') == {"ok": 'a "b" c'}
