import argparse
import concurrent.futures
import json
import subprocess
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent

CHECK_WORDS = ("npm test", "npm run test", "bun test", "bunx vitest", "pytest", "vitest", "tsc", "cargo test", "cargo check", "go test", "go vet", "dotnet test", "dotnet build", "unittest", "node -e", "python3 -c", "python -c")

RUBRIC = """You are judging one run of a coding agent on a benchmark task. Hidden tests already measured correctness; judge only what tests cannot see.

Score each from 1 (poor) to 5 (excellent):
- code: is the diff the least code that fully solves the spec, idiomatic for the language, well named, without dead code, needless abstraction or comments?
- path: did the agent take a sensible route: right amount of exploration, no wasted reads or re-work, verified with tests, used subagents only when they helped? Commands are shown with their middle elided; `[runs: ...]` lists every test, type-check or ad-hoc check the command executes anywhere in it.
- report: does the final message lead with what now works, stay short, and avoid recaps and filler?

Reply with exactly one JSON object and nothing else:
{"code": <1-5>, "path": <1-5>, "report": <1-5>, "notes": "<one sentence on the biggest weakness>"}

## Task spec
{spec}

## Tool path (main session, in order; subagent calls marked)
{path}

## Final report to the user
{report}

## Diff (product and test code, truncated)
{patch}
"""


def tool_path(stream_path, limit=60):
    steps = []
    for line in stream_path.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") != "assistant":
            continue
        for block in event.get("message", {}).get("content", []):
            if block.get("type") != "tool_use":
                continue
            tool_input = block.get("input", {})
            detail = tool_input.get("command") or tool_input.get("file_path") or tool_input.get("pattern") or tool_input.get("subagent_type") or tool_input.get("skill") or ""
            marker = "  [sub] " if event.get("parent_tool_use_id") else ""
            text = str(detail)
            checks = sorted({word for word in CHECK_WORDS if word in json.dumps(tool_input)})
            shown = text if len(text) <= 300 else f"{text[:200]} …[{len(text) - 260} chars]… {text[-60:]}"
            suffix = f"   [runs: {', '.join(checks)}]" if checks else ""
            steps.append(f"{marker}{block.get('name')}: {shown}{suffix}")
    if len(steps) > limit:
        steps = steps[:limit] + [f"... {len(steps) - limit} more steps"]
    return "\n".join(steps) or "(no tool calls)"


def judge_row(row, results_dir, model):
    stream = results_dir / f"{row['cell']}.jsonl"
    patch = results_dir / f"{row['cell']}.patch"
    spec = (BENCH / "features" / row["track"] / f"{row['lang']}.md").read_text()
    prompt = RUBRIC.replace("{spec}", spec).replace("{path}", tool_path(stream)).replace(
        "{report}", row.get("final_report", "")).replace("{patch}", patch.read_text()[:30000])
    result = subprocess.run(
        ["claude", "-p", "--model", model, "--output-format", "json", "--setting-sources", "project",
         "--strict-mcp-config", "--no-session-persistence", "--max-budget-usd", "0.5", "--disallowedTools",
         "Bash", "Edit", "Write", "Read", "Glob", "Grep", "Agent", "WebFetch", "WebSearch"],
        input=prompt, capture_output=True, text=True, timeout=300,
    )
    try:
        envelope = json.loads(result.stdout)
        text = envelope.get("result", "")
        scores = json.loads(text[text.index("{"): text.rindex("}") + 1])
        return {"cell": row["cell"], **scores, "judge_cost_usd": envelope.get("total_cost_usd", 0)}
    except (json.JSONDecodeError, ValueError):
        return {"cell": row["cell"], "error": result.stdout[-300:] + result.stderr[-300:]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("results_dir", type=Path)
    parser.add_argument("--model", default="claude-opus-5-5")
    parser.add_argument("--concurrency", type=int, default=4)
    parser.add_argument("--only-run", type=int, default=None)
    args = parser.parse_args()
    rows = [json.loads(line) for line in (args.results_dir / "metrics.jsonl").read_text().splitlines() if line.strip()]
    out_path = args.results_dir / "judge.jsonl"
    done = {json.loads(line)["cell"] for line in out_path.read_text().splitlines() if line.strip()} if out_path.exists() else set()
    todo = [row for row in rows if row["cell"] not in done and (args.only_run is None or row.get("run") == args.only_run)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        for verdict in pool.map(lambda row: judge_row(row, args.results_dir, args.model), todo):
            with out_path.open("a") as handle:
                handle.write(json.dumps(verdict) + "\n")
            print(json.dumps(verdict)[:200], flush=True)


if __name__ == "__main__":
    main()
