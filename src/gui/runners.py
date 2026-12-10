from collections import deque
from dataclasses import dataclass, field
from random import Random, SystemRandom
from time import perf_counter

from algorithms.backtracking_coloring import backtracking_coloring
from algorithms.memetic.memetic import memetic_colouring
from algorithms.sdp_gc import run_sdp_gc

BACKTRACKING = "Backtracking"
GENETIC = "Genetic (SDP-GC)"
MEMETIC = "Memetic"
FIXED = "Test a fixed colour limit"
MINIMUM = "Find minimum colours"
MAX_BT_EVENTS = 250_000
MAX_FRAMES = 80


@dataclass
class RunResult:
    """Shared presentation result. A solution is always a valid complete colouring."""
    status: str = ""
    solution: dict = field(default_factory=dict)
    frames: list = field(default_factory=list)
    seed: int | None = None

    elapsed: float = 0.0
    conflicts: int | None = None
    rounds: int | None = None
    recursions: int | None = None
    repairs: int | None = None
    last_k: int | None = None

    @property
    def colours_used(self):
        """Return the number of distinct colours in the valid solution."""
        return len(set(self.solution.values()))


class ReplaySample:
    """Keep the opening, spaced middle frames, latest improvement and closing frames."""

    def __init__(self):
        self.opening = []
        self.middle = []
        self.closing = deque(maxlen=4)
        self.improvement = None
        self.count = 0
        self.stride = 1

    def add(self, stage, colours, side=None, clash=None, improved=False):
        # Colours are stable snapshots from the solver; encode only retained frames.
        self.count += 1
        item = (self.count, stage, colours, side, clash)
        if self.count <= 14:
            self.opening.append(item)
        elif self.count % self.stride == 0:
            self.middle.append(item)
            if len(self.middle) > MAX_FRAMES - 20:
                self.stride *= 2
                self.middle = [entry for entry in self.middle if entry[0] % self.stride == 0]
        self.closing.append(item)
        if improved:
            self.improvement = item

    def frames(self, vertices):
        items = self.opening + self.middle + list(self.closing)
        if self.improvement is not None:
            items.append(self.improvement)
        ordered = {item[0]: item for item in items}
        return [dict(stage=stage, colors=[colours[v] for v in vertices],
                     side=[v in side for v in vertices] if side is not None else None, clash=clash)
                for _, stage, colours, side, clash in sorted(ordered.values())]


class StopSearch(Exception):
    """Stop a solver at a safe callback boundary with an explanation."""


def run_backtracking(graph, settings, progress=None):
    """Listen to the original increasing-k search, stopping at the selected cap."""
    result = RunResult()
    replay = ReplaySample()
    started = perf_counter()
    deadline = started + settings["seconds"]
    limit = settings["limit"]
    events = 0
    last_update = 0

    def on_step(event):
        nonlocal events, last_update
        events += 1
        k, kind = event["k"], event["kind"]
        result.recursions = event["recursions"]
        result.last_k = k
        v, col = event["vertex"], event["color"]
        labels = {"new_k": f"Try {k} colours", "assign": f"Assign {col} to {v}",
                  "conflict": f"Reject {col} at {v} (neighbour {event['other']})",
                  "backtrack": f"Undo {v}", "dead_end": f"Dead end at {v}",
                  "k_failed": f"Exhausted {k} colours", "found": "Solution found"}
        replay.add(f"Event {events} · k = {k} · {labels[kind]}", event["coloring"],
                   clash=[v, event["other"]] if kind == "conflict" else None)
        if kind == "found":
            return
        if kind == "k_failed" and k == limit:
            raise StopSearch(f"No valid colouring exists with at most {limit} colours.")
        if events > MAX_BT_EVENTS or perf_counter() >= deadline:
            raise StopSearch("Search budget reached. The result is inconclusive.")
        if progress and perf_counter() - last_update >= 0.25:
            progress(f"Trying {k} colours · {event['recursions']:,} recursive calls")
            last_update = perf_counter()

    try:
        solution = backtracking_coloring(graph, on_step=on_step)
        result.solution = solution.coloring
        result.conflicts = 0
        result.status = (f"Proven minimum: {result.colours_used} colours." if settings["mode"] == MINIMUM
                         else f"Valid colouring with {result.colours_used} colours.")
    except StopSearch as exc:
        result.status = str(exc)
    result.elapsed = perf_counter() - started
    result.frames = replay.frames(graph.vertices)
    return result


def run_genetic(graph, settings, progress=None):
    """Run fixed-k SDP-GC, optionally reducing k after each valid solution."""
    result = RunResult()
    limit = settings["limit"]
    replay = ReplaySample()
    started = perf_counter()
    deadline = started + settings["seconds"]
    last_update = 0
    result.seed = settings.get("seed")
    if result.seed is None:
        result.seed = SystemRandom().randrange(2**32)
    seed_source = Random(result.seed)
    attempt_seed = result.seed
    result.rounds = 0
    while limit >= 1:
        rounds_before_attempt = result.rounds
        def on_progress(iteration, score):
            nonlocal last_update
            result.rounds = rounds_before_attempt + iteration
            result.last_k = limit
            if not result.solution:
                result.conflicts = score
            now = perf_counter()
            if score and now >= deadline:
                raise StopSearch("Time budget reached.")
            if progress and now - last_update >= 0.25:
                progress(f"k = {limit} · round {iteration} · best conflicts {score}")
                last_update = now

        def on_frame(iteration, stage, colouring, side_b):
            # Child dictionaries can be mutated later in the same round.
            # The solver keeps best-so-far dictionaries as independent snapshots.
            snapshot = colouring.copy() if side_b is not None else colouring
            replay.add(f"k = {limit} · round {iteration} · {stage}", snapshot, side_b,
                       improved=stage == "Best improved")

        try:
            if perf_counter() >= deadline:
                raise StopSearch("Time budget reached.")
            candidate = run_sdp_gc(graph, limit, settings["population_size"], settings["pm"],
                                   settings["max_iterations"], seed=attempt_seed,
                                   on_progress=on_progress, on_frame=on_frame)
        except StopSearch as exc:
            result.status = str(exc)
            break
        if candidate.conflicts:
            result.status = f"Round limit reached at k = {limit} with {candidate.conflicts} conflicts."
            break
        result.solution = candidate.coloring
        result.conflicts = 0
        if settings["mode"] == FIXED:
            result.status = f"Valid colouring with {result.colours_used} colours."
            break
        # Tareq Saeed added: use the actual number of colours in this valid solution.
        # For example, if a run at k=6 used only four colours, try k=3 next.
        limit = result.colours_used - 1
        attempt_seed = seed_source.randrange(2**32)
        if limit == 0:
            result.status = "Proven minimum: one colour."
    if result.solution:
        if settings["mode"] == MINIMUM and limit > 0:
            result.status += f" Fewest found: {result.colours_used} colours. Minimum unproven."
        replay.add(f"Final valid solution · {result.colours_used} colours", result.solution)
    else:
        result.status += " No valid colouring found within the budget."
    result.elapsed = perf_counter() - started
    result.frames = replay.frames(graph.vertices)
    return result


def run_memetic(graph, settings, progress=None):
    """Run Abdulrahman's memetic solver under the shared colour limit and time budget."""
    result = RunResult()
    limit = settings["limit"]
    started = perf_counter()
    deadline = started + settings["seconds"]
    per_k_seconds = settings.get("per_k_seconds", settings["seconds"])
    pop_size = settings.get("pop_size", 10)
    alpha = settings.get("alpha", 1000)
    d_min = settings.get("d_min")
    has_edges = any(graph.adjacency_list[v] for v in graph.vertices)

    result.seed = settings.get("seed")
    if result.seed is None:
        result.seed = SystemRandom().randrange(2**32)
    seed_source = Random(result.seed)
    attempt_seed = result.seed
    total_repairs = 0

    while limit >= 1:
        remaining = deadline - perf_counter()
        if remaining <= 0:
            result.status = "Time budget reached."
            break
        attempt_time = max(0.01, min(per_k_seconds, remaining))
        if progress:
            progress(f"Trying {limit} colours...")
        candidate = memetic_colouring(
            graph,
            k=limit,
            initial=result.solution or None,
            pop_size=pop_size,
            d_min=d_min,
            alpha=alpha,
            time_limit=attempt_time,
            seed=attempt_seed,
        )
        result.last_k = limit
        if candidate is None:
            if settings["mode"] == FIXED:
                result.status = f"No valid colouring found at k = {limit} within the time limit."
            elif result.solution:
                result.status = f"Stopped at k = {limit}. Fewest found: {result.colours_used} colours."
            else:
                result.status = f"No valid colouring found with at most {limit} colours."
            break

        total_repairs += candidate.recursions
        result.repairs = total_repairs
        result.solution = candidate.coloring
        result.conflicts = 0

        if settings["mode"] == FIXED:
            result.status = f"Valid colouring with {result.colours_used} colours."
            break

        limit = result.colours_used - 1
        attempt_seed = seed_source.randrange(2**32)
        if limit == 0:
            result.status = "Proven minimum: 1 colour."
            break
        if limit == 1 and has_edges:
            result.status = "Proven minimum: 2 colours."
            break

    if result.solution and not result.status:
        result.status = f"Fewest found: {result.colours_used} colours."
    elif result.solution and result.status == "Time budget reached.":
        result.status = f"Time budget reached. Fewest found: {result.colours_used} colours."
    elif not result.solution and not result.status:
        result.status = "No valid colouring found within the budget."

    result.elapsed = perf_counter() - started
    return result


RUNNERS = {
    BACKTRACKING: run_backtracking,
    GENETIC: run_genetic,
    MEMETIC: run_memetic,
}
