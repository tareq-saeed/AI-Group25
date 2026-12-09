import json

PALETTE = [
    "#ff6b6b", "#4ecdc4", "#ffd93d", "#6c9bd2", "#b388eb", "#ff9f68",
    "#8ac926", "#f78fb3", "#a0c4ff", "#caffbf", "#ffc6ff", "#bdb2ff",
]

KINDS = ["new_k", "conflict", "assign", "backtrack", "dead_end", "k_failed", "found"]

AUTOPLAY_SECONDS = 60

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
const nodeR = Math.max(8, Math.min(26, Math.floor(Math.PI * radius / n * 0.85)));

function esc(s) {
  return String(s).replace(/[&<>"']/g, (ch) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[ch]));
}

const pos = D.labels.map((_, i) => {
  const a = 2 * Math.PI * i / n;
  return [center + radius * Math.cos(a), center - radius * Math.sin(a)];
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

  const showTag = nodeR >= 14;
  const tagSize = Math.min(11, nodeR * 0.45);
  for (let j = 0; j < n; j++) {
    const [x, y] = pos[j];
    const col = coloring[j];
    const fill = col ? D.palette[(col - 1) % D.palette.length] : "#ffffff";
    const current = j === v;
    const len = String(D.labels[j]).length;
    const fs = Math.max(7, Math.min(18, (nodeR * 1.7) / (0.62 * Math.max(1, len))));
    const raised = col && showTag;
    s += `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${nodeR}" fill="${fill}" stroke="${current ? "#111111" : "#666666"}" stroke-width="${current ? 5 : 2}"/>`;
    s += `<text x="${x.toFixed(1)}" y="${(raised ? y - 3 : y).toFixed(1)}" dy="0.35em" text-anchor="middle" font-size="${fs.toFixed(1)}" font-family="sans-serif" font-weight="bold" fill="#111111">${esc(D.labels[j])}</text>`;
    if (raised) {
      s += `<text x="${x.toFixed(1)}" y="${(y + nodeR * 0.55).toFixed(1)}" text-anchor="middle" font-size="${tagSize.toFixed(1)}" font-family="sans-serif" fill="#333333">c${col}</text>`;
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


def compact_event(event, index):
    return [
        KINDS.index(event["kind"]),
        index[event["vertex"]] if event["vertex"] is not None else -1,
        event["color"] or 0,
        index[event["other"]] if event["other"] is not None else -1,
    ]


def animation_html(graph, events, run_id):
    index = {v: i for i, v in enumerate(graph.vertices)}
    edges = sorted({
        tuple(sorted((index[u], index[w])))
        for u in graph.vertices
        for w in graph.adjacency_list[u]
    })
    payload = {
        "labels": [str(v) for v in graph.vertices],
        "edges": edges,
        "events": events,
        "palette": PALETTE,
        "duration": AUTOPLAY_SECONDS * 1000,
    }
    data = json.dumps(payload).replace("</", "<\\/")
    return PAGE.replace("__PAYLOAD__", data).replace("__RUN__", str(run_id))
