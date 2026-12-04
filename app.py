"""
Aplicatia web (FastAPI + HTML/CSS) pentru optimizarea taierii placilor 2D.

Cum functioneaza:
- GET  /  -> afiseaza pagina cu formularul (valori implicite)
- GET  /benchmark -> ruleaza toti algoritmii pe seturile de date de test (seed fix)
- POST /  -> formularul trimis; campul `action` spune ce buton a fost apasat:
    * "optimize"        -> ruleaza algoritmul ales si afiseaza planurile de taiere
    * "optimize:<algo>" -> la fel, dar cu algoritmul <algo> (butonul din comparatie)
    * "compare"         -> ruleaza toti algoritmii si afiseaza tabel + grafice
    * "upload"          -> incarca piesele dintr-un fisier CSV
    * "add_offcuts"     -> actualizeaza stocul dupa taiere: scade placile folosite
                           si adauga resturile reutilizabile la inceputul listei
    * "example:<cheie>" -> incarca un exemplu gata facut (examples.py) in tabele
    * "save_project"    -> descarca datele introduse (setari, stoc, piese) ca JSON
    * "load_project"    -> incarca un proiect salvat (sau un rezultat exportat in JSON)
    * "animate"         -> arata algoritmul pas cu pas (animate:<algo> pentru alt algoritm)

Pagina este generata pe server cu Jinja2 (templates/index.html).
Graficele matplotlib sunt transformate in imagini PNG (base64) si puse in <img>.
Pagina se trimite in flux (streaming): rezultatul (indicatori, costuri, tabele)
ajunge imediat in browser, iar planurile de taiere apar pe rand, pe masura ce
se deseneaza. Calculul dureaza sub o secunda; desenul e partea lenta.
Fisierele de export (CSV, JSON, PNG) sunt puse direct in pagina, ca linkuri
de descarcare: contin exact rezultatul afisat, fara sa se mai recalculeze nimic.
Aici este DOAR interfata; toata logica de calcul este in pachetul `cutting/`.

Pornire:  uvicorn app:app --reload
"""

from __future__ import annotations

import base64
import io
import json
import itertools
import math
import threading
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from matplotlib.figure import Figure

from cutting.models import Board, Piece, Solution, as_board_list, base_piece_id
from cutting.metrics import compute_metrics, per_board_utilization, boards_used_per_type
from cutting.algorithms.nfdh import NFDHSolver
from cutting.algorithms.ffdh import FFDHSolver
from cutting.algorithms.guillotine import GuillotineSolver
from cutting.algorithms.maxrects import MaxRectsSolver
from cutting.plotting import (
    iter_board_figures,
    plot_comparison_utilization,
    plot_comparison_boards,
    plot_comparison_time,
    plot_comparison_material,
    plot_benchmark_summary,
    plot_comparison_cost,
)
from cutting.benchmark import (
    BENCHMARK_CONFIGS,
    best_result,
    boards_over_minimum,
    generate_test_pieces,
    run_benchmark,
)
from cutting.bounds import lower_bound
from cutting.cuts import cut_lengths, cutting_cost
from cutting.offcuts import Offcut, find_offcuts, summarize_leftover
from cutting.plotting import plot_board
from cutting.steps import Step, solution_steps
from examples import EXAMPLES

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

# Pentru animatia „pas cu pas”: dupa ce se sorteaza piesele si ce regula are fiecare pas
ALGORITHM_STEPS = {
    "nfdh": ("înălțime, descrescător",
             "Piesa merge pe raftul curent, la dreapta. Dacă nu încape, se deschide un raft nou "
             "dedesubt; dacă nu mai e loc pe placă, se trece la o placă nouă (cea veche nu mai e folosită)."),
    "ffdh": ("înălțime, descrescător",
             "Piesa merge pe primul raft (de pe orice placă începută) în care încape. "
             "Dacă nu există, se deschide un raft nou sau o placă nouă."),
    "guillotine": ("arie, descrescător",
                   "Se alege dreptunghiul liber în care piesa lasă cea mai mică latură rămasă "
                   "(Best Short Side Fit); restul se taie în două dreptunghiuri, de la margine la margine."),
    "maxrects": ("arie, descrescător",
                 "Se alege, dintre dreptunghiurile libere maximale, cel în care piesa lasă cea mai mică "
                 "latură rămasă (Best Short Side Fit); apoi se actualizează toate dreptunghiurile libere."),
}

# ---- Valori implicite pentru formular ----
DEFAULT_SETTINGS = {"kerf": "4", "algorithm": "maxrects", "min_offcut": "200", "cut_price": "2"}
DEFAULT_STOCK = [
    {"label": "Rest PAL", "width": "1200", "height": "800", "quantity": "1", "cost": "0"},
    {"label": "PAL Alb 18mm", "width": "2800", "height": "2070", "quantity": "", "cost": "15"},
]
DEFAULT_PIECES = [
    {"id": "P1", "label": "Usa dulap", "width": "600", "height": "800", "quantity": "2", "can_rotate": True},
    {"id": "P2", "label": "Polita", "width": "400", "height": "300", "quantity": "4", "can_rotate": True},
    {"id": "P3", "label": "Laterala", "width": "800", "height": "500", "quantity": "2", "can_rotate": False},
]

# ---- Limite, ca o comanda uriasa sa nu blocheze serverul ----
# Un rand de piesa are 6 campuri; limita de mai jos permite cateva mii de randuri
MAX_FORM_FIELDS = 30_000
MAX_TOTAL_PIECES = 2000     # bucati in total (suma cantitatilor)
MAX_COMPARE_PLANS = 6       # cate planuri mici se arata pe algoritm in comparatie
MAX_ANIMATION_STEPS = 300   # animatia pas cu pas: cel mult atatea piese (bucati)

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


def build_stock(rows: list[dict], errors: list[str], field_errors: dict | None = None) -> list[Board]:
    """Transforma randurile tabelului de placi in obiecte Board, cu validare.

    `field_errors` primeste mesajul fiecarui camp gresit, cu cheia
    "stock-<rand>-<camp>", ca pagina sa marcheze exact celula aceea.
    """
    field_errors = {} if field_errors is None else field_errors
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

        def bad(field: str, message: str) -> None:
            row_errors.append(f"Placa {i}: {message}")
            field_errors[f"stock-{i}-{field}"] = message

        if width is None or width <= 0:
            bad("width", "latimea trebuie > 0.")
        if height is None or height <= 0:
            bad("height", "inaltimea trebuie > 0.")
        if quantity is None or quantity < 0 or quantity != int(quantity):
            bad("quantity", "bucatile trebuie sa fie un numar intreg (gol = nelimitat).")
        if cost is None or cost < 0:
            bad("cost", "costul trebuie sa fie >= 0.")

        errors.extend(row_errors)
        if not row_errors:
            boards.append(Board(
                width=width, height=height, quantity=int(quantity),
                cost_per_m2=cost, label=row["label"],
            ))
    return boards


def build_pieces(rows: list[dict], errors: list[str], field_errors: dict | None = None) -> list[Piece]:
    """Transforma randurile din tabel in obiecte Piece, cu validare.

    `field_errors` primeste mesajul fiecarui camp gresit ("piece-<rand>-<camp>").
    """
    field_errors = {} if field_errors is None else field_errors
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

        def bad(field: str, message: str) -> None:
            row_errors.append(f"Piesa {i}: {message}")
            field_errors[f"piece-{i}-{field}"] = message

        if width is None or width <= 0:
            bad("width", "latimea trebuie > 0.")
        if height is None or height <= 0:
            bad("height", "inaltimea trebuie > 0.")
        if quantity is None or quantity < 1 or quantity != int(quantity):
            bad("quantity", "cantitatea trebuie sa fie un numar intreg >= 1.")
        if piece_id in seen_ids:
            bad("id", f"id-ul '{piece_id}' este folosit de mai multe ori.")
        seen_ids.add(piece_id)

        errors.extend(row_errors)
        if not row_errors:
            pieces.append(Piece(
                id=piece_id, width=width, height=height, quantity=int(quantity),
                can_rotate=row["can_rotate"], label=row["label"] or piece_id,
            ))

    total = sum(p.quantity for p in pieces)
    if total > MAX_TOTAL_PIECES:
        errors.append(
            f"Prea multe piese: {total} bucati in total (maxim {MAX_TOTAL_PIECES}). "
            "Imparte comanda in mai multe parti."
        )
    return pieces


def read_options(settings: dict, errors: list[str], field_errors: dict | None = None) -> dict:
    """Citeste setarile numerice (kerf, latura minima a unui rest, pretul taierii).

    Intoarce {"kerf": ..., "min_offcut": ..., "cut_price": ...}; verifica si algoritmul ales.
    Campurile gresite ajung si in `field_errors` (cheia = numele campului).
    """
    field_errors = {} if field_errors is None else field_errors

    def bad(field: str, message: str) -> None:
        errors.append(message)
        field_errors[field] = message

    kerf = _to_number(settings["kerf"] or "0")
    if kerf is None or kerf < 0:
        bad("kerf", "Kerf-ul trebuie sa fie un numar >= 0.")
        kerf = 0.0
    min_offcut = _to_number(settings["min_offcut"])
    if min_offcut is None or min_offcut <= 0:
        bad("min_offcut", "Latura minima a unui rest reutilizabil trebuie sa fie > 0.")
        min_offcut = 1.0
    cut_price = _to_number(settings["cut_price"] or "0")
    if cut_price is None or cut_price < 0:
        bad("cut_price", "Pretul relativ al taierii trebuie sa fie un numar >= 0.")
        cut_price = 0.0
    if settings["algorithm"] not in ALGORITHMS:
        errors.append("Algoritm necunoscut.")
    return {"kerf": kerf, "min_offcut": min_offcut, "cut_price": cut_price}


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
# Proiect: salvarea si incarcarea datelor introduse (JSON)
# =====================================================================

PROJECT_FORMAT = "cutoptim2d-project"


def project_data(settings: dict, stock_rows: list[dict], piece_rows: list[dict]) -> dict:
    """Datele introduse in pagina, ca dictionar (se salveaza ca JSON)."""
    return {
        "format": PROJECT_FORMAT,
        "version": 1,
        "settings": settings,
        "stock": stock_rows,
        "pieces": piece_rows,
    }


def parse_project(content: bytes) -> tuple[dict, list[dict], list[dict]]:
    """Citeste un proiect salvat: intoarce (setari, randuri stoc, randuri piese).

    Merge si cu JSON-ul de rezultat exportat, pentru ca acesta contine proiectul
    sub cheia "project". Ridica ValueError cu un mesaj clar daca fisierul nu e bun.
    """
    try:
        data = json.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ValueError("fisierul nu este un JSON valid")
    if isinstance(data, dict) and isinstance(data.get("project"), dict):
        data = data["project"]          # JSON de rezultat -> proiectul din el
    if not isinstance(data, dict) or data.get("format") != PROJECT_FORMAT:
        raise ValueError("fisierul nu este un proiect CutOptim2D")

    stock, pieces = data.get("stock"), data.get("pieces")
    if not isinstance(stock, list) or not isinstance(pieces, list):
        raise ValueError("lipsesc tabelele de placi sau de piese")
    if not all(isinstance(r, dict) for r in stock + pieces):
        raise ValueError("randurile din tabele nu au formatul corect")

    # Pastram doar campurile cunoscute, ca text (asa cum sunt in formular)
    stock_rows = [{f: str(r.get(f) or "") for f in STOCK_FIELDS} for r in stock]
    piece_rows = [
        {**{f: str(r.get(f) or "") for f in PIECE_FIELDS}, "can_rotate": bool(r.get("can_rotate", True))}
        for r in pieces
    ]
    saved = data.get("settings") if isinstance(data.get("settings"), dict) else {}
    settings = {k: str(saved.get(k, default)) for k, default in DEFAULT_SETTINGS.items()}
    return settings, stock_rows, piece_rows


# =====================================================================
# Rezultate: imagini si fisiere de descarcat
# =====================================================================

def figure_to_base64(fig: Figure, dpi: int = 150) -> str:
    """PNG codat base64 (pentru <img> si pentru descarcare), apoi elibereaza memoria."""
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode("ascii")


# pyplot nu e sigur cand doua fire deseneaza deodata; paginile trimise in flux
# deseneaza in fire separate, deci desenam pe rand, o figura odata.
PLOT_LOCK = threading.Lock()


def draw_pngs(figures: Iterator[Figure], dpi: int = 150) -> Iterator[str]:
    """Deseneaza figurile pe rand si da PNG-ul fiecareia (base64) imediat ce e gata."""
    while True:
        with PLOT_LOCK:
            fig = next(figures, None)
            if fig is None:
                return
            png = figure_to_base64(fig, dpi)
        yield png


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


def export_json(
    solution: Solution, stock: list[Board], pieces: list[Piece], opts: dict,
    offcuts: list[Offcut], costs: dict, project: dict | None = None,
) -> str:
    """Rezultatul complet in format JSON (inclusiv resturile si costul taierii).

    `project` = datele introduse; daca exista, fisierul poate fi redeschis ca proiect.
    """
    metrics = compute_metrics(solution)
    leftover = summarize_leftover(solution, offcuts)
    data = {
        "algorithm": solution.algorithm_name,
        "kerf": opts["kerf"],
        "cut_price_per_m": opts["cut_price"],
        "stock": [
            {"label": b.label, "width": b.width, "height": b.height,
             "quantity": b.quantity or None, "cost_per_m2": b.cost_per_m2, "used": used}
            for b, used in boards_used_per_type(solution, stock)
        ],
        "metrics": {
            "utilization_percent": metrics.utilization_percent,
            "waste_percent": metrics.waste_percent,
            "boards_used": metrics.boards_used,
            "material_cost": metrics.total_cost,
            "cut_length_m": round(costs["cut_length_mm"] / 1000, 2),
            "cutting_cost": costs["cutting_cost"],
            "production_cost": costs["production_cost"],
            "reusable_m2": round(leftover.reusable_mm2 / 1_000_000, 3),
            "scrap_m2": round(leftover.scrap_mm2 / 1_000_000, 3),
        },
        "placements": placements_table(solution, pieces),
        "offcuts": [
            {"board": o.board_index + 1, "x": o.x, "y": o.y, "width": o.width, "height": o.height}
            for o in offcuts
        ],
        "unplaced": solution.unplaced,
    }
    if project:
        data["project"] = project
    return json.dumps(data, indent=2, ensure_ascii=False)


def cutting_lists(solution: Solution, pieces: list[Piece]) -> list[list[dict]]:
    """Lista de taiere pentru fiecare placa: piesele de pe ea, grupate.

    Piesele identice (acelasi id, aceeasi orientare) apar pe un singur rand,
    cu numarul de bucati. Ordinea e cea din tabelul de piese.
    """
    by_id = {p.id: p for p in pieces}
    order = {p.id: i for i, p in enumerate(pieces)}
    lists: list[dict[tuple, dict]] = [{} for _ in solution.sheets]
    for pl in solution.placements:
        pid = base_piece_id(pl.piece_id)
        piece = by_id.get(pid)
        key = (pid, pl.rotated)
        row = lists[pl.board_index].get(key)
        if row is None:
            row = lists[pl.board_index][key] = {
                "id": pid,
                "label": piece.label if piece else pid,
                # dimensiunile piesei asa cum au fost cerute (nu cele dupa rotire)
                "width": piece.width if piece else pl.width,
                "height": piece.height if piece else pl.height,
                "rotated": pl.rotated,
                "count": 0,
            }
        row["count"] += 1
    return [
        sorted(rows.values(), key=lambda r: (order.get(r["id"], len(order)), r["rotated"]))
        for rows in lists
    ]


def piece_labels(solution: Solution, pieces: list[Piece]) -> list[dict]:
    """Cate o eticheta pentru fiecare bucata taiata (de lipit pe piesa).

    Ordinea e cea in care omul le ia de pe masa: placa cu placa, de sus in jos,
    de la stanga la dreapta. „nr” din „of” = a cata bucata e din piesa respectiva (ex: 2 din 4).
    """
    by_id = {p.id: p for p in pieces}
    totals: dict[str, int] = {}
    for pl in solution.placements:
        pid = base_piece_id(pl.piece_id)
        totals[pid] = totals.get(pid, 0) + 1

    seen: dict[str, int] = {}
    labels = []
    for pl in sorted(solution.placements, key=lambda q: (q.board_index, q.y, q.x)):
        pid = base_piece_id(pl.piece_id)
        piece = by_id.get(pid)
        seen[pid] = seen.get(pid, 0) + 1
        labels.append({
            "id": pid,
            "name": piece.label if piece else pid,
            # dimensiunile cerute ale piesei (nu cele dupa rotire)
            "width": piece.width if piece else pl.width,
            "height": piece.height if piece else pl.height,
            "board": pl.board_index + 1,
            "rotated": pl.rotated,
            "nr": seen[pid],
            "of": totals[pid],
        })
    return labels


def group_unplaced(solution: Solution, pieces: list[Piece]) -> list[dict]:
    """Piesele neamplasate, grupate pe piesa originala: [{id, label, count}]."""
    counts: dict[str, int] = {}
    for uid in solution.unplaced:
        pid = base_piece_id(uid)
        counts[pid] = counts.get(pid, 0) + 1
    labels = {p.id: p.label for p in pieces}
    return [{"id": pid, "label": labels.get(pid, pid), "count": n} for pid, n in counts.items()]


def offcut_stock_rows(solution: Solution, offcuts: list[Offcut]) -> list[dict]:
    """Resturile, ca randuri pentru tabelul de placi (identice -> un rand cu mai multe bucati).

    Dimensiunile se rotunjesc in jos la mm intreg; costul e 0 (materialul e deja platit).
    """
    groups: dict[tuple, int] = {}
    for o in offcuts:
        source = solution.sheets[o.board_index]
        # Restul e din acelasi material ca placa din care provine
        label = source.label if source.label.startswith("Rest") else f"Rest {source.label}".strip()
        key = (label, math.floor(o.width), math.floor(o.height))
        groups[key] = groups.get(key, 0) + 1
    return [
        {"label": label, "width": str(w), "height": str(h), "quantity": str(n), "cost": "0"}
        for (label, w, h), n in groups.items()
    ]


def remove_used_boards(stock_rows: list[dict], used: list[int]) -> list[dict]:
    """Scade din stoc placile folosite. Randurile nelimitate raman; cele epuizate dispar."""
    remaining = []
    for row, n in zip(stock_rows, used):
        quantity = _to_number(row["quantity"] or "0") or 0
        if quantity <= 0:                 # stoc nelimitat
            remaining.append(row)
        elif quantity - n > 0:
            remaining.append({**row, "quantity": f"{quantity - n:g}"})
    return remaining


def production_costs(solution: Solution, per_board_cut_mm: list[float], cut_price: float) -> dict:
    """Costul materialului, al taierii si costul total de productie."""
    cut_mm = sum(per_board_cut_mm)
    material = compute_metrics(solution).total_cost
    cut_cost = cutting_cost(cut_mm, cut_price)
    return {
        "cut_length_mm": cut_mm,
        "material_cost": material,
        "cutting_cost": cut_cost,
        "production_cost": round(material + cut_cost, 2),
    }


def build_result(
    solution: Solution, stock: list[Board], pieces: list[Piece], opts: dict,
    project: dict | None = None,
) -> dict:
    """Tot ce afiseaza pagina pentru o optimizare (indicatori, planuri, resturi, costuri, exporturi)."""
    utils = per_board_utilization(solution)
    offcuts = find_offcuts(solution, opts["kerf"], opts["min_offcut"])
    per_board_cut = cut_lengths(solution, opts["kerf"])
    costs = production_costs(solution, per_board_cut, opts["cut_price"])
    pieces_per_board = [0] * solution.boards_used
    for p in solution.placements:
        pieces_per_board[p.board_index] += 1
    offcut_area = [0.0] * solution.boards_used
    for o in offcuts:
        offcut_area[o.board_index] += o.area_mm2
    cut_list = cutting_lists(solution, pieces)

    def boards():
        """Planurile, unul cate unul: pagina trimisa in flux afiseaza fiecare placa
        imediat ce e desenata (figura e transformata in PNG si inchisa inainte de urmatoarea)."""
        for i, image in enumerate(draw_pngs(iter_board_figures(solution, offcuts))):
            sheet = solution.sheets[i]
            yield {
                "number": i + 1,
                "name": sheet.label or "Placă",
                "size": f"{sheet.width:g} × {sheet.height:g} mm",
                "image": image,
                "utilization": utils[i],
                "pieces": pieces_per_board[i],
                "reusable_m2": offcut_area[i] / 1_000_000,
                "cut_m": per_board_cut[i] / 1000,
                "cut_list": cut_list[i],
            }

    stock_rows = offcut_stock_rows(solution, offcuts)
    csv_text = pd.DataFrame(placements_table(solution, pieces)).to_csv(index=False)
    return {
        "metrics": compute_metrics(solution),
        "costs": costs,
        "lower_bound": lower_bound(stock, pieces),
        "leftover": summarize_leftover(solution, offcuts),
        "offcuts": [
            {"board": o.board_index + 1, "x": o.x, "y": o.y, "width": o.width,
             "height": o.height, "area_m2": o.area_mm2 / 1_000_000}
            for o in offcuts
        ],
        "offcut_stock_rows": stock_rows,
        "offcut_stock_json": json.dumps(stock_rows),
        # cate placi s-au folosit din fiecare rand al tabelului de stoc (aceeasi ordine)
        "stock_used_json": json.dumps([used for _, used in boards_used_per_type(solution, stock)]),
        "unplaced": group_unplaced(solution, pieces),
        "labels": piece_labels(solution, pieces),
        "stock_usage": [
            {"name": b.label or "Placă", "size": f"{b.width:g} × {b.height:g}",
             "used": used, "available": b.quantity or "∞", "cost": used * b.cost}
            for b, used in boards_used_per_type(solution, stock)
        ],
        "boards": boards(),          # generator: se deseneaza abia cand pagina ajunge la planuri
        "csv_b64": text_to_base64(csv_text),
        "json_b64": text_to_base64(export_json(solution, stock, pieces, opts, offcuts, costs, project)),
        "kerf": opts["kerf"],
        "date": datetime.now().strftime("%d.%m.%Y %H:%M"),
    }


# Graficele din comparatie, in ordinea din pagina
COMPARISON_CHARTS = [
    plot_comparison_utilization,
    plot_comparison_material,
    plot_comparison_cost,
    plot_comparison_boards,
    plot_comparison_time,
]


def build_comparison(stock: list[Board], pieces: list[Piece], opts: dict) -> dict:
    """Ruleaza toti algoritmii si pregateste tabelul + graficele de comparatie."""
    results = run_benchmark(stock, pieces, opts["kerf"], solvers=list(ALGORITHMS.values()),
                            min_offcut_side=opts["min_offcut"], cut_price_per_m=opts["cut_price"])

    best = best_result(results)
    rows = []
    plans = []
    for key, r in zip(ALGORITHMS, results):
        m = r["metrics"]
        rows.append({
            "best": r is best,
            "over_min": boards_over_minimum(r),
            "key": key,
            "name": r["algorithm"],
            "utilization": m.utilization_percent,
            "reusable_m2": r["leftover"].reusable_mm2 / 1_000_000,
            "scrap_m2": r["leftover"].scrap_mm2 / 1_000_000,
            "boards": m.boards_used,
            "cut_m": r["cut_length_mm"] / 1000,
            "production_cost": r["production_cost"],
            "time_ms": m.elapsed_ms,
            "unplaced": m.unplaced_count,
            "errors": r["validation_errors"],
        })
        # Planurile acestui algoritm (imagini mai mici), pentru afisarea unul langa altul
        # Doar primele MAX_COMPARE_PLANS placi: la o comanda mare pagina ar avea sute de imagini
        utils = per_board_utilization(r["solution"])
        first_figures = itertools.islice(iter_board_figures(r["solution"], r["offcuts"]), MAX_COMPARE_PLANS)
        thumbnails = draw_pngs(first_figures, dpi=80)
        plans.append({
            "key": key,
            "name": r["algorithm"],
            "best": r is best,
            "total_boards": r["solution"].boards_used,
            "hidden_boards": max(0, r["solution"].boards_used - MAX_COMPARE_PLANS),
            # generator: imaginile se deseneaza abia cand pagina ajunge la ele
            "boards": ({"image": image, "utilization": utils[i]} for i, image in enumerate(thumbnails)),
        })

    return {
        "rows": rows,
        "plans": plans,
        # cate imagini se deseneaza in total (pentru contorul „Se deseneaza... 3 / 29”)
        "draw_total": sum(min(p["total_boards"], MAX_COMPARE_PLANS) for p in plans) + len(COMPARISON_CHARTS),
        "lower_bound": results[0]["lower_bound"],
        # generator: fiecare grafic se deseneaza abia cand pagina ajunge la el
        "charts": draw_pngs(plot(results) for plot in COMPARISON_CHARTS),
        "all_valid": all(not r["errors"] for r in rows),
    }


def figure_to_svg(fig: Figure) -> str:
    """Figura ca SVG (text), pentru a fi pusa direct in pagina; apoi elibereaza memoria."""
    buf = io.StringIO()
    fig.savefig(buf, format="svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    svg = buf.getvalue()
    return svg[svg.index("<svg"):]     # fara antetul XML (nu e permis in mijlocul paginii)


def step_text(step: Step, solution: Solution, labels: dict[str, str]) -> str:
    """Ce se intampla la un pas, in cuvinte (afisat sub animatie)."""
    pid = base_piece_id(step.piece_id)
    p = step.placement
    if p is None:
        return f"{pid} · {labels.get(pid, pid)}: nu încape pe nicio placă rămasă în stoc → neamplasată."
    sheet = solution.sheets[p.board_index]
    text = (f"{pid} · {labels.get(pid, pid)} ({p.width:g}×{p.height:g}{', rotită' if p.rotated else ''}) "
            f"→ placa #{p.board_index + 1}, poziția ({p.x:g}, {p.y:g}).")
    if step.new_board:
        if p.board_index == 0:
            text += f" Prima placă: {sheet.display_name()}."
        else:
            text += f" Nu încape pe plăcile începute → se deschide placa #{p.board_index + 1} ({sheet.display_name()})."
    return text


def build_animation(key: str, stock: list[Board], pieces: list[Piece], opts: dict) -> dict:
    """Datele pentru animatia „pas cu pas”: cate un SVG pe placa + descrierea fiecarui pas.

    Fiecare placa se deseneaza O SINGURA DATA, cu toate piesele (matplotlib, SVG);
    fiecare piesa primeste id-ul pasului ei („step-<n>”), iar app.js doar ascunde
    piesele cu pasul mai mare decat pasul curent.
    """
    solver = ALGORITHMS[key]
    solution = solver.solve(stock, pieces, opts["kerf"])
    steps = solution_steps(solver, pieces, solution)
    step_of = {s.piece_id: s.number for s in steps}
    labels = {p.id: p.label for p in pieces}
    utils = per_board_utilization(solution)

    boards = []
    for idx, sheet in enumerate(solution.sheets):
        on_board = [p for p in solution.placements if p.board_index == idx]
        gids = [f"step-{step_of[p.piece_id]}" for p in on_board]
        with PLOT_LOCK:
            svg = figure_to_svg(plot_board(sheet, on_board, idx, utils[idx], gids=gids))
        boards.append({"number": idx + 1, "svg": svg})

    sizes = {p.id: f"{p.width:g}×{p.height:g}" for p in pieces}
    return {
        "key": key,
        "sort": ALGORITHM_STEPS[key][0],
        "rule": ALGORITHM_STEPS[key][1],
        "boards": boards,
        "boards_used": solution.boards_used,
        "unplaced": len(solution.unplaced),
        "steps": [
            {
                "number": s.number,
                "id": base_piece_id(s.piece_id),
                "size": sizes.get(base_piece_id(s.piece_id), ""),
                "board": s.placement.board_index + 1 if s.placement else None,
                "unplaced": s.placement is None,
                "text": step_text(s, solution, labels),
            }
            for s in steps
        ],
    }


def describe_stock(boards) -> str:
    """Textul care descrie stocul unui set de date, ex: „Rest 1200×800 (2 buc.), PAL 2800×2070 (nelimitat)”."""
    parts = []
    for b in as_board_list(boards):
        amount = f"{b.quantity} buc." if b.quantity > 0 else "nelimitat"
        parts.append(f"{b.label or 'Placă'} {b.width:g}×{b.height:g} ({amount})")
    return ", ".join(parts)


def build_benchmark(seed_offset: int = 0) -> dict:
    """Ruleaza toti algoritmii pe toate seturile de test si pregateste pagina de benchmark.

    `seed_offset` schimba datele (seed = seed-ul setului + offset), ca sa se vada
    ca rezultatele se pastreaza si pe alte date aleatoare, tot reproductibile.
    """
    solvers = list(ALGORITHMS.values())
    sets = []
    for cfg in BENCHMARK_CONFIGS:
        args = dict(cfg["pieces_args"], seed=cfg["pieces_args"]["seed"] + seed_offset)
        pieces = generate_test_pieces(**args)
        results = run_benchmark(cfg["board"], pieces, cfg["kerf"], solvers=solvers)
        best = best_result(results)
        sets.append({
            "name": cfg["name"],
            "description": (
                f"{args['n']} tipuri de piese ({sum(p.quantity for p in pieces)} bucăți), "
                f"laturi {args['min_size']}–{args['max_size']} mm, kerf {cfg['kerf']:g} mm, seed {args['seed']}"
            ),
            "stock": describe_stock(cfg["board"]),
            "lower_bound": results[0]["lower_bound"],
            "results": results,
            "rows": [
                {
                    "name": r["algorithm"],
                    "best": r is best,
                    "utilization": r["metrics"].utilization_percent,
                    "boards": r["metrics"].boards_used,
                    "over_min": boards_over_minimum(r),
                    "reusable_m2": r["leftover"].reusable_mm2 / 1_000_000,
                    "scrap_m2": r["leftover"].scrap_mm2 / 1_000_000,
                    "cut_m": r["cut_length_mm"] / 1000,
                    "production_cost": r["production_cost"],
                    "time_ms": r["metrics"].elapsed_ms,
                    "unplaced": r["metrics"].unplaced_count,
                    "errors": r["validation_errors"],
                }
                for r in results
            ],
            "chart": figure_to_base64(plot_comparison_material(results)),
        })

    # Rezumat pe algoritm, peste toate seturile
    summary = []
    for a, solver in enumerate(solvers):
        rows = [s["rows"][a] for s in sets]
        summary.append({
            "name": solver.name,
            "wins": sum(1 for r in rows if r["best"]),
            "optimal_sets": sum(1 for r in rows if r["over_min"] == 0),
            "boards": sum(r["boards"] for r in rows),
            "avg_utilization": sum(r["utilization"] for r in rows) / len(rows),
            "scrap_m2": sum(r["scrap_m2"] for r in rows),
            "cut_m": sum(r["cut_m"] for r in rows),
            "production_cost": sum(r["production_cost"] for r in rows),
            "time_ms": sum(r["time_ms"] for r in rows),
            "errors": sum(len(r["errors"]) for r in rows),
        })
    min_boards_total = sum(s["lower_bound"].min_boards or 0 for s in sets)

    chart = plot_benchmark_summary([s["name"] for s in sets], [s["results"] for s in sets])
    for s in sets:
        del s["results"]   # nu mai e nevoie de obiectele complete in pagina
    return {
        "sets": sets,
        "summary": summary,
        "min_boards_total": min_boards_total,
        "summary_chart": figure_to_base64(chart),
        "seed_offset": seed_offset,
    }


def render_page(request: Request, settings: dict, stock_rows: list[dict],
                piece_rows: list[dict], **extra) -> StreamingResponse:
    """Genereaza pagina HTML din sablonul index.html si o trimite in flux.

    Jinja produce pagina pe bucati, in ordine; browserul afiseaza fiecare bucata
    cum ajunge. Planurile (generatoare) se deseneaza abia cand sablonul ajunge la ele,
    deci partea de sus a rezultatului se vede imediat.
    """
    context = {
        "request": request,       # necesar pentru url_for() din sablon
        "settings": settings,
        "stock_rows": stock_rows,
        "rows": piece_rows,
        "algorithms": ALGORITHM_INFO,
        "errors": [],
        "field_errors": {},
        "messages": [],
        "result": None,
        "comparison": None,
        "animation": None,
        "examples": EXAMPLES,
    }
    context.update(extra)
    stream = templates.get_template("index.html").stream(context)
    stream.enable_buffering(20)   # trimitem bucati de cateva randuri, nu fiecare text mic separat
    # Un generator obisnuit (nu async) e parcurs de Starlette intr-un fir separat,
    # deci desenul nu blocheaza serverul pentru alte cereri.
    return StreamingResponse(stream, media_type="text/html; charset=utf-8")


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


@app.get("/benchmark", response_class=HTMLResponse)
def benchmark_page(request: Request, seed: str = "0"):
    """Pagina de benchmark: toti algoritmii pe seturi de date reproductibile."""
    offset = _to_number(seed)
    errors = []
    if offset is None or offset < 0 or offset != int(offset) or offset > 10_000:
        errors.append("Varianta de date trebuie sa fie un numar intreg intre 0 si 10000.")
        offset = 0
    with PLOT_LOCK:   # deseneaza cu pyplot, la fel ca paginile trimise in flux
        bench = build_benchmark(int(offset))
    return templates.TemplateResponse(request, "benchmark.html", {"bench": bench, "errors": errors})


@app.post("/", response_class=HTMLResponse)
async def submit(request: Request):
    """Trateaza orice buton apasat in formular (vezi docstring-ul modulului)."""
    # Starlette accepta implicit doar 1000 de campuri (~165 de randuri de piese); marim limita
    form = await request.form(max_fields=MAX_FORM_FIELDS)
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

    # --- Exemple gata facute: inlocuim stocul si piesele ---
    if action.startswith("example:"):
        example = EXAMPLES.get(action.split(":", 1)[1])
        if example is None:
            return page(errors=["Exemplu necunoscut."])
        stock_rows = [dict(r) for r in example["stock"]]
        piece_rows = [dict(r) for r in example["pieces"]]
        return page(messages=[f"Exemplul „{example['name']}” a fost incarcat: {example['description']}."])

    # --- Salvare proiect: descarcam datele introduse, pagina ramane cum e ---
    if action == "save_project":
        content = json.dumps(project_data(settings, stock_rows, piece_rows), indent=2, ensure_ascii=False)
        return Response(
            content=content, media_type="application/json",
            headers={"Content-Disposition": 'attachment; filename="proiect_cutoptim.json"'},
        )

    # --- Deschidere proiect salvat ---
    if action == "load_project":
        upload = form.get("project_file")
        if upload is None or not getattr(upload, "filename", ""):
            return page(errors=["Alege un fisier de proiect (.json)."])
        try:
            settings, stock_rows, piece_rows = parse_project(await upload.read())
        except ValueError as e:
            return page(errors=[f"Proiectul nu a putut fi deschis: {e}."])
        return page(messages=[
            f"Proiect deschis: {len(stock_rows)} tipuri de placi, {len(piece_rows)} tipuri de piese."
        ])

    # --- Stocul dupa taiere: scadem placile folosite, adaugam resturile la INCEPUT ---
    if action == "add_offcuts":
        try:
            new_rows = json.loads(str(form.get("offcut_stock_json", "[]")))
            used = json.loads(str(form.get("stock_used_json", "[]")))
        except ValueError:
            new_rows, used = [], []
        if not new_rows:
            return page(errors=["Nu exista resturi de adaugat."])

        messages = []
        if len(used) == len(stock_rows):
            stock_rows = remove_used_boards(stock_rows, used)
            messages.append("Placile taiate au fost scazute din stoc (cele cu numar limitat de bucati).")
        else:
            messages.append("Tabelul de placi a fost modificat dupa optimizare, asa ca stocul nu a fost scazut.")
        stock_rows[:0] = new_rows
        count = sum(int(r["quantity"]) for r in new_rows)
        messages.insert(0, f"{count} resturi adaugate in stoc, la inceputul listei, ca sa fie folosite primele.")
        return page(messages=messages)

    # --- "Vezi planul" / "Pas cu pas" pentru un anumit algoritm: optimize:<algo>, animate:<algo> ---
    for name in ("optimize", "animate"):
        if action.startswith(name + ":"):
            settings["algorithm"] = action.split(":", 1)[1]
            action = name

    # --- Pentru restul actiunilor avem nevoie de date valide ---
    errors: list[str] = []
    field_errors: dict[str, str] = {}   # celulele gresite, marcate cu rosu in pagina
    stock = build_stock(stock_rows, errors, field_errors)
    pieces = build_pieces(piece_rows, errors, field_errors)
    opts = read_options(settings, errors, field_errors)
    if errors:
        return page(errors=errors, field_errors=field_errors)

    if action == "compare":
        return page(comparison=build_comparison(stock, pieces, opts))

    if action == "animate":
        total = sum(p.quantity for p in pieces)
        if total > MAX_ANIMATION_STEPS:
            return page(errors=[
                f"Animatia pas cu pas merge pana la {MAX_ANIMATION_STEPS} de piese (acum sunt {total}). "
                "Incearca un exemplu mai mic, de pilda „Bucatarie” sau „Dulap”."
            ])
        return page(animation=build_animation(settings["algorithm"], stock, pieces, opts))

    solution = ALGORITHMS[settings["algorithm"]].solve(stock, pieces, opts["kerf"])
    project = project_data(settings, stock_rows, piece_rows)
    return page(result=build_result(solution, stock, pieces, opts, project))
