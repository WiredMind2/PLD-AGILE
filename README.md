# PLD-AGILE

## Team Member
- William MICHAUD
- Elise BACHET
- Louis LABORY
- Lou REINA--KUNTZIGER
- Jason LAVAL
- Andy GONZALES

## User Manual

### Backend

A modular FastAPI backend built for easy extensibility and scalability.

#### Prerequisites
- Python 3.12 (the version used for the results below; older versions were not tested)
- pip or pipenv

#### Installation

1. **Navigate to backend directory:**
   ```powershell
   cd backend
   ```

2. **Create virtual environment:**
   ```powershell
   python -m venv venv
   Windows : .\venv\Scripts\Activate.ps1
   Linux/Mac : source venv/bin/activate
   ```

3. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

4. **Run the server:**
   ```powershell
   python main.py
   ```

5. **Run the tests** (from `backend/`):
   ```powershell
   python -m pytest --cov=app --cov-report=term
   ```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive docs**: http://localhost:8000/docs
- **Alternative docs**: http://localhost:8000/redoc

### Frontend

### Prerequisites
- Node.js 14+
- npm or yarn

#### Installation

1. **Navigate to frontend directory:**
   ```powershell
   cd frontend
   ```

2. **Install dependencies:**
   ```powershell
   npm install
   ```

3. **Run the development server:**
   ```powershell
   npm run dev
   ```

The frontend will be available at:
- **Frontend**: http://localhost:3000

## Results

Measured on 2026-12-25 (Windows 11, Python 3.12.10, Node 24), commands run from `backend/` unless noted.

**Tests and coverage**

- Backend: `python -m pytest --cov=app --cov-report=term` gives 195 passed, 1 skipped, coverage of `app/` 95% (1366 statements, 63 not covered). The skipped file, `tests/test_api.py`, is a stale template test: it imports `app.main` and `items`/`users` endpoints that do not exist in this project.
- Frontend: no test suite. `npx tsc --noEmit` (type check) and `npm run build` both pass.

**Route solver against exhaustive search**

`python -m tools.benchmark_vs_bruteforce --repeats 10` compares the solver (`app/utils/TSP`) with an exhaustive search over all pickup-before-delivery orders, on the scenarios of `fichiersXMLPickupDelivery/`. The gap is measured on the real directed route length. Beyond 10 nodes exhaustive search is infeasible, so the optimum comes from an exact dynamic program (Held-Karp with precedence), which the test suite checks against exhaustive search.

| Scenario | Nodes | Gap to optimum | Solver time | Exhaustive search time (incl. its distance matrix) |
|---|---|---|---|---|
| petit1 | 2 | 0.00% | 0.002 s | 0.001 s |
| petit2 | 4 | 0.00% | 0.004 s | 0.002 s |
| moyen3 | 6 | 0.00% | 0.33 s | 0.04 s |
| moyen5 | 10 | 11.68% | 0.96 s | 6.45 s |
| grand7 | 14 | 6.81% | not timed | infeasible (exact DP reference) |
| grand9 | 18 | 17.96% | not timed | infeasible (exact DP reference) |

- The gap ranges from 0.00% to 17.96% over the six scenarios. Ten runs per scenario gave the same gap every time.
- The solver is faster than exhaustive search only at 10 nodes (6.8x). It is slower at 2 to 6 nodes. The solver time includes its shortest-path computation on the full city map.
- The solver optimises a symmetric distance matrix (the cheaper direction of each pair), then the route is expanded along one-way streets. That mismatch is the likely cause of the gaps; it has not been fixed.
- Earlier documents (`deliverables/tsp_performance_report.tex`) quote "0-4.5% of optimal" and "4-150x faster" for a "Christofides" solver. Those figures do not reproduce. The 4.5% is the gap of the symmetric compact cost (16,797.86 against 16,081.22 on moyen5), not of the real route, and 150x is not measured on any scenario. The solver contains no Christofides step: it builds tours with nearest-neighbour, savings and insertion heuristics, then improves them with 2-opt and Or-opt local search.
- `python run_benchmark.py` writes `tools/benchmark_results/benchmark_results.csv` and the graphs.

## Deliverables
[Click Here](https://github.com/WiredMind2/PLD-AGILE/tree/main/deliverables#readme)
