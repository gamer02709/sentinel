"""
Lungimea de tăiere și costul tăierii.

Cum estimăm câți metri trebuie tăiați pe o placă:
1. Fiecare latură a unei piese trebuie tăiată, CU EXCEPȚIA laturilor care
   stau chiar pe marginea plăcii (acolo placa e deja tăiată din fabrică).
2. Dacă două piese stau una lângă alta (la distanța unui kerf sau mai puțin),
   o singură tăietură le desparte pe amândouă, deci porțiunea comună a celor
   două laturi se numără o singură dată.

Costul tăierii = lungimea de tăiere (m) × prețul pe metru.
Costul de producție = costul materialului (plăcile) + costul tăierii.

Este o estimare: un fierăstrău de panouri taie uneori și prin zona de deșeu
(tăietura merge de la o margine la alta), deci lungimea reală poate fi
puțin mai mare. Dar estimarea e aceeași pentru toți algoritmii, deci
comparația dintre ei rămâne corectă.
"""

from __future__ import annotations

from .geometry import EPS
from .models import Board, Placement, Solution

DEFAULT_CUT_PRICE_PER_M = 2.0   # preț implicit pe metru de tăiere


def cut_length_on_board(board: Board, placements: list[Placement], kerf: float = 0.0) -> float:
    """Lungimea de tăiere (mm) pentru piesele de pe o singură placă."""
    total = 0.0

    # Pasul 1: laturile pieselor care nu sunt pe marginea plăcii
    for p in placements:
        if p.x > EPS:                                  # latura din stânga
            total += p.height
        if p.x + p.width < board.width - EPS:          # latura din dreapta
            total += p.height
        if p.y > EPS:                                  # latura de sus
            total += p.width
        if p.y + p.height < board.height - EPS:        # latura de jos
            total += p.width

    # Pasul 2: o tăietură comună pentru piesele lipite → scădem porțiunea numărată de două ori
    for a in placements:
        for b in placements:
            if a is b:
                continue
            # b este imediat la DREAPTA lui a
            gap_x = b.x - (a.x + a.width)
            if -EPS <= gap_x <= kerf + EPS:
                total -= _overlap(a.y, a.y + a.height, b.y, b.y + b.height)
            # b este imediat SUB a
            gap_y = b.y - (a.y + a.height)
            if -EPS <= gap_y <= kerf + EPS:
                total -= _overlap(a.x, a.x + a.width, b.x, b.x + b.width)

    return total


def _overlap(start1: float, end1: float, start2: float, end2: float) -> float:
    """Lungimea porțiunii comune a două intervale (0 dacă nu se suprapun)."""
    return max(0.0, min(end1, end2) - max(start1, start2))


def cut_lengths(solution: Solution, kerf: float = 0.0) -> list[float]:
    """Lungimea de tăiere (mm) pentru fiecare placă folosită, în ordine."""
    by_board: dict[int, list[Placement]] = {}
    for p in solution.placements:
        by_board.setdefault(p.board_index, []).append(p)
    return [
        cut_length_on_board(board, by_board.get(idx, []), kerf)
        for idx, board in enumerate(solution.sheets)
    ]


def cutting_cost(cut_length_mm: float, price_per_m: float) -> float:
    """Costul tăierii: metri de tăiere × preț pe metru."""
    return round(cut_length_mm / 1000 * price_per_m, 2)
