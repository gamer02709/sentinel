"""
Limita inferioară teoretică — „mai bine de atât nu se poate".

Ideea: oricum am așeza piesele, plăcile folosite trebuie să aibă împreună
cel puțin aria tuturor pieselor. De aici rezultă:

- numărul minim de plăci: luăm plăcile din stoc de la cea mai MARE la cea
  mai mică (așa acoperim aria cu cât mai puține plăci) până când aria lor
  totală ajunge la aria pieselor;
- costul minim: luăm materialul de la cel mai IEFTIN tip de placă (cost/m²)
  și plătim exact aria pieselor, ca și cum n-ar rămâne niciun rest.

Nicio soluție nu poate folosi mai puține plăci sau costa mai puțin, deci
diferența „plăci folosite - minim teoretic" arată cât de departe e un
algoritm de optim (în cel mai rău caz). Limita poate fi sub optimul real,
pentru că ignoră forma pieselor și kerf-ul.

Se iau în calcul doar piesele care încap pe cel puțin un tip de placă
(celelalte nu pot fi amplasate de niciun algoritm).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from .algorithms.base import fits_on_empty_board
from .models import Board, Piece, as_board_list


@dataclass
class LowerBound:
    """Limitele inferioare pentru o problemă (plăci din stoc + piese)."""

    piece_area_mm2: float      # aria pieselor care încap pe cel puțin o placă
    min_boards: int | None     # numărul minim de plăci (None = stocul nu ajunge)
    min_cost: float | None     # costul minim (None = stocul nu ajunge)


def lower_bound(boards: Board | list[Board], pieces: list[Piece]) -> LowerBound:
    """Calculează numărul minim de plăci și costul minim (limite teoretice)."""
    stock = as_board_list(boards)
    area = sum(
        p.width * p.height * p.quantity
        for p in pieces
        if any(fits_on_empty_board(p, b) for b in stock)
    )
    return LowerBound(
        piece_area_mm2=area,
        min_boards=_min_boards(stock, area),
        min_cost=_min_cost(stock, area),
    )


def _min_boards(stock: list[Board], area: float) -> int | None:
    """Câte plăci trebuie cel puțin, luând întâi plăcile cele mai mari."""
    remaining = area
    count = 0
    for board in sorted(stock, key=lambda b: b.width * b.height, reverse=True):
        if remaining <= 0:
            break
        board_area = board.width * board.height
        needed = math.ceil(remaining / board_area)
        take = needed if board.quantity <= 0 else min(board.quantity, needed)
        count += take
        remaining -= take * board_area
    return count if remaining <= 0 else None


def _min_cost(stock: list[Board], area: float) -> float | None:
    """Costul minim: aria pieselor plătită la cel mai mic preț/m² disponibil."""
    remaining = area
    cost = 0.0
    for board in sorted(stock, key=lambda b: b.cost_per_m2):
        if remaining <= 0:
            break
        available = math.inf if board.quantity <= 0 else board.quantity * board.width * board.height
        used = min(remaining, available)
        cost += used / 1_000_000 * board.cost_per_m2
        remaining -= used
    return round(cost, 2) if remaining <= 0 else None
