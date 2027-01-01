"""Point the model lines in your .env at the defaults in .env.template.

    python scripts/update_models.py

Keeps your API key and every other line; only *_MODEL lines are replaced or added.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MODEL_LINE = re.compile(r"^\s*([A-Z_]+_MODEL)\s*=")


def template_models(template_text):
    out = {}
    for line in template_text.splitlines():
        m = MODEL_LINE.match(line)
        if m:
            out[m.group(1)] = line.split("=", 1)[1].strip()
    return out


def update(env_text, models):
    seen, lines, changes = set(), [], []
    for line in env_text.splitlines():
        m = MODEL_LINE.match(line)
        if m and m.group(1) in models:
            name = m.group(1)
            old = line.split("=", 1)[1].strip()
            if old != models[name]:
                changes.append((name, old, models[name]))
            lines.append(f"{name}={models[name]}")
            seen.add(name)
        else:
            lines.append(line)
    for name, value in models.items():
        if name not in seen:
            lines.append(f"{name}={value}")
            changes.append((name, "(none)", value))
    return "\n".join(lines) + "\n", changes


def main(env_path=ROOT / ".env", template_path=ROOT / ".env.template"):
    env_path, template_path = Path(env_path), Path(template_path)
    if not env_path.exists():
        print("没有找到 .env，请先运行: cp .env.template .env")
        return 1
    new_text, changes = update(env_path.read_text(encoding="utf-8"),
                               template_models(template_path.read_text(encoding="utf-8")))
    env_path.write_text(new_text, encoding="utf-8")
    if not changes:
        print("模型配置已经是最新的，无需修改。")
    for name, old, new in changes:
        print(f"{name}: {old} -> {new}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
