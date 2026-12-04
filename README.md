# CutOptim2D — 2D Cutting Stock Optimization

Application for optimizing the usage of MDF, PAL (chipboard) or similar flat material boards through 2D bin packing algorithms.

## Features

- **4 algorithms**: NFDH, FFDH, Guillotine (Best Short Side Fit), MaxRects (Best Short Side Fit)
- **Mixed board stock** — several board types at once (e.g. offcuts + full sheets), each with its own size, quantity (empty = unlimited) and cost; boards are used in list order
- **Visual cutting plans** with matplotlib (color-coded pieces, rotation indicators)
- **Reusable offcuts** — leftover material is split into reusable offcuts (both sides ≥ a minimum size) and real scrap; offcuts are drawn on the plans and can be put back into the stock with one click
- **Algorithm comparison** — utilization, material breakdown (pieces / offcuts / scrap), board count and execution time charts, plus the cutting plans of all algorithms side by side
- **Cutting list per board** — under each plan: which pieces go on that board (ID, name, size, count, rotated)
- **Printable cutting sheet** — "Print" button; one board per A4 page with its plan and cutting list (print stylesheet, no PDF library)
- **Piece labels** — "Labels" prints one sticker per cut piece (ID, name, size, copy number, board) on A4 sheets of 3 × 8 labels (70 × 37 mm), in the order pieces come off the table
- **Table tools** — reorder stock boards (↑↓), sort pieces by clicking a column header, search pieces by ID or name, undo a deleted row; on phones every row becomes a card
- **Ready-made examples** — kitchen, wardrobe and a large mixed order, loaded with one click
- **Paste from Excel** — copy cells in Excel and press Ctrl+V in a table cell; missing rows are added, a header row is skipped
- **Save / open project** — download the entered data (settings, stock, pieces) as JSON and open it later; an exported result JSON can be opened too
- **Dark mode** — toggle in the header (follows the system setting by default; printing is always light)
- **Cutting cost** — estimated cut length per board (shared cuts between adjacent pieces counted once) × price per metre; production cost = material + cutting, used to pick the best algorithm
- **Theoretical lower bound** — minimum possible number of boards and cost; shows when a result is provably optimal (board count)
- **Benchmark page** (`/benchmark`) — all algorithms on 6 reproducible datasets (fixed seeds), with per-set tables, charts and a summary
- **Kerf support** — accounts for blade width in all calculations
- **CSV import/export** — load pieces from CSV, export cutting plans
- **JSON & PNG export** — download exactly the result shown on the page (one PNG per board)
- **Validation** — automatic correctness checking (no overlaps, no out-of-bounds pieces)
- **Inline input errors** — every invalid cell is outlined in red with its message right under it (server-side validation, all errors at once)
- **Large orders** — up to 2000 pieces; plans are drawn and freed one at a time, and the comparison shows at most 6 plan thumbnails per algorithm
- **Step-by-step animation** — "Step by step" replays how an algorithm places each piece (sort order, chosen position, new boards, unplaced pieces); each board is one matplotlib SVG and the page only shows/hides pieces (← → keys work)
- **Click to enlarge** — any plan or chart opens full screen (handy on a projector)
- **Streamed results** — the page is sent as a stream: metrics and tables appear right after the calculation (under a second), and the cutting plans appear one by one while they are being drawn

## Installation

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows

pip install -r requirements.txt
```

## Usage

### Run the web app (FastAPI)

```bash
uvicorn app:app --reload
```

Then open http://127.0.0.1:8000 in your browser.

### Run tests

```bash
pytest tests/ -v
```

### Run from terminal (without UI)

```python
from cutting.models import Board, Piece
from cutting.algorithms.maxrects import MaxRectsSolver
from cutting.metrics import compute_metrics

stock = [
    Board(width=1200, height=800, quantity=1, label="Offcut"),          # used first
    Board(width=2800, height=2070, quantity=0, cost_per_m2=15.0),      # 0 = unlimited
]
pieces = [
    Piece(id="P1", width=600, height=800, quantity=4),
    Piece(id="P2", width=400, height=300, quantity=6),
]

solver = MaxRectsSolver()
solution = solver.solve(stock, pieces, kerf=4.0)   # a single Board also works
metrics = compute_metrics(solution)

print(f"Utilization: {metrics.utilization_percent}%")
print(f"Boards used: {metrics.boards_used}")
print([b.label or "full sheet" for b in solution.sheets])
```

## Deploy on Render (free)

GitHub Pages can't run this app: it only serves static files, and here the
calculations and plots are done in Python on the server. Render runs it for free.

1. Create an account on [render.com](https://render.com) (sign in with GitHub).
2. **New → Blueprint**, pick this repository. Render reads `render.yaml`
   (branch `v3`, `pip install -r requirements.txt`, start with uvicorn) and creates the web service.
3. Wait for the first build (a few minutes), then open the `https://cutoptim2d….onrender.com` link.

Every push to `v3` redeploys automatically.
Free plan notes: the app sleeps after ~15 minutes without visits (the next visit
takes ~30–60 s to wake it up) and has little RAM (~512 MB), so very large orders
may be slow or fail; the built-in examples work fine.
For a presentation, running it locally is the safest option.

## Project Structure

```
app.py                    # FastAPI web UI (routes + form handling, no algorithm logic)
render.yaml               # Render deployment config (free web service)
examples.py               # Ready-made example orders for the "Load example" buttons
templates/base.html       # Shared layout (header, navigation)
templates/_icons.html     # Inline SVG icon set (no icon library)
templates/index.html      # Optimization page (Jinja2 template)
templates/benchmark.html  # Benchmark page
static/style.css          # Styling
static/app.js             # Small script: add / remove rows, paste from Excel, open project, print
static/theme.js           # Light / dark theme toggle
static/zoom.js            # Click a plan or chart to enlarge it
cutting/
  models.py               # Dataclasses: Board, Piece, Placement, Solution
  algorithms/
    base.py               # Common steps for all solvers + BoardStock
    shelf.py              # Shelf helpers shared by NFDH and FFDH
    nfdh.py               # Next Fit Decreasing Height
    ffdh.py               # First Fit Decreasing Height
    guillotine.py         # Guillotine (Best Short Side Fit + split rule)
    maxrects.py           # MaxRects (Best Short Side Fit)
  metrics.py              # Utilization %, waste, cost, time
  geometry.py             # Free rectangles (shared by MaxRects and offcuts)
  bounds.py               # Theoretical lower bound (min boards, min cost)
  steps.py                # Algorithm steps for the step-by-step animation
  cuts.py                 # Cut length and cutting cost
  offcuts.py              # Reusable offcuts vs real scrap
  plotting.py             # Matplotlib functions (return Figure)
  validation.py           # Correctness checks for any solution
  benchmark.py            # Run all algorithms on the same data
tests/
  test_algorithms.py      # Parameterized tests for all solvers
  test_validation.py      # Tests for validation module
  test_metrics.py         # Tests for metrics module
  test_plotting.py        # Tests for stable colors and figures
  test_offcuts.py         # Tests for reusable offcuts
  test_bounds.py          # Tests for the theoretical lower bound
  test_cuts.py            # Tests for cut length / cutting cost
  test_steps.py           # Tests for the algorithm steps (animation)
  test_app.py             # Tests for the web interface (FastAPI TestClient)
docs/
  ALGORITHMS.md           # Algorithm explanations (in Romanian)
```

## Algorithms

See [docs/ALGORITHMS.md](docs/ALGORITHMS.md) for detailed explanations of each algorithm (in Romanian).
