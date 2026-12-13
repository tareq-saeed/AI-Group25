# Graph Colouring Problem Solver (Group 25, Idea 8)

Interactive Python and Streamlit application for solving the vertex Graph Colouring Problem with three algorithms built from scratch: **Backtracking**, **Genetic Algorithm (SDP-GC)**, and **Memetic Algorithm (TabuCol + class-transfer crossover)**.

Repository: https://github.com/tareq-saeed/AI-Group25

Live demo: https://graph-colouring.streamlit.app/

## Live Demo

You can use the application directly in your browser without installing anything:

**https://graph-colouring.streamlit.app/**

To run it locally instead, follow the setup steps below.

## Requirements

- Python 3.11 or newer
- Dependencies listed in `requirements.txt` (`streamlit>=1.65.0`, `plotly>=6.3.0`, `scipy>=1.15.3`)

## Setup and Run

Open PowerShell (or a terminal) inside the extracted project folder and run:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run src/main.py
```

Using `python -m streamlit` runs Streamlit directly through your active Python interpreter, so `streamlit` does not need to be added to your system `PATH`.

If you prefer an isolated virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run src/main.py
```

On macOS or Linux, activate with `source .venv/bin/activate` and run `python3 -m streamlit run src/main.py`.

## Features

- **Graph input:** Create a graph manually, pick one of six built-in examples (Australia map, Wheel W6, Complete K5, Petersen, Grotzsch, Queens 5x5), or upload a DIMACS `.col` file (sample files are included in `data/`).
- **Search goals:**
  - **Test a fixed colour limit** checks whether a legal colouring exists using at most `k` colours.
  - **Find minimum colours** searches downward for the fewest colours within each algorithm's time/round budget. Backtracking proves optimality when it finishes; SDP-GC and Memetic retain their best legal colouring found so far.
- **Configurable parameters:** Adjust population size, mutation rate, and round limit for SDP-GC, and population size, tabu patience (`alpha`), minimum pool distance (`d_min`), and per-colour-limit time cap for Memetic.
- **Visualisation & replay:** Inspect final coloured graphs and replay search steps for Backtracking (up to 80 frames) and SDP-GC.
- **Statistics & export:** Compare algorithms side by side on the Statistics page (coloured graphs, metrics cards, comparison table, runtime and colour charts, session run history) and export single runs or full history to CSV or JSON.

## Project Layout

| Location | Purpose |
|---|---|
| `src/main.py` | Streamlit entry point and three-page navigation |
| `src/graph.py`, `src/coloring_solution.py` | Shared `Graph` and `ColoringSolution` classes |
| `src/graph_io.py` | Built-in examples, manual input validation, and DIMACS `.col` parser |
| `src/algorithms/backtracking_coloring.py` | Exact iterative-k Backtracking solver |
| `src/algorithms/sdp_gc.py` | Fixed-k Structure-Driven Genetic Algorithm (SDP-GC) |
| `src/algorithms/memetic/memetic.py` | Memetic Algorithm (greedy start, class-transfer crossover, TabuCol) |
| `src/gui/graph_setup.py` | Graph Setup page and algorithm parameter controls |
| `src/gui/graph_solver.py` | Solver page, step replay, metrics display, and export buttons |
| `src/gui/run_statistics.py` | Side-by-side Statistics page, comparison charts, and run history |
| `src/gui/runners.py` | Shared algorithm drivers, time/round caps, and replay capture |
| `src/gui/export_results.py` | CSV and JSON result formatting and downloads |
| `src/gui/graph_view.py`, `src/gui/replay.py`, `src/gui/state.py` | Plotly graph rendering, replay controls, and Streamlit session state |
| `data/` | Sample DIMACS `.col` benchmark graphs (`grotzsch.col`, `myciel4.col`, `queen5_5.col`) |
| `requirements.txt` | Python library dependencies with minimum versions |
| `UserManual.pdf` | Step-by-step guide to every GUI screen and feature | `.col` benchmark graphs (`grotzsch.col`, `myciel4.col`, `queen5_5.col`) |
| `requirements.txt` | Python library dependencies with minimum versions |
| `UserManual.pdf` | Step-by-step guide to every GUI screen and feature |
