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
    comments = sum(row["comment_lines_added"] or 0 for row in rows)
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


def pct_diff(kept, cold):
    if kept is None or not cold:
        return None
    return (kept - cold) / cold * 100


def fmt_pct(value):
    return "-" if value is None else f"{value:+.0f}%"


def fmt_num(value, digits=0):
    return "-" if value is None else f"{value:,.{digits}f}"


def rate(row, passed_key, total_key):
    return row[passed_key] / row[total_key] if row.get(total_key) else 0.0


def pair_stats(pairs):
    metrics = {"explore_total": lambda row: row.get("explore_total", row.get("explore_calls")), "wall_s": lambda row: row.get("wall_s"),
               "input_tokens": lambda row: row.get("input_tokens"), "hidden_rate": lambda row: rate(row, "hidden_passed", "hidden_total"),
               "regress_rate": lambda row: rate(row, "regress_passed", "regress_total")}
    stats = {}
    for name, getter in metrics.items():
        kept = [getter(pair["Bkept"]) for pair in pairs]
        cold = [getter(pair["Bcold"]) for pair in pairs]
        stats[name] = {"kept": median(kept), "cold": median(cold),
                       "diff": median([pct_diff(a, b) for a, b in zip(kept, cold)])}
    return stats


def verdict(stats, lang):
    if lang != "python-shop":
        return "NOT SCORED: the keep/kill rules apply to python-shop pairs only."
    explore, wall, tokens = stats["explore_total"]["diff"], stats["wall_s"]["diff"], stats["input_tokens"]["diff"]
    regressed = (stats["hidden_rate"]["kept"] < stats["hidden_rate"]["cold"]
                 or stats["regress_rate"]["kept"] < stats["regress_rate"]["cold"])
    saves_time = wall is not None and wall <= -10
    saves_tokens = tokens is not None and tokens <= -10
    explore_drop = explore is not None and explore <= -30
    notes = "Not checked here: judge approach score, stale or wrong injected facts, A-run overhead, tracker overhead."
    if regressed:
        return f"KILL: Bkept passes fewer hidden tests than Bcold (new failures). {notes}"
    if not saves_time and not saves_tokens:
        if explore_drop:
            return (f"INCONCLUSIVE: explore calls {fmt_pct(explore)} but time {fmt_pct(wall)} and input tokens {fmt_pct(tokens)} "
                    f"saved under 10%; fixture may be too small, re-run on a larger repo. {notes}")
        return f"KILL: time {fmt_pct(wall)} and input tokens {fmt_pct(tokens)} saved under 10% on both, explore calls {fmt_pct(explore)}. {notes}"
    if explore_drop:
        return f"KEEP: explore calls {fmt_pct(explore)}, time {fmt_pct(wall)}, input tokens {fmt_pct(tokens)}, no new hidden failures. {notes}"
    return f"INCONCLUSIVE: time or tokens dropped but explore calls only {fmt_pct(explore)} (need -30% or more). {notes}"


def pairs_section(rows):
    by_pair = defaultdict(dict)
    for row in rows:
        if row.get("pair"):
            by_pair[row["pair"]][row["phase"]] = row
    if not by_pair:
        return []
    groups = defaultdict(list)
    for pair, phases in by_pair.items():
        if "Bkept" in phases and "Bcold" in phases:
            groups[pair.rsplit("-r", 1)[0]].append(phases)
    sections = ["", "## Pairs", "",
                "Medians over pairs. Diff is the median of per-pair (Bkept - Bcold) / Bcold. Regress is A's hidden tests re-run on B.", "",
                "| Sequence | Pairs | Explore calls incl. subagents kept/cold (diff) | Wall s kept/cold (diff) | Input tokens kept/cold (diff) | "
                "B hidden rate kept/cold | A regress rate kept/cold | Memo put/recall/shown/fresh/stale/drop (Bkept) |",
                "|---|---|---|---|---|---|---|---|"]
    verdicts = []
    for sequence in sorted(groups):
        pairs = groups[sequence]
        stats = pair_stats(pairs)
        memo = {op: sum((pair["Bkept"].get("memo") or {}).get(op, 0) for pair in pairs)
                for op in ("put", "recall", "shown", "fresh", "stale", "drop")}

        def cell(name, digits=0, percent=False):
            entry = stats[name]
            if percent:
                return f"{entry['kept']:.0%}/{entry['cold']:.0%}"
            return f"{fmt_num(entry['kept'], digits)}/{fmt_num(entry['cold'], digits)} ({fmt_pct(entry['diff'])})"

        sections.append(
            f"| {sequence} | {len(pairs)} | {cell('explore_total', 1)} | {cell('wall_s')} | {cell('input_tokens')} | "
            f"{cell('hidden_rate', percent=True)} | {cell('regress_rate', percent=True)} | "
            f"{'/'.join(str(memo[op]) for op in memo)} |")
        verdicts.append(f"- {sequence}: {verdict(stats, pairs[0]['Bkept']['lang'])}")
    incomplete = [pair for pair, phases in by_pair.items() if not ("Bkept" in phases and "Bcold" in phases)]
    if incomplete:
        sections += ["", f"Incomplete pairs ignored: {', '.join(sorted(incomplete))}"]
    sections += ["", "## Verdict", ""] + verdicts
    return sections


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
    for track in ("quick", "S", "M", "L", "XL", "XXL", "XXL2"):
        track_rows = defaultdict(list)
        for row in rows:
            if row["track"] == track:
                track_rows[row["arm"]].append(row)
        if track_rows:
            sections += ["", f"## Track {track}", "", table(track_rows, labels)]
    sections += pairs_section(rows)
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
