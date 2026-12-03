"""
Benchmark — rulează toți algoritmii pe aceleași seturi de date
și compară rezultatele.

Seturile de date sunt reproductibile (seed fix).
Validarea rulează pe fiecare soluție generată.
"""

from __future__ import annotations

import random

import pandas as pd

from .models import Board, Piece, Solution
from .metrics import compute_metrics, Metrics
from .validation import validate_solution
from .offcuts import DEFAULT_MIN_SIDE, find_offcuts, summarize_leftover
from .bounds import lower_bound
from .cuts import DEFAULT_CUT_PRICE_PER_M, cut_lengths, cutting_cost
from .algorithms.nfdh import NFDHSolver
from .algorithms.ffdh import FFDHSolver
from .algorithms.guillotine import GuillotineSolver
from .algorithms.maxrects import MaxRectsSolver


# Toți algoritmii disponibili
ALL_SOLVERS = [NFDHSolver(), FFDHSolver(), GuillotineSolver(), MaxRectsSolver()]


def generate_test_pieces(
    n: int,
    min_size: int = 100,
    max_size: int = 800,
    seed: int = 42,
) -> list[Piece]:
    """Generează un set de piese aleatorii reproductibil.

    Args:
        n: câte piese diferite.
        min_size: dimensiunea minimă (mm).
        max_size: dimensiunea maximă (mm).
        seed: seed pentru reproducibilitate.

    Returns:
        Lista de piese generate.
    """
    rng = random.Random(seed)
    pieces = []
    for i in range(n):
        w = rng.randint(min_size, max_size)
        h = rng.randint(min_size, max_size)
        qty = rng.randint(1, 3)
        pieces.append(Piece(
            id=f"P{i+1}",
            width=w,
            height=h,
            quantity=qty,
            can_rotate=True,
            label=f"Piesă {i+1}",
        ))
    return pieces


def run_benchmark(
    boards: Board | list[Board],
    pieces: list[Piece],
    kerf: float = 0.0,
    solvers: list | None = None,
    min_offcut_side: float = DEFAULT_MIN_SIDE,
    cut_price_per_m: float = DEFAULT_CUT_PRICE_PER_M,
) -> list[dict]:
    """Rulează toți algoritmii pe aceleași date și returnează rezultatele.

    Args:
        boards: placa sau lista tipurilor de plăci din stoc.
        pieces: piesele de decupat.
        kerf: lățimea tăieturii (mm).
        solvers: lista de solvere (implicit: toate).
        min_offcut_side: latura minimă (mm) a unui rest reutilizabil.
        cut_price_per_m: prețul tăierii pe metru.

    Returns:
        Listă de dict-uri cu cheile:
          - algorithm: numele algoritmului
          - solution: obiectul Solution
          - metrics: obiectul Metrics
          - validation_errors: lista de erori de validare
          - offcuts: resturile reutilizabile (listă de Offcut)
          - leftover: LeftoverSummary (rest reutilizabil / deșeu real)
          - lower_bound: LowerBound (minimul teoretic, același pentru toți algoritmii)
          - cut_length_mm: lungimea totală de tăiere (mm)
          - cutting_cost: costul tăierii
          - production_cost: costul materialului + costul tăierii
    """
    if solvers is None:
        solvers = ALL_SOLVERS

    bound = lower_bound(boards, pieces)
    results = []
    for solver in solvers:
        solution = solver.solve(boards, pieces, kerf)
        metrics = compute_metrics(solution)
        errors = validate_solution(solution, boards, pieces, kerf)
        offcuts = find_offcuts(solution, kerf, min_offcut_side)
        cut_mm = sum(cut_lengths(solution, kerf))
        cut_cost = cutting_cost(cut_mm, cut_price_per_m)

        results.append({
            "algorithm": solver.name,
            "solution": solution,
            "metrics": metrics,
            "validation_errors": errors,
            "offcuts": offcuts,
            "leftover": summarize_leftover(solution, offcuts),
            "lower_bound": bound,
            "cut_length_mm": cut_mm,
            "cutting_cost": cut_cost,
            "production_cost": round(metrics.total_cost + cut_cost, 2),
        })

    return results


def boards_over_minimum(result: dict) -> int | None:
    """Câte plăci a folosit algoritmul peste minimul teoretic (0 = sigur optim ca nr. de plăci)."""
    min_boards = result["lower_bound"].min_boards
    if min_boards is None:
        return None
    return result["metrics"].boards_used - min_boards


def rank_key(result: dict) -> tuple:
    """Criteriul pentru „cel mai bun" algoritm (mai mic = mai bun).

    1. cele mai puține piese neplasate;
    2. costul de producție cel mai mic (material + tăiere);
    3. cele mai puține plăci;
    4. cel mai puțin deșeu real (adică mai mult material refolosibil).
    """
    m = result["metrics"]
    return (m.unplaced_count, result["production_cost"], m.boards_used,
            round(result["leftover"].scrap_mm2))


def best_result(results: list[dict]) -> dict:
    """Rezultatul cel mai bun după `rank_key` (la egalitate, primul din listă)."""
    return min(results, key=rank_key)


def benchmark_to_dataframe(results: list[dict]) -> pd.DataFrame:
    """Transformă rezultatele benchmark-ului într-un DataFrame.

    Args:
        results: lista de rezultate din run_benchmark.

    Returns:
        Un DataFrame cu o linie per algoritm.
    """
    rows = []
    for r in results:
        m: Metrics = r["metrics"]
        rows.append({
            "Algoritm": r["algorithm"],
            "Utilizare (%)": m.utilization_percent,
            "Deșeu (%)": m.waste_percent,
            "Deșeu (m²)": round(m.waste_area_mm2 / 1_000_000, 2),
            "Rest reutilizabil (m²)": round(r["leftover"].reusable_mm2 / 1_000_000, 2),
            "Deșeu real (m²)": round(r["leftover"].scrap_mm2 / 1_000_000, 2),
            "Plăci folosite": m.boards_used,
            "Minim teoretic": r["lower_bound"].min_boards,
            "Cost material": m.total_cost,
            "Tăiere (m)": round(r["cut_length_mm"] / 1000, 2),
            "Cost tăiere": r["cutting_cost"],
            "Cost producție": r["production_cost"],
            "Timp (ms)": m.elapsed_ms,
            "Piese neplasate": m.unplaced_count,
            "Erori validare": len(r["validation_errors"]),
        })
    return pd.DataFrame(rows)


# ---- Seturi de date predefinite ----
BENCHMARK_CONFIGS = [
    {
        "name": "Puține piese mari",
        "board": Board(width=2800, height=2070, cost_per_m2=15.0),
        "pieces_args": {"n": 5, "min_size": 500, "max_size": 1200, "seed": 1},
        "kerf": 4.0,
    },
    {
        "name": "Multe piese mici",
        "board": Board(width=2800, height=2070, cost_per_m2=15.0),
        "pieces_args": {"n": 20, "min_size": 100, "max_size": 400, "seed": 2},
        "kerf": 4.0,
    },
    {
        "name": "Mix realist",
        "board": Board(width=2800, height=2070, cost_per_m2=15.0),
        "pieces_args": {"n": 10, "min_size": 200, "max_size": 800, "seed": 3},
        "kerf": 3.5,
    },
    {
        "name": "Stoc mixt (plăci de mărimi diferite)",
        "board": [
            Board(width=1200, height=800, quantity=2, cost_per_m2=10.0, label="Rest"),
            Board(width=2800, height=2070, quantity=0, cost_per_m2=15.0, label="PAL"),
        ],
        "pieces_args": {"n": 12, "min_size": 150, "max_size": 700, "seed": 4},
        "kerf": 4.0,
    },
    {
        "name": "Comandă mare (piese mici și medii)",
        "board": Board(width=2800, height=2070, cost_per_m2=15.0),
        "pieces_args": {"n": 60, "min_size": 100, "max_size": 900, "seed": 5},
        "kerf": 4.0,
    },
    {
        "name": "Multe piese mari",
        "board": Board(width=2800, height=2070, cost_per_m2=15.0),
        "pieces_args": {"n": 40, "min_size": 300, "max_size": 1400, "seed": 6},
        "kerf": 4.0,
    },
]
