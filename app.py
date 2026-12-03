"""
Aplicatia web (FastAPI + HTML/CSS) pentru optimizarea taierii placilor 2D.

Cum functioneaza:
- GET  /  -> afiseaza pagina cu formularul (valori implicite)
- POST /  -> formularul trimis; campul `action` spune ce buton a fost apasat:
    * "optimize"        -> ruleaza algoritmul ales si afiseaza planurile de taiere
    * "optimize:<algo>" -> la fel, dar cu algoritmul <algo> (butonul din comparatie)
    * "compare"         -> ruleaza toti algoritmii si afiseaza tabel + grafice
    * "upload"          -> incarca piesele dintr-un fisier CSV

Pagina este generata pe server cu Jinja2 (templates/index.html).
Graficele matplotlib sunt transformate in imagini PNG (base64) si puse in <img>.
Fisierele de export (CSV, JSON, PNG) sunt puse direct in pagina, ca linkuri
de descarcare: contin exact rezultatul afisat, fara sa se mai recalculeze nimic.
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
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from matplotlib.figure import Figure

from cutting.models import Board, Piece, Solution, base_piece_id
from cutting.metrics import compute_metrics, per_board_utilization, boards_used_per_type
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
from cutting.benchmark import run_benchmark

BASE_DIR = Path(__file__).parent

app = FastAPI(title="CutOptim2D")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

# ---- Algoritmii disponibili (cheie scurta -> solver + descriere pentru pagina) ----
ALGORITHMS = {
    "nfdh": NFDHSolver(),
    "ffdh": FFDHSolver(),
    "guillotine": GuillotineSolver(),
    "maxrects": MaxRectsSolver(),
}
ALGORITHM_INFO = {
    "nfdh": ("NFDH", "Next Fit Decreasing Height", "Rafturi; doar raftul curent. Cel mai simplu și rapid."),
    "ffdh": ("FFDH", "First Fit Decreasing Height", "Rafturi; caută primul raft în care încape piesa."),
    "guillotine": ("Guillotine", "Best Short Side Fit", "Tăieturi de la margine la margine, ca la fierăstrău."),
    "maxrects": ("MaxRects", "Best Short Side Fit", "Dreptunghiuri libere maximale; de obicei cel mai eficient."),
}

# ---- Valori implicite pentru formular ----
DEFAULT_SETTINGS = {"kerf": "4", "algorithm": "maxrects"}
DEFAULT_STOCK = [
    {"label": "Rest PAL", "width": "1200", "height": "800", "quantity": "1", "cost": "0"},
    {"label": "PAL Alb 18mm", "width": "2800", "height": "2070", "quantity": "", "cost": "15"},
]
DEFAULT_PIECES = [
    {"id": "P1", "label": "Usa dulap", "width": "600", "height": "800", "quantity": "2", "can_rotate": True},
    {"id": "P2", "label": "Polita", "width": "400", "height": "300", "quantity": "4", "can_rotate": True},
    {"id": "P3", "label": "Laterala", "width": "800", "height": "500", "quantity": "2", "can_rotate": False},
]

STOCK_FIELDS = ["label", "width", "height", "quantity", "cost"]
PIECE_FIELDS = ["id", "label", "width", "height", "quantity"]


# =====================================================================
# Citirea si validarea formularului
# =====================================================================

def read_table(form, prefix: str, fields: list[str]) -> list[dict]:
    """Citeste un tabel din formular.

    Fiecare coloana vine ca lista (ex: piece_width = [600, 400, ...]),
    in ordinea randurilor. Randurile complet goale sunt ignorate.
    """
    columns = {field: form.getlist(f"{prefix}_{field}") for field in fields}
    count = len(columns[fields[0]])
    rows = []
    for i in range(count):
        row = {f: str(columns[f][i]).strip() if i < len(columns[f]) else "" for f in fields}
        if any(row.values()):
            rows.append(row)
    return rows


def read_piece_rows(form) -> list[dict]:
    """Randurile tabelului de piese (cu coloana Rotire Da/Nu)."""
    rotate = form.getlist("piece_can_rotate")
    columns = {field: form.getlist(f"piece_{field}") for field in PIECE_FIELDS}
    rows = []
    for i in range(len(columns["width"])):
        row = {f: str(columns[f][i]).strip() for f in PIECE_FIELDS}
        row["can_rotate"] = i < len(rotate) and rotate[i] == "1"
        if any(row[f] for f in ["id", "label", "width", "height"]):
            rows.append(row)
    return rows


def _to_number(text: str) -> float | None:
    """Transforma un text in numar; intoarce None daca nu se poate."""
    try:
        return float(str(text).replace(",", "."))
    except ValueError:
        return None


def build_stock(rows: list[dict], errors: list[str]) -> list[Board]:
    """Transforma randurile tabelului de placi in obiecte Board, cu validare."""
    if not rows:
        errors.append("Adauga cel putin un tip de placa.")
        return []

    boards = []
    for i, row in enumerate(rows, start=1):
        width = _to_number(row["width"])
        height = _to_number(row["height"])
        quantity = _to_number(row["quantity"] or "0")   # gol = nelimitat
        cost = _to_number(row["cost"] or "0")
        row_errors = []

        if width is None or width <= 0:
            row_errors.append(f"Placa {i}: latimea trebuie > 0.")
        if height is None or height <= 0:
            row_errors.append(f"Placa {i}: inaltimea trebuie > 0.")
        if quantity is None or quantity < 0 or quantity != int(quantity):
            row_errors.append(f"Placa {i}: bucatile trebuie sa fie un numar intreg (gol = nelimitat).")
        if cost is None or cost < 0:
            row_errors.append(f"Placa {i}: costul trebuie sa fie >= 0.")

        errors.extend(row_errors)
        if not row_errors:
            boards.append(Board(
                width=width, height=height, quantity=int(quantity),
                cost_per_m2=cost, label=row["label"],
            ))
    return boards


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
        row_errors = []

        if width is None or width <= 0:
            row_errors.append(f"Piesa {i}: latimea trebuie > 0.")
        if height is None or height <= 0:
            row_errors.append(f"Piesa {i}: inaltimea trebuie > 0.")
        if quantity is None or quantity < 1 or quantity != int(quantity):
            row_errors.append(f"Piesa {i}: cantitatea trebuie sa fie un numar intreg >= 1.")
        if piece_id in seen_ids:
            row_errors.append(f"Piesa {i}: id-ul '{piece_id}' este folosit de mai multe ori.")
        seen_ids.add(piece_id)

        errors.extend(row_errors)
        if not row_errors:
            pieces.append(Piece(
                id=piece_id, width=width, height=height, quantity=int(quantity),
                can_rotate=row["can_rotate"], label=row["label"] or piece_id,
            ))
    return pieces


def read_kerf(settings: dict, errors: list[str]) -> float:
    """Citeste kerf-ul si verifica algoritmul ales."""
    kerf = _to_number(settings["kerf"] or "0")
    if kerf is None or kerf < 0:
        errors.append("Kerf-ul trebuie sa fie un numar >= 0.")
        kerf = 0.0
    if settings["algorithm"] not in ALGORITHMS:
        errors.append("Algoritm necunoscut.")
    return kerf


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
        has_label = "label" in df.columns and pd.notna(r["label"])
        rows.append({
            "id": str(r["id"]),
            "label": str(r["label"]) if has_label else str(r["id"]),
            "width": f"{r['width']:g}",
            "height": f"{r['height']:g}",
            "quantity": f"{r['quantity']:g}",
            "can_rotate": bool(rotate),
        })
    return rows


# =====================================================================
# Rezultate: imagini si fisiere de descarcat
# =====================================================================

def figure_to_base64(fig: Figure) -> str:
    """PNG codat base64 (pentru <img> si pentru descarcare), apoi elibereaza memoria."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def text_to_base64(text: str) -> str:
    """Text codat base64, pentru linkuri de descarcare (data:...;base64,...)."""
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def placements_table(solution: Solution, pieces: list[Piece]) -> list[dict]:
    """Lista de amplasari, folosita pentru export."""
    labels = {p.id: p.label for p in pieces}
    rows = []
    for p in solution.placements:
        sheet = solution.sheets[p.board_index]
        rows.append({
            "board": p.board_index + 1,
            "board_label": sheet.label,
            "board_width": sheet.width,
            "board_height": sheet.height,
            "piece_id": p.piece_id,
            "piece_label": labels.get(base_piece_id(p.piece_id), ""),
            "x": p.x,
            "y": p.y,
            "width": p.width,
            "height": p.height,
            "rotated": p.rotated,
        })
    return rows


def export_json(solution: Solution, stock: list[Board], pieces: list[Piece], kerf: float) -> str:
    """Rezultatul complet in format JSON."""
    metrics = compute_metrics(solution)
    data = {
        "algorithm": solution.algorithm_name,
        "kerf": kerf,
        "stock": [
            {"label": b.label, "width": b.width, "height": b.height,
             "quantity": b.quantity or None, "cost_per_m2": b.cost_per_m2, "used": used}
            for b, used in boards_used_per_type(solution, stock)
        ],
        "metrics": {
            "utilization_percent": metrics.utilization_percent,
            "waste_percent": metrics.waste_percent,
            "boards_used": metrics.boards_used,
            "total_cost": metrics.total_cost,
        },
        "placements": placements_table(solution, pieces),
        "unplaced": solution.unplaced,
    }
    return json.dumps(data, indent=2, ensure_ascii=False)


def group_unplaced(solution: Solution, pieces: list[Piece]) -> list[dict]:
    """Piesele neamplasate, grupate pe piesa originala: [{id, label, count}]."""
    counts: dict[str, int] = {}
    for uid in solution.unplaced:
        pid = base_piece_id(uid)
        counts[pid] = counts.get(pid, 0) + 1
    labels = {p.id: p.label for p in pieces}
    return [{"id": pid, "label": labels.get(pid, pid), "count": n} for pid, n in counts.items()]


def build_result(solution: Solution, stock: list[Board], pieces: list[Piece], kerf: float) -> dict:
    """Tot ce afiseaza pagina pentru o optimizare (indicatori, planuri, exporturi)."""
    utils = per_board_utilization(solution)
    pieces_per_board = [0] * solution.boards_used
    for p in solution.placements:
        pieces_per_board[p.board_index] += 1

    boards = []
    for i, fig in enumerate(plot_solution(solution)):
        sheet = solution.sheets[i]
        boards.append({
            "number": i + 1,
            "name": sheet.label or "Placă",
            "size": f"{sheet.width:g} × {sheet.height:g} mm",
            "image": figure_to_base64(fig),
            "utilization": utils[i],
            "pieces": pieces_per_board[i],
        })

    csv_text = pd.DataFrame(placements_table(solution, pieces)).to_csv(index=False)
    return {
        "metrics": compute_metrics(solution),
        "unplaced": group_unplaced(solution, pieces),
        "stock_usage": [
            {"name": b.label or "Placă", "size": f"{b.width:g} × {b.height:g}",
             "used": used, "available": b.quantity or "∞", "cost": used * b.cost}
            for b, used in boards_used_per_type(solution, stock)
        ],
        "boards": boards,
        "csv_b64": text_to_base64(csv_text),
        "json_b64": text_to_base64(export_json(solution, stock, pieces, kerf)),
    }


def build_comparison(stock: list[Board], pieces: list[Piece], kerf: float) -> dict:
    """Ruleaza toti algoritmii si pregateste tabelul + graficele de comparatie."""
    results = run_benchmark(stock, pieces, kerf, solvers=list(ALGORITHMS.values()))

    rows = []
    for key, r in zip(ALGORITHMS, results):
        m = r["metrics"]
        rows.append({
            "key": key,
            "name": r["algorithm"],
            "utilization": m.utilization_percent,
            "waste_m2": m.waste_area_mm2 / 1_000_000,
            "boards": m.boards_used,
            "cost": m.total_cost,
            "time_ms": m.elapsed_ms,
            "unplaced": m.unplaced_count,
            "errors": r["validation_errors"],
        })

    # Cel mai bun: cele mai putine piese neplasate, apoi cost minim, apoi utilizare maxima
    best = min(rows, key=lambda r: (r["unplaced"], r["cost"], r["boards"], -r["utilization"]))
    best["best"] = True

    return {
        "rows": rows,
        "charts": [
            figure_to_base64(plot_comparison_utilization(results)),
            figure_to_base64(plot_comparison_boards(results)),
            figure_to_base64(plot_comparison_time(results)),
        ],
        "all_valid": all(not r["errors"] for r in rows),
    }


def render_page(request: Request, settings: dict, stock_rows: list[dict],
                piece_rows: list[dict], **extra) -> HTMLResponse:
    """Genereaza pagina HTML din sablonul index.html."""
    context = {
        "settings": settings,
        "stock_rows": stock_rows,
        "rows": piece_rows,
        "algorithms": ALGORITHM_INFO,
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
    return render_page(
        request, dict(DEFAULT_SETTINGS),
        [dict(r) for r in DEFAULT_STOCK], [dict(r) for r in DEFAULT_PIECES],
    )


@app.post("/", response_class=HTMLResponse)
async def submit(request: Request):
    """Trateaza orice buton apasat in formular (vezi docstring-ul modulului)."""
    form = await request.form()
    action = str(form.get("action", "optimize"))
    settings = {key: str(form.get(key, default)).strip() for key, default in DEFAULT_SETTINGS.items()}
    stock_rows = read_table(form, "stock", STOCK_FIELDS)
    piece_rows = read_piece_rows(form)

    def page(**extra):
        return render_page(request, settings, stock_rows, piece_rows, **extra)

    # --- Incarcare CSV: doar inlocuim randurile tabelului de piese ---
    if action == "upload":
        upload = form.get("csv_file")
        if upload is None or not getattr(upload, "filename", ""):
            return page(errors=["Alege un fisier CSV."])
        try:
            piece_rows = rows_from_csv(await upload.read())
        except Exception as e:  # orice CSV invalid -> mesaj clar, nu crash
            return page(errors=[f"Eroare la citirea CSV: {e}"])
        return page(messages=[f"{len(piece_rows)} piese incarcate din CSV."])

    # --- "Vezi planul" din tabelul de comparatie: optimize:<algoritm> ---
    if action.startswith("optimize:"):
        settings["algorithm"] = action.split(":", 1)[1]
        action = "optimize"

    # --- Pentru restul actiunilor avem nevoie de date valide ---
    errors: list[str] = []
    stock = build_stock(stock_rows, errors)
    pieces = build_pieces(piece_rows, errors)
    kerf = read_kerf(settings, errors)
    if errors:
        return page(errors=errors)

    if action == "compare":
        return page(comparison=build_comparison(stock, pieces, kerf))

    solution = ALGORITHMS[settings["algorithm"]].solve(stock, pieces, kerf)
    return page(result=build_result(solution, stock, pieces, kerf))
