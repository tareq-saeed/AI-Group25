import csv
import io
import json
import re
from datetime import datetime


CSV_COLUMNS = [
    "timestamp",
    "graph_name",
    "vertices",
    "edges",
    "algorithm",
    "mode",
    "colour_limit",
    "time_budget_s",
    "solved",
    "colours_used",
    "colors_used",
    "conflicts",
    "elapsed_s",
    "recursions",
    "rounds",
    "repairs",
    "last_k",
    "seed",
    "status",
]


def colors_list(solution):
    """Return the sorted list of distinct colours in a solution dict."""
    if not solution:
        return []
    return sorted(set(solution.values()))


def safe_filename(name):
    """Turn a graph name into a safe filename prefix."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", (name or "graph").strip()).strip("_").lower()
    return cleaned or "graph"


def build_run_record(graph_name, graph, edges, algorithm, settings, result, timestamp=None):
    """Convert one solver run into a plain dict for display and export."""
    used = colors_list(result.solution)
    extra_params = {
        key: value
        for key, value in settings.items()
        if key not in ("mode", "limit", "seconds")
    }
    return {
        "timestamp": timestamp or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "graph_name": graph_name,
        "vertices": len(graph.vertices),
        "edges": len(edges),
        "algorithm": algorithm,
        "mode": settings.get("mode", ""),
        "colour_limit": settings.get("limit"),
        "time_budget_s": settings.get("seconds"),
        "parameters": extra_params,
        "solved": bool(result.solution),
        "colours_used": len(used) if used else None,
        "colors_list": used,
        "conflicts": result.conflicts,
        "elapsed_s": round(result.elapsed, 6),
        "recursions": result.recursions,
        "rounds": result.rounds,
        "repairs": result.repairs,
        "last_k": result.last_k,
        "seed": result.seed,
        "status": result.status,
        "coloring": dict(result.solution),
    }


def records_to_csv(records):
    """Format a list of run records as a CSV string."""
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    for rec in records:
        row = {
            "timestamp": rec["timestamp"],
            "graph_name": rec["graph_name"],
            "vertices": rec["vertices"],
            "edges": rec["edges"],
            "algorithm": rec["algorithm"],
            "mode": rec["mode"],
            "colour_limit": rec["colour_limit"],
            "time_budget_s": rec["time_budget_s"],
            "solved": rec["solved"],
            "colours_used": "" if rec["colours_used"] is None else rec["colours_used"],
            "colors_used": ", ".join(str(c) for c in rec["colors_list"]),
            "conflicts": "" if rec["conflicts"] is None else rec["conflicts"],
            "elapsed_s": f"{rec['elapsed_s']:.6f}",
            "recursions": "" if rec["recursions"] is None else rec["recursions"],
            "rounds": "" if rec["rounds"] is None else rec["rounds"],
            "repairs": "" if rec["repairs"] is None else rec["repairs"],
            "last_k": "" if rec["last_k"] is None else rec["last_k"],
            "seed": "" if rec["seed"] is None else rec["seed"],
            "status": rec["status"],
        }
        writer.writerow(row)
    return output.getvalue()


def records_to_json(records):
    """Format a list of run records as a readable JSON string."""
    return json.dumps(records, indent=2)
