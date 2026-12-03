"""
Pașii unui algoritm — pentru animația „pas cu pas” din pagină.

Toți algoritmii lucrează la fel (vezi `BaseSolver.solve`):
1. expandează piesele (o piesă cu cantitatea 3 devine 3 piese);
2. le sortează după criteriul algoritmului (`sort_key`);
3. le iau pe rând și le pun pe o placă începută sau pe una nouă din stoc;
   dacă nu încap nicăieri, rămân neamplasate.

Algoritmul adaugă amplasările în `Solution.placements` exact în ordinea în care
le face, deci putem reface pașii fără să modificăm algoritmii: refacem ordinea
de la pașii 1–2 și căutăm, pentru fiecare piesă, unde a ajuns.
"""

from __future__ import annotations

from dataclasses import dataclass

from .algorithms.base import BaseSolver
from .models import Piece, Placement, Solution


@dataclass
class Step:
    """Un pas al algoritmului: o piesă, luată în ordinea după sortare."""

    number: int                   # 1, 2, 3, ...
    piece_id: str                 # id-ul piesei expandate, ex: "P1_0"
    placement: Placement | None   # unde a fost pusă (None = nu a încăput)
    new_board: bool               # True dacă pentru ea s-a deschis o placă nouă


def solution_steps(solver: BaseSolver, pieces: list[Piece], solution: Solution) -> list[Step]:
    """Pașii prin care `solver` a ajuns la `solution` (aceleași piese ca la rezolvare)."""
    # Pașii 1 și 2, exact ca în algoritm
    order = solver._expand_pieces(pieces)
    order.sort(key=solver.sort_key, reverse=True)

    placed = {p.piece_id: p for p in solution.placements}
    steps: list[Step] = []
    boards_seen: set[int] = set()
    for number, piece in enumerate(order, start=1):
        placement = placed.get(piece.id)
        new_board = placement is not None and placement.board_index not in boards_seen
        if placement is not None:
            boards_seen.add(placement.board_index)
        steps.append(Step(number, piece.id, placement, new_board))
    return steps
