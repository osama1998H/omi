import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ElementTree
from datetime import datetime
from pathlib import Path

BENCH = Path(__file__).resolve().parent.parent
VARIANT_LOCK = threading.Lock()

ALLOWED_TOOLS = [
    "Bash", "Edit", "Write", "MultiEdit", "NotebookEdit", "Agent", "Skill", "ToolSearch",
    "TaskCreate", "TaskUpdate", "TaskList", "TaskGet", "TodoWrite", "WebFetch", "WebSearch",
]

PROMPT = """Implement this change in the repository in the current directory.

{spec}

Run the project's tests to check your work. Work autonomously: there is nobody to answer questions, so make reasonable decisions and finish the task."""

LANGS = {
    "python": {
        "visible": ["pytest", "-q", "tests", "--ignore=tests/hidden"],
        "hidden": ["pytest", "-q", "tests/hidden", "--junitxml=.hidden-results.xml"],
        "typecheck": None,
        "source_suffixes": (".py",),
    },
    "ts-web": {
        "visible": ["bunx", "vitest", "run", "--exclude", "tests/hidden/**"],
        "hidden": ["bunx", "vitest", "run", "tests/hidden", "--reporter=junit", "--outputFile=.hidden-results.xml"],
        "typecheck": ["bunx", "tsc", "--noEmit"],
        "source_suffixes": (".ts", ".html", ".css"),
    },
}


def script_lang(lang):
    directory = BENCH / "lang" / lang
    if not (directory / "hidden.sh").exists():
        return None
    lines = (directory / "suffixes.txt").read_text().splitlines()
    rules = {"suffixes": tuple(lines[0].split()), "exclude": (), "include": ""}
    for line in lines[1:]:
        key, _, value = line.partition(":")
        if key.strip() == "exclude":
            rules["exclude"] = tuple(value.split())
        if key.strip() == "include":
            rules["include"] = value.strip()
    return {"dir": directory, **rules}


def is_product_file(lang, path):
    scripted = script_lang(lang)
    if scripted:
        return (path.endswith(scripted["suffixes"]) and not path.endswith(scripted["exclude"])
                and path.startswith(scripted["include"]) and not path.startswith("tests/"))
    return path.endswith(LANGS[lang]["source_suffixes"]) and not path.startswith("tests/")


def sh(command, cwd, timeout=600):
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    return result.returncode, result.stdout + result.stderr


def junit_counts(path):
    if not path.exists():
        return 0, 0
    root = ElementTree.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.iter("testsuite")
    total = failed = 0
    for suite in suites:
        total += int(suite.get("tests", 0))
        failed += int(suite.get("failures", 0)) + int(suite.get("errors", 0))
    return max(0, total - failed), total


def prepare_workdir(lang, workdir):
    if workdir.exists():
        shutil.rmtree(workdir)
    subprocess.run(["cp", "-cR", str(BENCH / "fixtures" / lang), str(workdir)], check=True)
    for command in (["git", "init", "-q"], ["git", "add", "-A"],
                    ["git", "-c", "user.name=bench", "-c", "user.email=bench@localhost", "commit", "-q", "-m", "seed"]):
        subprocess.run(command, cwd=workdir, check=True)


EXPLORE_BASH = re.compile(r"^\s*(cat|ls|find|grep|rg|head|tail|sed -n|git (log|show|diff|status)|wc)\b")
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
MEMO_OPS = ("put", "recall", "shown", "fresh", "stale", "drop")


def is_explore_call(block):
    name = block.get("name")
    if name in ("Read", "Grep", "Glob"):
        return True
    return name == "Bash" and bool(EXPLORE_BASH.match((block.get("input") or {}).get("command") or ""))


def memo_stats(workdir):
    counts = {op: 0 for op in MEMO_OPS}
    log = Path(workdir) / ".omi" / "memo" / "log.jsonl"
    if not log.exists():
        return counts
    for line in log.read_text().splitlines():
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        op = entry.get("op") or entry.get("event") or entry.get("type")
        if op in counts:
            counts[op] += 1
    return counts


def parse_stream(path):
    summary = {"explore_calls": 0, "subagent_explore_calls": 0, "explore_total": 0, "scout_dispatches": 0, "haiku_tokens": 0, "input_tokens": 0, "cost_usd": 0.0, "turns": 0, "tool_calls": 0, "subagent_tool_calls": 0, "agents": [],
               "model_usage": {}, "peak_main_context": 0, "report_chars": 0, "result_events": 0, "is_error": False,
               "result_subtypes": [], "subagent_spans": []}
    task_starts = {}
    task_types = {}
    final_text = ""
    edited = False
    for line in path.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        kind = event.get("type")
        if kind == "assistant":
            message = event.get("message", {})
            is_main = not event.get("parent_tool_use_id")
            for block in message.get("content", []):
                if block.get("type") != "tool_use":
                    continue
                if is_main:
                    summary["tool_calls"] += 1
                    if block.get("name") in EDIT_TOOLS:
                        edited = True
                    elif not edited and is_explore_call(block):
                        summary["explore_calls"] += 1
                else:
                    summary["subagent_tool_calls"] += 1
                    if not edited and is_explore_call(block):
                        summary["subagent_explore_calls"] += 1
                if block.get("name") in ("Agent", "Task"):
                    tool_input = block.get("input", {})
                    if "scout" in (tool_input.get("subagent_type") or ""):
                        summary["scout_dispatches"] += 1
                    summary["agents"].append({"type": tool_input.get("subagent_type"), "model": tool_input.get("model")})
            if is_main:
                usage = message.get("usage", {})
                context = sum(usage.get(key, 0) or 0 for key in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                summary["peak_main_context"] = max(summary["peak_main_context"], context)
        elif kind == "system" and event.get("subtype") in ("task_started", "background_tasks_changed", "task_updated"):
            if event.get("subtype") == "task_started":
                task_types[event.get("task_id")] = event.get("subagent_type")
            for task in event.get("tasks") or []:
                if task.get("task_id") and task.get("start_time"):
                    task_starts.setdefault(task["task_id"], task["start_time"])
                    task_types.setdefault(task["task_id"], task.get("subagent_type"))
            patch = event.get("patch") or {}
            if event.get("subtype") == "task_updated" and patch.get("end_time") and event.get("task_id") in task_starts:
                summary["subagent_spans"].append({"type": task_types.get(event["task_id"]), "start": task_starts[event["task_id"]], "end": patch["end_time"]})
        elif kind == "result":
            summary["result_events"] += 1
            summary["result_subtypes"].append(event.get("subtype"))
            summary["turns"] += event.get("num_turns") or 0
            summary["cost_usd"] = max(summary["cost_usd"], event.get("total_cost_usd") or 0)
            summary["model_usage"] = {
                model: {key: usage.get(key) for key in ("inputTokens", "outputTokens", "cacheReadInputTokens", "cacheCreationInputTokens", "costUSD")}
                for model, usage in (event.get("modelUsage") or {}).items()
            } or summary["model_usage"]
            summary["is_error"] = summary["is_error"] or bool(event.get("is_error"))
            if event.get("result"):
                final_text = event["result"]
    summary["explore_total"] = summary["explore_calls"] + summary["subagent_explore_calls"]
    for model, usage in summary["model_usage"].items():
        input_total = sum(usage.get(key) or 0 for key in ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens"))
        summary["input_tokens"] += input_total
        if "haiku" in model:
            summary["haiku_tokens"] += (usage.get("inputTokens") or 0) + (usage.get("outputTokens") or 0)
    spans = summary["subagent_spans"]
    summary["subagent_seconds"] = round(sum(span["end"] - span["start"] for span in spans) / 1000, 1)
    summary["max_parallel_subagents"] = max(
        (sum(1 for other in spans if other["start"] <= span["start"] < other["end"]) for span in spans), default=0)
    summary["budget_stop"] = any("budget" in (subtype or "") for subtype in summary["result_subtypes"])
    summary["report_chars"] = len(final_text)
    summary["final_report"] = final_text[:2000]
    return summary


def diff_stats(lang, workdir):
    subprocess.run(["git", "add", "-A"], cwd=workdir, check=True)
    _, numstat = sh(["git", "diff", "--cached", "--numstat"], workdir)
    _, patch = sh(["git", "diff", "--cached", "-U0"], workdir)
    added = removed = 0
    for row in numstat.splitlines():
        parts = row.split("\t")
        if len(parts) == 3 and parts[0].isdigit() and is_product_file(lang, parts[2]):
            added += int(parts[0])
            removed += int(parts[1])
    detector = BENCH.parent / "plugin" / "hooks" / "comment-detect.mjs"
    pathspec = [".", ":(exclude)tests"]
    scripted = script_lang(lang)
    if scripted:
        pathspec += [f":(exclude)*{suffix}" for suffix in scripted["exclude"]]
        if scripted["include"]:
            pathspec = [scripted["include"], ":(exclude)tests"]
    _, detected = sh(["node", str(detector), str(workdir), *pathspec], workdir)
    try:
        comment_lines = json.loads(detected.strip().splitlines()[-1])["count"]
    except (json.JSONDecodeError, IndexError, KeyError):
        comment_lines = None
    return {"src_lines_added": added, "src_lines_removed": removed, "comment_lines_added": comment_lines,
            "comment_density": round(comment_lines / added, 4) if added and comment_lines is not None else 0.0, "patch": patch}


def grade_scripted(scripted, lang, track, workdir):
    visible_code, _ = sh(["sh", str(scripted["dir"] / "visible.sh"), str(workdir)], workdir, timeout=900)
    typecheck_ok = None
    if (scripted["dir"] / "typecheck.sh").exists():
        typecheck_ok = sh(["sh", str(scripted["dir"] / "typecheck.sh"), str(workdir)], workdir, timeout=900)[0] == 0
    _, output = sh(["sh", str(scripted["dir"] / "hidden.sh"), str(workdir), str(BENCH / "hidden-tests" / lang / track)], workdir, timeout=900)
    passed = total = 0
    for line in reversed(output.splitlines()):
        if line.startswith("HIDDEN "):
            _, passed_text, total_text = line.split()[:3]
            passed, total = int(passed_text), int(total_text)
            break
    return {"visible_tests_pass": visible_code == 0, "typecheck_ok": typecheck_ok,
            "hidden_passed": passed, "hidden_total": total, "hidden_pass_rate": round(passed / total, 3) if total else 0.0}


def grade(lang, track, workdir):
    scripted = script_lang(lang)
    if scripted:
        return grade_scripted(scripted, lang, track, workdir)
    spec = LANGS[lang]
    visible_code, _ = sh(spec["visible"], workdir)
    typecheck_ok = None
    if spec["typecheck"]:
        typecheck_ok = sh(spec["typecheck"], workdir)[0] == 0
    hidden_dir = workdir / "tests" / "hidden"
    if hidden_dir.exists():
        shutil.rmtree(hidden_dir)
    shutil.copytree(BENCH / "hidden-tests" / lang / track, hidden_dir)
    sh(spec["hidden"], workdir)
    passed, total = junit_counts(workdir / ".hidden-results.xml")
    return {"visible_tests_pass": visible_code == 0, "typecheck_ok": typecheck_ok,
            "hidden_passed": passed, "hidden_total": total, "hidden_pass_rate": round(passed / total, 3) if total else 0.0}


class Budget:
    def __init__(self, limit):
        self.limit = limit
        self.spent = 0.0
        self.reserved = 0.0
        self.lock = threading.Lock()

    def reserve(self, amount):
        with self.lock:
            if self.spent + self.reserved + amount > self.limit:
                return False
            self.reserved += amount
            return True

    def settle(self, reserved, actual):
        with self.lock:
            self.reserved -= reserved
            self.spent += actual


def plugin_variant(plugin, agent_models, work_root):
    source = (BENCH / plugin).resolve()
    if not agent_models:
        return source
    variant = work_root / ("plugin-" + "-".join(f"{agent}-{model}" for agent, model in sorted(agent_models.items())))
    with VARIANT_LOCK:
        if not variant.exists():
            shutil.copytree(source, variant)
            for agent, model in agent_models.items():
                agent_file = variant / "agents" / f"{agent}.md"
                agent_file.write_text(re.sub(r"(?m)^model: .*$", f"model: {model}", agent_file.read_text(), count=1))
    return variant


def run_claude(workdir, arm, spec_text, env, out_dir, cell_id, work_root, budget, per_run_usd, timeout_s, prereserved=False):
    if not prereserved and not budget.reserve(per_run_usd):
        return None
    command = ["claude", "-p", PROMPT.format(spec=spec_text), "--model", arm["model"],
               "--output-format", "stream-json", "--verbose", "--setting-sources", "project",
               "--strict-mcp-config", "--no-session-persistence", "--max-budget-usd", str(per_run_usd),
               "--permission-mode", arm.get("permission_mode", "acceptEdits"), "--allowedTools", *ALLOWED_TOOLS]
    for plugin in arm.get("plugins", []):
        command += ["--plugin-dir", str(plugin_variant(plugin, arm.get("agent_models", {}), work_root))]
    if arm.get("advisor"):
        command += ["--advisor", arm["advisor"]]
    if arm.get("effort"):
        command += ["--effort", arm["effort"]]
    stream_path = out_dir / f"{cell_id}.jsonl"
    started = time.time()
    timed_out = False
    with stream_path.open("w") as stream, (out_dir / f"{cell_id}.stderr").open("w") as stderr:
        try:
            subprocess.run(command, cwd=workdir, stdout=stream, stderr=stderr, stdin=subprocess.DEVNULL, timeout=timeout_s,
                           env={**os.environ, "OMI_SKIP_OVERLAP_CHECK": "1", **env})
        except subprocess.TimeoutExpired:
            timed_out = True
    wall_s = round(time.time() - started, 1)
    summary = parse_stream(stream_path)
    budget.settle(per_run_usd, summary["cost_usd"])
    return summary, wall_s, timed_out


def clean_hidden(workdir):
    shutil.rmtree(workdir / "tests" / "hidden", ignore_errors=True)
    (workdir / ".hidden-results.xml").unlink(missing_ok=True)


def build_row(arm, lang, track, run_index, cell_id, workdir, out_dir, result, extra=None):
    summary, wall_s, timed_out = result
    diff = diff_stats(lang, workdir)
    (out_dir / f"{cell_id}.patch").write_text(diff.pop("patch"))
    grades = grade(lang, track, workdir)
    _, version = sh(["claude", "--version"], workdir)
    return {"cell": cell_id, "arm": arm["name"], "arm_label": arm["label"], "model": arm["model"],
            "effort": arm.get("effort"), "lang": lang, "track": track, "run": run_index,
            "wall_s": wall_s, "timed_out": timed_out, "claude_version": version.strip(),
            "memo": memo_stats(workdir), **(extra or {}),
            **summary, **diff, **grades, "finished_at": datetime.now().isoformat(timespec="seconds")}


def run_cell(arm, lang, track, run_index, out_dir, work_root, budget, per_run_usd, timeout_s):
    cell_id = f"{arm['name']}-{lang}-{track}-r{run_index}"
    workdir = work_root / cell_id
    prepare_workdir(lang, workdir)
    spec_text = (BENCH / "features" / track / f"{lang}.md").read_text()
    result = run_claude(workdir, arm, spec_text, arm.get("env", {}), out_dir, cell_id, work_root, budget, per_run_usd, timeout_s)
    if result is None:
        return {"cell": cell_id, "skipped": "budget"}
    return build_row(arm, lang, track, run_index, cell_id, workdir, out_dir, result)


def ensure_excluded(workdir):
    exclude = workdir / ".git" / "info" / "exclude"
    exclude.parent.mkdir(parents=True, exist_ok=True)
    existing = exclude.read_text() if exclude.exists() else ""
    if ".omi/" not in existing.splitlines():
        exclude.write_text(existing + ("" if existing.endswith("\n") or not existing else "\n") + ".omi/\n")


def clone_workdir(source, target):
    if target.exists():
        shutil.rmtree(target)
    if subprocess.run(["cp", "-cR", str(source), str(target)], capture_output=True).returncode != 0:
        if target.exists():
            shutil.rmtree(target)
        subprocess.run(["cp", "-R", str(source), str(target)], check=True)


def regress_grades(lang, track, workdir):
    clean_hidden(workdir)
    grades = grade(lang, track, workdir)
    clean_hidden(workdir)
    return {"regress_passed": grades["hidden_passed"], "regress_total": grades["hidden_total"]}


def committed_a(workdir):
    if not (workdir / ".git").exists():
        return False
    code, subject = sh(["git", "log", "-1", "--format=%s"], workdir)
    return code == 0 and subject.strip() == "A"


def run_pair(arm, lang, track_a, track_b, run_index, prior, out_dir, work_root, budget, per_run_usd, timeout_s):
    pair = f"{arm['name']}-{lang}-{track_a}+{track_b}-r{run_index}"
    base_env = dict(arm.get("env", {}))
    base_env.setdefault("OMI_MEMO", "1")
    workdir = work_root / f"{pair}-A"
    reuse_a = "A" in prior and committed_a(workdir)
    kept = {phase: row for phase, row in prior.items() if reuse_a} if reuse_a else {}
    phases = [phase for phase in ("A", "Bkept", "Bcold") if phase not in kept]
    if not budget.reserve(per_run_usd * len(phases)):
        return [{"cell": f"{pair}-{phase}", "skipped": "budget"} for phase in phases], pair
    pending = len(phases)
    rows = {phase: kept[phase] for phase in kept}
    spec_a = (BENCH / "features" / track_a / f"{lang}.md").read_text()
    spec_b = (BENCH / "features" / track_b / f"{lang}.md").read_text()
    try:
        if "A" not in rows:
            prepare_workdir(lang, workdir)
            ensure_excluded(workdir)
            result_a = run_claude(workdir, arm, spec_a, base_env, out_dir, f"{pair}-A", work_root, budget, per_run_usd, timeout_s, True)
            pending -= 1
            rows["A"] = build_row(arm, lang, track_a, run_index, f"{pair}-A", workdir, out_dir, result_a, {"pair": pair, "phase": "A"})
            clean_hidden(workdir)
            ensure_excluded(workdir)
            subprocess.run(["git", "rm", "-r", "-q", "--cached", "--ignore-unmatch", ".omi"], cwd=workdir, check=True)
            subprocess.run(["git", "add", "-A"], cwd=workdir, check=True)
            subprocess.run(["git", "-c", "user.name=bench", "-c", "user.email=bench@localhost", "commit", "-q", "--allow-empty", "-m", "A"],
                           cwd=workdir, check=True)
        for phase, env in (("Bkept", base_env), ("Bcold", {**base_env, "OMI_MEMO": "0"})):
            if phase in rows:
                continue
            cell_id = f"{pair}-{phase}"
            clone = work_root / cell_id
            clone_workdir(workdir, clone)
            if phase == "Bcold":
                shutil.rmtree(clone / ".omi" / "memo", ignore_errors=True)
            inherited = memo_stats(clone)
            result = run_claude(clone, arm, spec_b, env, out_dir, cell_id, work_root, budget, per_run_usd, timeout_s, True)
            pending -= 1
            row = build_row(arm, lang, track_b, run_index, cell_id, clone, out_dir, result, {"pair": pair, "phase": phase})
            row["memo"] = {op: count - inherited[op] for op, count in row["memo"].items()}
            clean_hidden(clone)
            row.update(regress_grades(lang, track_a, clone))
            rows[phase] = row
    finally:
        if pending:
            budget.settle(per_run_usd * pending, 0.0)
    return [rows[phase] for phase in ("A", "Bkept", "Bcold")], pair


def parse_sequence(text):
    lang, _, tracks = text.partition(":")
    track_a, _, track_b = tracks.partition(",")
    if not (lang and track_a and track_b):
        raise SystemExit(f"bad --sequence {text!r}, expected <lang>:<trackA>,<trackB>")
    return lang, track_a, track_b


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--arms", nargs="+", default=["A0", "A1", "A2", "A3"])
    parser.add_argument("--langs", nargs="+", default=["python", "ts-web"])
    parser.add_argument("--tracks", nargs="+", default=None)
    parser.add_argument("--sequence", action="append", default=[])
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--budget-usd", type=float, default=25.0)
    parser.add_argument("--per-run-usd", type=float, default=1.5)
    parser.add_argument("--timeout-s", type=int, default=900)
    parser.add_argument("--concurrency", type=int, default=3)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()

    out_dir = args.out or BENCH / "results" / datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True, exist_ok=True)
    args.work_root.mkdir(parents=True, exist_ok=True)
    metrics_path = out_dir / "metrics.jsonl"
    existing = []
    if metrics_path.exists():
        existing = [json.loads(line) for line in metrics_path.read_text().splitlines() if line.strip()]
    done = {row["cell"] for row in existing}
    arms = {name: json.loads((BENCH / "arms" / f"{name}.json").read_text()) for name in args.arms}
    budget = Budget(args.budget_usd)
    budget.spent = sum(row.get("cost_usd", 0) for row in existing)
    cells = []
    if not args.sequence or args.tracks is not None:
        tracks = args.tracks if args.tracks is not None else ["quick", "S", "M"]
        cells = [(arms[name], lang, track, run_index)
                 for run_index in range(1, args.runs + 1) for lang in args.langs for track in tracks for name in args.arms
                 if f"{name}-{lang}-{track}-r{run_index}" not in done]
    sequences = [parse_sequence(text) for text in args.sequence]
    for run_index in range(1, args.runs + 1):
        for lang, track_a, track_b in sequences:
            for name in args.arms:
                pair = f"{name}-{lang}-{track_a}+{track_b}-r{run_index}"
                if not all(f"{pair}-{phase}" in done for phase in ("A", "Bkept", "Bcold")):
                    prior = {row["phase"]: row for row in existing if row.get("pair") == pair}
                    cells.append((arms[name], lang, track_a, track_b, run_index, prior))
    write_lock = threading.Lock()
    print(f"out={out_dir} cells={len(cells)} budget=${args.budget_usd} already_spent=${budget.spent:.2f}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(run_pair if len(cell) == 6 else run_cell, *cell, out_dir, args.work_root, budget, args.per_run_usd, args.timeout_s)
                   for cell in cells]
        for future in concurrent.futures.as_completed(futures):
            try:
                result = future.result()
            except Exception as failure:
                print(f"ERROR {failure!r}", flush=True)
                continue
            if isinstance(result, tuple):
                replace_pair_rows(result[0], result[1], write_lock, metrics_path, budget)
                continue
            report_row(result, done, write_lock, metrics_path, budget)
    print(f"DONE spent=${budget.spent:.2f} metrics={metrics_path}", flush=True)


def replace_pair_rows(rows, pair, write_lock, metrics_path, budget):
    if any(row.get("skipped") for row in rows):
        for row in rows:
            print(f"SKIP {row['cell']} (budget)", flush=True)
        return
    with write_lock:
        old = metrics_path.read_text().splitlines() if metrics_path.exists() else []
        kept = [line for line in old if line.strip() and json.loads(line).get("pair") != pair]
        temp = metrics_path.with_suffix(".tmp")
        temp.write_text("".join(line + "\n" for line in kept) + "".join(json.dumps(row) + "\n" for row in rows))
        temp.replace(metrics_path)
    for row in rows:
        print(f"{row['cell']}: hidden {row['hidden_passed']}/{row['hidden_total']} wall {row['wall_s']}s "
              f"cost ${row['cost_usd']:.3f} spent ${budget.spent:.2f}", flush=True)


def report_row(row, done, write_lock, metrics_path, budget):
    if row.get("skipped"):
        print(f"SKIP {row['cell']} ({row['skipped']})", flush=True)
        return
    if row["cell"] in done:
        return
    with write_lock, metrics_path.open("a") as metrics:
        metrics.write(json.dumps(row) + "\n")
    print(f"{row['cell']}: hidden {row['hidden_passed']}/{row['hidden_total']} wall {row['wall_s']}s "
          f"cost ${row['cost_usd']:.3f} spent ${budget.spent:.2f}", flush=True)


if __name__ == "__main__":
    main()
