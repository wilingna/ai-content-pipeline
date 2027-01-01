"""Shared fixtures. No test here calls a real model or needs an API key."""
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Let the suite run even where the openai SDK isn't installed: every model call is mocked.
try:
    import openai  # noqa: F401
except ImportError:
    stub = types.ModuleType("openai")
    stub.OpenAI = lambda **kw: (_ for _ in ()).throw(RuntimeError("real API call in tests"))
    sys.modules["openai"] = stub

import pytest  # noqa: E402

ENDING = "今天就分享到这里。乾坤未定，下期见。"


def make_script(chars=400, ending=ENDING):
    body = "用Claude整理周报，因为它中文长文理解强。打开Claude，新建对话，粘贴文字稿，点发送。"
    text = (body * (chars // len(body) + 1))[:chars]
    return {"script": text + "\n\n" + ending, "word_count": chars}


@pytest.fixture
def script():
    return make_script()
