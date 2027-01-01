"""Print the newest run as Markdown: the final script, the platform copy and what it cost."""
import json
import sys
from pathlib import Path


def render(run_dir):
    read = lambda name: json.loads((run_dir / name).read_text(encoding="utf-8")) if (run_dir / name).exists() else {}
    status, usage = read("status.json"), read("usage.json").get("log", [])
    out = [f"# {read('02_topic.json').get('topic') or run_dir.name}", ""]
    if status.get("state") == "failed":
        out += [f"失败：{status.get('error', '')}", ""]
    elif status.get("action") == "rewrite":
        out += ["**最后一稿仍未通过质检，发布前请自己看一遍。**", ""]
    drafts = sorted(run_dir.glob("05_emotion_v*.json")) or sorted(run_dir.glob("04_script_v*.json"))
    if drafts:
        out += ["```text", json.loads(drafts[-1].read_text(encoding="utf-8"))["script"], "```", ""]
    for name, kit in (read("07_publish.json").get("platforms") or {}).items():
        out.append(f"- {name}：{kit.get('title', '')}（封面：{kit.get('cover_text', '')}）")
    for f in sorted(run_dir.glob("06_review_v*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        out.append(f"- 审稿 {f.stem[-1]}：{r.get('total_score')} 分，{r.get('review_summary', '')}")
    cost = sum(u.get("cost") or 0 for u in usage)
    out += ["", f"{len(usage)} 次调用，${cost:.3f}，{sum(u.get('seconds') or 0 for u in usage):.0f} 秒"]
    return "\n".join(out)


if __name__ == "__main__":
    runs = sorted(p for p in Path("runs").glob("*") if p.is_dir())
    print(render(runs[-1]) if runs else "没有运行记录")
    sys.exit(0)
