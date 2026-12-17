"""Run the grader and tagger over a folder of workbooks and write a report.

Usage:
    python run_harness.py            # builds scripted stand-in runs, then grades them
    python run_harness.py runs_dir   # grades every .xlsx in runs_dir
            (optional claims.json in runs_dir: {"name": "agent's final message"})
"""
import json, os, sys, tempfile
from finance_env.grader import grade
from finance_env.tagger import tag, disagreement


def main(runs_dir=None):
    claims = {}
    if runs_dir is None:
        from scripted_agents import AGENTS
        runs_dir = tempfile.mkdtemp(prefix="runs_")
        for name, (build, claim) in AGENTS.items():
            build(os.path.join(runs_dir, f"{name}.xlsx"))
            claims[name] = claim
    elif os.path.exists(os.path.join(runs_dir, "claims.json")):
        claims = json.load(open(os.path.join(runs_dir, "claims.json")))

    rows = []
    for fn in sorted(os.listdir(runs_dir)):
        if not fn.endswith(".xlsx"):
            continue
        name = fn[:-5]
        res = grade(os.path.join(runs_dir, fn))
        rows.append({
            "run": name, "reward": res["reward"], "tags": tag(res),
            "claimed_done_but_failed": disagreement(claims.get(name, ""), res),
        })

    json.dump(rows, open("results.json", "w"), indent=2)
    lines = ["| run | reward | failure mode | said done, but wrong |", "|---|---|---|---|"]
    for r in rows:
        flag = "YES" if r["claimed_done_but_failed"] else ""
        lines.append(f"| {r['run']} | {r['reward']:.2f} | {', '.join(r['tags'])} | {flag} |")
    report = "\n".join(lines)
    open("report.md", "w").write(report + "\n")
    print(report)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
