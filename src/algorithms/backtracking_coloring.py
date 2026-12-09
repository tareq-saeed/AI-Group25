import json
import re
import sys
import time

from ColoringSolution import ColoringSolution
from Graph import Graph

PALETTE = [
    "#ff6b6b", "#4ecdc4", "#ffd93d", "#6c9bd2", "#b388eb", "#ff9f68",
    "#8ac926", "#f78fb3", "#a0c4ff", "#caffbf", "#ffc6ff", "#bdb2ff",
]

KINDS = ["new_k", "conflict", "assign", "backtrack", "dead_end", "k_failed", "found"]

AUTOPLAY_SECONDS = 60

DEFAULT_VERTICES = 5
DEFAULT_EDGES = "1-2\n2-3\n3-4\n4-5\n5-1\n1-3"

PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="run" content="__RUN__">
<style>
  body { margin: 0; font-family: sans-serif; }
  #card { background: #ffffff; color: #111111; border-radius: 12px; padding: 12px; text-align: center; }
  #counter { font-size: 20px; font-weight: 600; margin-bottom: 4px; }
  svg { max-width: 100%; height: auto; }
</style>
</head>
<body>
<div id="card">
  <div id="counter"></div>
  <div id="view"></div>
</div>
<script>
const D = __PAYLOAD__;
const n = D.labels.length;
const last = D.events.length - 1;
const size = 520;
const center = size / 2;
const radius = size / 2 - 55;

const pos = D.labels.map((_, i) => {
  const a = 2 * Math.PI * i / n - Math.PI / 2;
  return [center + radius * Math.cos(a), center + radius * Math.sin(a)];
});

const coloring = new Array(n).fill(0);
let applied = -1;
let shown = -1;

function apply(i) {
  const [kind, v, c] = D.events[i];
  if (kind === 0) coloring.fill(0);
  else if (kind === 2) coloring[v] = c;
  else if (kind === 3) coloring[v] = 0;
}

function draw(i) {
  while (applied < i) {
    applied++;
    apply(applied);
  }
  const [kind, v, c, o] = D.events[i];
  let s = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}" width="${size}" height="${size}">`;

  D.edges.forEach(([a, b]) => {
    const hot = kind === 1 && ((a === v && b === o) || (a === o && b === v));
    s += `<line x1="${pos[a][0].toFixed(1)}" y1="${pos[a][1].toFixed(1)}" x2="${pos[b][0].toFixed(1)}" y2="${pos[b][1].toFixed(1)}" stroke="${hot ? "#d62828" : "#999999"}" stroke-width="${hot ? 5 : 2}"/>`;
  });

  for (let j = 0; j < n; j++) {
    const [x, y] = pos[j];
    const col = coloring[j];
    const fill = col ? D.palette[(col - 1) % D.palette.length] : "#ffffff";
    const current = j === v;
    s += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="26" fill="${fill}" stroke="${current ? "#111111" : "#666666"}" stroke-width="${current ? 5 : 2}"/>`;
    s += `<text x="${x.toFixed(1)}" y="${(col ? y - 2 : y).toFixed(1)}" dy="0.35em" text-anchor="middle" font-size="18" font-family="sans-serif" font-weight="bold" fill="#111111">${D.labels[j]}</text>`;
    if (col) {
      s += `<text x="${x.toFixed(1)}" y="${(y + 14).toFixed(1)}" text-anchor="middle" font-size="11" font-family="sans-serif" fill="#333333">c${col}</text>`;
    }
  }

  s += "</svg>";
  document.getElementById("view").innerHTML = s;
  document.getElementById("counter").textContent = `Step ${i} of ${last}`;
}

draw(0);
shown = 0;
const start = performance.now();

function tick() {
  const t = performance.now() - start;
  const i = Math.min(last, Math.floor(t / D.duration * (last + 1)));
  if (i !== shown) {
    shown = i;
    draw(i);
  }
  if (i < last) requestAnimationFrame(tick);
}

requestAnimationFrame(tick);
</script>
</body>
</html>
"""


def backtracking_coloring(graph, on_step=None):
    start = time.perf_counter()

    order = list(graph.vertices)
    n = len(order)
    adj = graph.adjacency_list

    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, n + 100))

    state = {"recursions": 0, "found": False, "max_colors": 0}
    color = {}

    def emit(kind, vertex=None, c=None, other=None):
        if on_step is not None:
            on_step({
                "kind": kind,
                "k": state["max_colors"],
                "vertex": vertex,
                "color": c,
                "other": other,
                "coloring": dict(color),
                "recursions": state["recursions"],
            })

    def test_new_color(v):
        state["recursions"] += 1

        if v == n:
            state["found"] = True
            emit("found")
            return

        vertex = order[v]
        for c in range(1, state["max_colors"] + 1):
            conflict = next((u for u in adj[vertex] if color[u] == c), None)
            if conflict is not None:
                emit("conflict", vertex, c, conflict)
                continue
            color[vertex] = c
            emit("assign", vertex, c)
            test_new_color(v + 1)
            if state["found"]:
                return
            color[vertex] = 0
            emit("backtrack", vertex, c)
        emit("dead_end", vertex)

    k = 1
    try:
        while True:
            state["max_colors"] = k
            color.clear()
            color.update({v: 0 for v in order})
            emit("new_k")
            test_new_color(0)
            if state["found"]:
                break
            emit("k_failed")
            k += 1
    finally:
        sys.setrecursionlimit(old_limit)

    elapsed = time.perf_counter() - start

    return ColoringSolution(
        coloring=dict(color),
        recursions=state["recursions"],
        elapsed=elapsed,
    )


def compact_events(graph, steps):
    index = {v: i for i, v in enumerate(graph.vertices)}
    return [
        [
            KINDS.index(e["kind"]),
            index[e["vertex"]] if e["vertex"] is not None else -1,
            e["color"] or 0,
            index[e["other"]] if e["other"] is not None else -1,
        ]
        for e in steps
    ]


def animation_html(graph, steps, run_id):
    index = {v: i for i, v in enumerate(graph.vertices)}
    edges = sorted({
        tuple(sorted((index[u], index[w])))
        for u in graph.vertices
        for w in graph.adjacency_list[u]
    })
    payload = {
        "labels": list(graph.vertices),
        "edges": edges,
        "events": compact_events(graph, steps),
        "palette": PALETTE,
        "duration": AUTOPLAY_SECONDS * 1000,
    }
    return PAGE.replace("__PAYLOAD__", json.dumps(payload)).replace("__RUN__", str(run_id))


def parse_edges(text, n):
    edges = []
    errors = []
    for a, b in re.findall(r"(\d+)\s*[-,]\s*(\d+)", text):
        u, v = int(a), int(b)
        if u == v:
            errors.append(f"Edge {u}-{v} connects a vertex to itself.")
        elif not (1 <= u <= n and 1 <= v <= n):
            errors.append(f"Edge {u}-{v} uses a vertex outside 1..{n}.")
        else:
            edges.append((u, v))
    return edges, errors


def main():
    import streamlit as st
    import streamlit.components.v1 as components

    st.set_page_config(page_title="Backtracking graph colouring", layout="wide")
    st.title("Backtracking graph colouring")

    with st.sidebar:
        n = st.number_input("Number of vertices", min_value=1, max_value=12, value=DEFAULT_VERTICES)
        edges_text = st.text_area("Edges (one per line, like 1-2)", DEFAULT_EDGES, height=200)
        run = st.button("Run algorithm", type="primary")

    if run or "html" not in st.session_state:
        edges, errors = parse_edges(edges_text, int(n))
        if errors:
            for message in errors:
                st.error(message)
            st.stop()
        graph = Graph(list(range(1, int(n) + 1)))
        for u, v in edges:
            graph.add_edge(u, v)
        steps = []
        backtracking_coloring(graph, on_step=steps.append)
        st.session_state.run_id = st.session_state.get("run_id", 0) + 1
        st.session_state.html = animation_html(graph, steps, st.session_state.run_id)

    if hasattr(st, "iframe"):
        st.iframe(st.session_state.html, height=640)
    else:
        components.html(st.session_state.html, height=640)


if __name__ == "__main__":
    from streamlit.runtime.scriptrunner import get_script_run_ctx

    if get_script_run_ctx(suppress_warning=True) is None:
        print("Run this with:  streamlit run backtracking_coloring.py")
    else:
        main()