"""Blind test: seven agents against two, on the same topics.

    python3 scripts/compare.py run --topics 3 --max-cost 3
    python3 scripts/compare.py reveal compare/<id> A B tie

`run` calls real models. It writes blind.md (drafts labelled A and B in random order)
and keeps the answers in key.json. Read blind.md first, then `reveal`.
"""
import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import main  # noqa: E402
from utils.json_io import load_state, save_state  # noqa: E402

NAMES = {"full": "7 Agent", "lean": "2 Agent"}


def usage_totals(log):
    return {"calls": len(log), "cost": round(sum(u.get("cost") or 0 for u in log), 4),
            "seconds": round(sum(u.get("seconds") or 0 for u in log), 1),
            "cost_known": all(u.get("cost") is not None for u in log)}


def pick_topics(trend, n):
    """Up to n candidates, different categories first."""
    items, seen, first, rest = trend["candidate_topics"], set(), [], []
    for t in items:
        (rest if t.get("category") in seen else first).append(t)
        seen.add(t.get("category"))
    return (first + rest)[:n]


def one_run(root, i, mode, trend):
    run_dir = root / "runs" / f"{i}-{mode}"
    out = {"mode": mode, "dir": str(run_dir)}
    try:
        r = main.run_pipeline(root / "runs", f"{i}-{mode}", mode=mode, trend=trend)
        out.update(ok=True, passed=r["action"] == "publish", attempts=r["attempts"])
    except Exception as e:  # one broken run must not lose the others
        out.update(ok=False, error=f"{type(e).__name__}: {e}"[:300])
    out.update(usage_totals(load_state(run_dir / "usage.json")["log"]))
    return out


def final_draft(run_dir):
    run_dir = Path(run_dir)
    files = sorted(run_dir.glob("05_emotion_v*.json")) or sorted(run_dir.glob("04_script_v*.json"))
    return load_state(files[-1])["script"], load_state(run_dir / "07_publish.json")["platforms"]


def blind_page(rounds):
    out = ["# FLUX 盲评", "", "每个选题有 A、B 两稿，来自两个不同版本，顺序随机。",
           "只问自己一个问题：**如果只能发一条，我发哪条？** 分不出就写\"平\"。", ""]
    for r in rounds:
        out += [f"## 选题 {r['round']}：{r['title']}", ""]
        if not all(x["ok"] for x in r["runs"].values()):
            out += ["这一轮有一个版本没有跑完，不参与盲评。", ""]
            continue
        for label in "AB":
            text, platforms = final_draft(r["runs"][r["order"][label]]["dir"])
            out += [f"### {r['round']}{label}", "", "```text", text.replace("```", "'''"), "```", ""]
            out += [f"- {n}：{k['title']}（封面：{k['cover_text']}）" for n, k in platforms.items()] + [""]
    return "\n".join(out)


def run(args):
    root = Path(args.out) / main.new_run_id()
    (root / "runs").mkdir(parents=True)
    main.USAGE_LOG.clear()
    trend = main.run_trend_agent()
    main._check("趋势情报", main.validate_trend(trend))
    spent = usage_totals(main.USAGE_LOG)["cost"]
    rng, rounds = random.Random(), []
    for i, cand in enumerate(pick_topics(trend, args.topics), 1):
        if spent >= args.max_cost:
            print(f"已花 ${spent:.2f}，达到上限，停在第 {i - 1} 个选题")
            break
        single = {**trend, "candidate_topics": [cand]}
        runs = {m: one_run(root, i, m, single) for m in NAMES}
        spent += sum(r["cost"] for r in runs.values())
        modes = list(NAMES)
        rng.shuffle(modes)
        rounds.append({"round": i, "title": cand["title"], "runs": runs, "order": dict(zip("AB", modes))})
        # saved after every topic, so a later failure keeps what was already paid for
        save_state(root / "key.json", {"spent": round(spent, 4), "rounds": rounds})
        (root / "blind.md").write_text(blind_page(rounds), encoding="utf-8")
    ok = sum(all(x["ok"] for x in r["runs"].values()) for r in rounds)
    print(f"\n完成 {ok}/{len(rounds)} 个选题，共花 ${spent:.2f}。先看 {root / 'blind.md'}，选完再揭晓。")
    for r in rounds:  # say that a run failed, but not which version, to keep the test blind
        for x in r["runs"].values():
            if not x["ok"]:
                print(f"  选题 {r['round']} 有一次运行失败：{x['error']}")
    return 0 if ok else 1


def tally(key, picks):
    """picks: one of A / B / tie per topic, in order. Topics with a failed run are skipped."""
    norm = {"a": "A", "b": "B", "tie": None, "平": None}
    rounds = [r for r in key["rounds"] if all(x["ok"] for x in r["runs"].values())]
    if len(picks) != len(rounds):
        raise SystemExit(f"需要 {len(rounds)} 个选择，收到 {len(picks)} 个")
    bad = [p for p in picks if p.lower() not in norm]
    if bad:
        raise SystemExit(f"只能写 A、B 或 tie：{bad}")
    wins = {"full": 0, "lean": 0, "tie": 0}
    for r, p in zip(rounds, picks):
        label = norm[p.lower()]
        wins[r["order"][label] if label else "tie"] += 1
    return wins


def report(key, wins=None):
    lines = ["| | 7 Agent | 2 Agent |", "|---|---|---|"]
    both = {m: [r["runs"][m] for r in key["rounds"]] for m in NAMES}
    n = len(key["rounds"])
    if wins:
        lines.append(f"| 被选中 | {wins['full']} | {wins['lean']} |")
    lines.append("| 跑完 | " + " | ".join(f"{sum(x['ok'] for x in both[m])}/{n}" for m in NAMES) + " |")
    lines.append("| 通过质检 | " + " | ".join(f"{sum(bool(x.get('passed')) for x in both[m])}/{n}" for m in NAMES) + " |")
    for label, field, fmt in (("平均费用", "cost", "${:.3f}"), ("平均等待", "seconds", "{:.0f} 秒"),
                              ("平均调用次数", "calls", "{:.1f}")):
        cells = []
        for m in NAMES:
            if field == "cost" and not all(x["cost_known"] for x in both[m]):
                cells.append("不完整")
            else:
                cells.append(fmt.format(sum(x[field] for x in both[m]) / max(n, 1)))
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    if wins:
        lines += ["", f"平局 {wins['tie']}。选题少，结果只能当参考。"]
    for r in key["rounds"]:
        lines += ["", f"**{r['round']}. {r['title']}**", ""]
        for label, mode in r["order"].items():
            x = r["runs"][mode]
            state = "没跑完" if not x["ok"] else f"写了 {x['attempts']} 稿，" + ("通过" if x["passed"] else "最后仍未通过质检")
            lines.append(f"- {label} = {NAMES[mode]}：{state}，${x['cost']:.3f}，{x['seconds']:.0f} 秒")
    return "\n".join(lines)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("run")
    a.add_argument("--topics", type=int, default=3, choices=range(1, 6))
    a.add_argument("--max-cost", type=float, default=3.0, help="no new topic starts once this many dollars are spent")
    a.add_argument("--out", default="compare")
    b = sub.add_parser("reveal")
    b.add_argument("dir")
    b.add_argument("picks", nargs="*")
    args = ap.parse_args()
    if args.cmd == "run":
        sys.exit(run(args))
    key = load_state(Path(args.dir) / "key.json")
    print(report(key, tally(key, args.picks) if args.picks else None))
