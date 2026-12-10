# Graph colouring solver

From the extracted folder in PowerShell, run the following commands with Python 3.11 or newer.

```powershell
py -m pip install -r requirements.txt
py -m streamlit run src\main.py
```

Create a graph manually, choose an example, or import a DIMACS .col file. Select the algorithms, choose a search goal and open Solver.

- **Test a fixed colour limit** asks whether a colouring with at most k colours can be found. The original backtracking algorithm tests increasing values up to the cap. SDP-GC runs once at k.
- **Find minimum colours** gives both solvers an upper limit. Backtracking can prove the minimum. After every GA success using c distinct colours, the driver saves the solution and tries c − 1. When a lower attempt fails or its time expires, the previous valid colouring is still shown. Failure by the GA is inconclusive. Rounds are budgeted per attempted k. The time allowance is shared across all attempts of each individual algorithm and checked at callbacks. A long GA round can overrun the allowance.
- Backtracking replays up to its first 80 events. Its final answer appears separately. SDP-GC records a bounded sample of its actual search and retains the best valid answer. All replays and final graphs share the same positions and colour labels.

## Files

| Location | Purpose |
|---|---|
| src/main.py | Streamlit entry point and navigation |
| src/graph.py, src/coloring_solution.py | Graph and solver-output classes |
| src/graph_io.py | Examples, manual input validation and DIMACS parsing |
| src/algorithms/ | Original backtracking solver and fixed-k SDP-GC |
| src/gui/graph_setup.py, src/gui/graph_solver.py | Setup and comparison screens |
| src/gui/runners.py | Solver registry, colour-limit driver and replay capture |
| src/gui/replay.py, src/gui/graph_view.py | Shared player and graph drawing |
| src/gui/state.py | Graph and solver session state |
| src/gui/run_statistics.py, experiments/run_benchmarks.py | Empty placeholders |

Repository link: https://github.com/tareq-saeed/AI-Group25.git