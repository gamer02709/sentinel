"""
Aplicatia web (FastAPI + HTML/CSS) pentru optimizarea taierii placilor 2D.

Cum functioneaza:
- GET  /  -> afiseaza pagina cu formularul (valori implicite)
- POST /  -> formularul trimis; campul `action` spune ce buton a fost apasat:
    * "optimize"  -> ruleaza algoritmul ales si afiseaza planurile de taiere
    * "compare"   -> ruleaza toti algoritmii si afiseaza tabel + grafice
    * "upload"    -> incarca piesele dintr-un fisier CSV
    * "export_csv" / "export_json" / "png_N" -> descarca rezultatul

Pagina este generata pe server cu Jinja2 (templates/index.html).
Graficele matplotlib sunt transformate in imagini PNG (base64) si puse in <img>.
Aici este DOAR interfata; toata logica de calcul este in pachetul `cutting/`.

Pornire:  uvicorn app:app --reload
"""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from matplotlib.figure import Figure

from cutting.models import Board, Piece, Solution
from cutting.metrics import compute_metrics, per_board_utilization
from cutting.algorithms.nfdh import NFDHSolver
from cutting.algorithms.ffdh import FFDHSolver
from cutting.algorithms.guillotine import GuillotineSolver
from cutting.algorithms.maxrects import MaxRectsSolver
from cutting.plotting import (
    plot_solution,
    plot_comparison_utilization,
    plot_comparison_boards,
    plot_comparison_time,
)
from cutting.benchmark import run_benchmark, benchmark_to_dataframe

BASE_DIR = Path(__file__).parent

app = FastAPI(title="CutOptim2D")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

# ---- Algoritmii disponibili (cheie scurta -> solver) ----
ALGORITHMS = {
    "nfdh": NFDHSolver(),
    "ffdh": FFDHSolver(),
    "guillotine": GuillotineSolver(),
    "maxrects": MaxRectsSolver(),
}
ALGORITHM_LABELS = {
    "nfdh": "NFDH — Next Fit Decreasing Height",
    "ffdh": "FFDH — First Fit Decreasing Height",
    "guillotine": "Guillotine — Best Short Side Fit",
    "maxrects": "MaxRects — Best Short Side Fit",
}

# ---- Valori implicite pentru formular ----
DEFAULT_SETTINGS = {
    "board_width": "2800",
    "board_height": "2070",
    "board_cost": "15",
    "kerf": "4",
    "algorithm": "maxrects",
}
DEFAULT_PIECES = [
    {"id": "P1", "label": "Usa dulap", "width": "600", "height": "800", "quantity": "2", "can_rotate": True},
    {"id": "P2", "label": "Polita", "width": "400", "height": "300", "quantity": "4", "can_rotate": True},
    {"id": "P3", "label": "Laterala", "width": "800", "height": "500", "quantity": "2", "can_rotate": False},
]

PIECE_FIELDS = ["id", "label", "width", "height", "quantity"]


# =====================================================================
# Citirea si validarea formularului
# =====================================================================

def read_settings(form) -> dict:
    """Citeste parametrii placii/algoritmului din formular (ca text)."""
    return {key: str(form.get(key, default)).strip() for key, default in DEFAULT_SETTINGS.items()}


def read_piece_rows(form) -> list[dict]:
    """Citeste randurile tabelului de piese din formular.

    Fiecare coloana vine ca lista (piece_id, piece_width, ...), in ordinea randurilor.
    Randurile complet goale sunt ignorate.
    """
    columns = {field: form.getlist(f"piece_{field}") for field in PIECE_FIELDS}
    rotate = form.getlist("piece_can_rotate")
    rows = []
    for i in range(len(columns["width"])):
        row = {field: str(columns[field][i]).strip() for field in PIECE_FIELDS}
        row["can_rotate"] = i < len(rotate) and rotate[i] == "1"
        if any(row[f] for f in ["id", "label", "width", "height"]):
            rows.append(row)
    return rows


def _to_number(text: str) -> float | None:
    """Transforma un text in numar; intoarce None daca nu se poate."""
    try:
        return float(text.replace(",", "."))
    except (ValueError, AttributeError):
        return None


def build_board(settings: dict, errors: list[str]) -> tuple[Board | None, float]:
    """Construieste placa si kerf-ul; adauga mesaje in `errors` daca ceva e gresit."""
    width = _to_number(settings["board_width"])
    height = _to_number(settings["board_height"])
    cost = _to_number(settings["board_cost"])
    kerf = _to_number(settings["kerf"])

    if width is None or width <= 0:
        errors.append("Latimea placii trebuie sa fie un numar > 0.")
    if height is None or height <= 0:
        errors.append("Inaltimea placii trebuie sa fie un numar > 0.")
    if cost is None or cost < 0:
        errors.append("Costul per m² trebuie sa fie un numar >= 0.")
    if kerf is None or kerf < 0:
        errors.append("Kerf-ul trebuie sa fie un numar >= 0.")
    if settings["algorithm"] not in ALGORITHMS:
        errors.append("Algoritm necunoscut.")

    if errors:
        return None, 0.0
    return Board(width=width, height=height, cost_per_m2=cost), kerf


def build_pieces(rows: list[dict], errors: list[str]) -> list[Piece]:
    """Transforma randurile din tabel in obiecte Piece, cu validare."""
    if not rows:
        errors.append("Adauga cel putin o piesa.")
        return []

    pieces = []
    seen_ids = set()
    for i, row in enumerate(rows, start=1):
        width = _to_number(row["width"])
        height = _to_number(row["height"])
        quantity = _to_number(row["quantity"])
        piece_id = row["id"] or f"P{i}"

        if width is None or width <= 0:
            errors.append(f"Randul {i}: latimea trebuie > 0.")
        if height is None or height <= 0:
            errors.append(f"Randul {i}: inaltimea trebuie > 0.")
        if quantity is None or quantity < 1 or quantity != int(quantity):
            errors.append(f"Randul {i}: cantitatea trebuie sa fie un numar intreg >= 1.")
        if piece_id in seen_ids:
            errors.append(f"Randul {i}: id-ul '{piece_id}' este folosit de mai multe ori.")
        seen_ids.add(piece_id)

        if not errors:
            pieces.append(Piece(
                id=piece_id,
                width=width,
                height=height,
                quantity=int(quantity),
                can_rotate=row["can_rotate"],
                label=row["label"] or piece_id,
            ))
    return pieces


def rows_from_csv(content: bytes) -> list[dict]:
    """Citeste piesele dintr-un CSV (coloane: id, width, height, quantity, [can_rotate], [label])."""
    df = pd.read_csv(io.BytesIO(content))
    required = {"id", "width", "height", "quantity"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"lipsesc coloanele: {', '.join(sorted(missing))}")

    rows = []
    for _, r in df.iterrows():
        rotate = r.get("can_rotate", True)
        if isinstance(rotate, str):
            rotate = rotate.strip().lower() in ("true", "1", "da", "yes")
        rows.append({
            "id": str(r["id"]),
            "label": str(r["label"]) if "label" in df.columns and pd.notna(r["label"]) else str(r["id"]),
            "width": str(r["width"]),
            "height": str(r["height"]),
            "quantity": str(r["quantity"]),
            "can_rotate": bool(rotate),
        })
    return rows


# =====================================================================
# Rezultate: grafice si fisiere de export
# =====================================================================

def figure_to_png(fig: Figure) -> bytes:
    """Salveaza o figura matplotlib ca PNG (bytes) si elibereaza memoria."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()


def figure_to_base64(fig: Figure) -> str:
    """PNG codat base64, gata de pus in <img src="data:image/png;base64,...">."""
    return base64.b64encode(figure_to_png(fig)).decode("ascii")


def placements_table(solution: Solution) -> list[dict]:
    """Lista de amplasari, folosita pentru tabel si export."""
    return [
        {
            "piece_id": p.piece_id,
            "board_index": p.board_index,
            "x": p.x,
            "y": p.y,
            "width": p.width,
            "height": p.height,
            "rotated": p.rotated,
        }
        for p in solution.placements
    ]


def export_json(solution: Solution, board: Board, kerf: float) -> str:
    """Rezultatul complet in format JSON."""
    metrics = compute_metrics(solution, board)
    data = {
        "algorithm": solution.algorithm_name,
        "board": {"width": board.width, "height": board.height},
        "kerf": kerf,
        "metrics": {
            "utilization_percent": metrics.utilization_percent,
            "waste_percent": metrics.waste_percent,
            "boards_used": metrics.boards_used,
            "total_cost": metrics.total_cost,
        },
        "placements": placements_table(solution),
        "unplaced": solution.unplaced,
    }
    return json.dumps(data, indent=2)


def download(content, filename: str, media_type: str) -> Response:
    """Raspuns HTTP care face browserul sa descarce un fisier."""
    headers = {"Content-Disposition": f'attachment; filename="{filename}"'}
    return Response(content=content, media_type=media_type, headers=headers)


def render_page(request: Request, settings: dict, rows: list[dict], **extra) -> HTMLResponse:
    """Genereaza pagina HTML din sablonul index.html."""
    context = {
        "settings": settings,
        "rows": rows,
        "algorithms": ALGORITHM_LABELS,
        "errors": [],
        "messages": [],
        "result": None,
        "comparison": None,
    }
    context.update(extra)
    return templates.TemplateResponse(request, "index.html", context)


# =====================================================================
# Rute
# =====================================================================

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    """Pagina initiala cu valorile implicite."""
    return render_page(request, dict(DEFAULT_SETTINGS), [dict(r) for r in DEFAULT_PIECES])


@app.post("/")
async def submit(request: Request):
    """Trateaza orice buton apasat in formular (vezi docstring-ul modulului)."""
    form = await request.form()
    action = str(form.get("action", "optimize"))
    settings = read_settings(form)
    rows = read_piece_rows(form)

    # --- Incarcare CSV: doar inlocuim randurile din tabel ---
    if action == "upload":
        upload = form.get("csv_file")
        if upload is None or not getattr(upload, "filename", ""):
            return render_page(request, settings, rows, errors=["Alege un fisier CSV."])
        try:
            rows = rows_from_csv(await upload.read())
        except Exception as e:  # orice CSV invalid -> mesaj clar, nu crash
            return render_page(request, settings, rows, errors=[f"Eroare la citirea CSV: {e}"])
        return render_page(request, settings, rows, messages=[f"{len(rows)} piese incarcate din CSV."])

    # --- Pentru restul actiunilor avem nevoie de date valide ---
    errors: list[str] = []
    board, kerf = build_board(settings, errors)
    pieces = build_pieces(rows, errors)
    if errors:
        return render_page(request, settings, rows, errors=errors)

    # --- Comparatie intre toti algoritmii ---
    if action == "compare":
        results = run_benchmark(board, pieces, kerf)
        df = benchmark_to_dataframe(results)
        comparison = {
            "columns": list(df.columns),
            "rows": df.values.tolist(),
            "charts": [
                figure_to_base64(plot_comparison_utilization(results)),
                figure_to_base64(plot_comparison_boards(results)),
                figure_to_base64(plot_comparison_time(results)),
            ],
            "validation_errors": [
                f"{r['algorithm']}: " + "; ".join(r["validation_errors"])
                for r in results if r["validation_errors"]
            ],
        }
        return render_page(request, settings, rows, comparison=comparison)

    # --- Optimizare cu algoritmul ales (si exporturile ei) ---
    solver = ALGORITHMS[settings["algorithm"]]
    solution = solver.solve(board, pieces, kerf)

    if action == "export_csv":
        csv_text = pd.DataFrame(placements_table(solution)).to_csv(index=False)
        return download(csv_text, "cutting_plan.csv", "text/csv")
    if action == "export_json":
        return download(export_json(solution, board, kerf), "cutting_plan.json", "application/json")
    if action.startswith("png_"):
        index_ = int(action.removeprefix("png_"))
        figs = plot_solution(solution, board)
        if not 0 <= index_ < len(figs):
            return render_page(request, settings, rows, errors=["Placa ceruta nu exista."])
        png = figure_to_png(figs[index_])
        for other in figs:
            plt.close(other)
        return download(png, f"placa_{index_ + 1}.png", "image/png")

    # action == "optimize"
    utils = per_board_utilization(solution, board)
    result = {
        "algorithm": ALGORITHM_LABELS[settings["algorithm"]],
        "metrics": compute_metrics(solution, board),
        "unplaced": solution.unplaced,
        "boards": [
            {"image": figure_to_base64(fig), "utilization": utils[i],
             "pieces": sum(1 for p in solution.placements if p.board_index == i)}
            for i, fig in enumerate(plot_solution(solution, board))
        ],
    }
    return render_page(request, settings, rows, result=result)
