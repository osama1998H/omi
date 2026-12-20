import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path


def median(values):
    values = [value for value in values if value is not None]
    return statistics.median(values) if values else None


def summarize(rows):
    passed = sum(row["hidden_passed"] for row in rows)
    total = sum(row["hidden_total"] for row in rows)
    added = sum(row["src_lines_added"] for row in rows)
    comments = sum(row["comment_lines_added"] for row in rows)
    return {
        "cells": len(rows),
        "hidden_pass": f"{passed}/{total}",
        "hidden_rate": passed / total if total else 0.0,
        "all_green": sum(1 for row in rows if row["hidden_pass_rate"] == 1.0 and row["visible_tests_pass"] and row["typecheck_ok"] is not False),
        "median_wall_s": median([row["wall_s"] for row in rows]),
        "total_wall_s": sum(row["wall_s"] for row in rows),
        "cost_usd": sum(row["cost_usd"] for row in rows),
        "output_tokens": sum(usage.get("outputTokens") or 0 for row in rows for usage in row["model_usage"].values()),
        "median_peak_context": median([row["peak_main_context"] for row in rows]),
        "src_lines_added": added,
        "comment_density": comments / added if added else 0.0,
        "median_report_chars": median([row["report_chars"] for row in rows]),
        "median_tool_calls": median([row["tool_calls"] for row in rows]),
        "subagents": sum(len(row["agents"]) for row in rows),
        "timeouts_or_errors": sum(1 for row in rows if row["timed_out"] or row["is_error"]),
        "judge": judge_means(rows),
        "max_parallel": max((row.get("max_parallel_subagents", 0) for row in rows), default=0),
    }


def judge_means(rows):
    scored = [row["judge"] for row in rows if isinstance(row.get("judge"), dict) and "code" in row["judge"]]
    if not scored:
        return "-"
    return "/".join(f"{statistics.mean(score[key] for score in scored):.1f}" for key in ("code", "path", "report"))


def table(groups, labels):
    header = ("| Arm | Cells | Hidden tests | All green | Median time | Total time | Cost | Output tokens | "
              "Median peak context | Src lines added | Comment density | Median report chars | Median tool calls | Subagents | Max parallel | Judge code/path/report | Errors |")
    lines = [header, "|" + "---|" * (header.count("|") - 1)]
    for arm in sorted(groups):
        stats = summarize(groups[arm])
        lines.append(
            f"| {arm} {labels[arm]} | {stats['cells']} | {stats['hidden_pass']} ({stats['hidden_rate']:.0%}) | {stats['all_green']}/{stats['cells']} | "
            f"{stats['median_wall_s']:.0f}s | {stats['total_wall_s'] / 60:.1f} min | ${stats['cost_usd']:.2f} | {stats['output_tokens']:,} | "
            f"{stats['median_peak_context']:,.0f} | {stats['src_lines_added']} | {stats['comment_density']:.2%} | "
            f"{stats['median_report_chars']:.0f} | {stats['median_tool_calls']:.0f} | {stats['subagents']} | {stats['max_parallel']} | {stats['judge']} | {stats['timeouts_or_errors']} |"
        )
    return "\n".join(lines)


def main():
    metrics_path = Path(sys.argv[1])
    rows = [json.loads(line) for line in metrics_path.read_text().splitlines() if line.strip()]
    judge_path = metrics_path.with_name("judge.jsonl")
    if judge_path.exists():
        verdicts = {verdict["cell"]: verdict for verdict in map(json.loads, filter(str.strip, judge_path.read_text().splitlines()))}
        for row in rows:
            row["judge"] = verdicts.get(row["cell"])
    title = sys.argv[2] if len(sys.argv) > 2 else "Results"
    labels = {row["arm"]: row["arm_label"] for row in rows}
    by_arm = defaultdict(list)
    for row in rows:
        by_arm[row["arm"]].append(row)
    sections = [f"# {title}", "", f"{len(rows)} runs, total cost ${sum(row['cost_usd'] for row in rows):.2f}.", "", "## By arm", "", table(by_arm, labels)]
    for track in ("quick", "S", "M", "L", "XL", "XXL"):
        track_rows = defaultdict(list)
        for row in rows:
            if row["track"] == track:
                track_rows[row["arm"]].append(row)
        if track_rows:
            sections += ["", f"## Track {track}", "", table(track_rows, labels)]
    sections += ["", "## Per run", "", "| Run | Hidden | Visible | Typecheck | Time | Cost | Src lines | Comments | Report chars |", "|---|---|---|---|---|---|---|---|---|"]
    for row in sorted(rows, key=lambda row: row["cell"]):
        sections.append(
            f"| {row['cell']} | {row['hidden_passed']}/{row['hidden_total']} | {'yes' if row['visible_tests_pass'] else 'NO'} | "
            f"{'-' if row['typecheck_ok'] is None else ('yes' if row['typecheck_ok'] else 'NO')} | {row['wall_s']:.0f}s | ${row['cost_usd']:.3f} | "
            f"{row['src_lines_added']} | {row['comment_lines_added']} | {row['report_chars']} |"
        )
    output = metrics_path.with_name("report.md")
    output.write_text("\n".join(sections) + "\n")
    print(output)


if __name__ == "__main__":
    main()
