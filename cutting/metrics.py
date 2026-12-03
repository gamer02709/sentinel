"""
Indicatori (metrici) pentru evaluarea unei soluții de tăiere.

Fiecare funcție primește o soluție și lista de plăci, și returnează
un dicționar cu indicatorii calculați.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Board, Solution, as_board_list


@dataclass
class Metrics:
    """Indicatorii calculați pentru o soluție."""

    utilization_percent: float    # procentul de suprafață acoperit de piese
    waste_percent: float          # procentul de suprafață nefolosită
    waste_area_mm2: float         # suprafața neutilizată (mm²)
    total_piece_area_mm2: float   # suprafața totală a pieselor plasate (mm²)
    total_board_area_mm2: float   # suprafața totală a plăcilor utilizate (mm²)
    boards_used: int              # câte plăci au fost utilizate
    total_cost: float             # costul total al plăcilor utilizate
    elapsed_ms: float             # timpul de execuție (ms)
    unplaced_count: int           # câte piese nu au putut fi amplasate


def compute_metrics(solution: Solution) -> Metrics:
    """Calculează indicatorii pentru o soluție dată.

    Plăcile folosite pot fi de tipuri diferite, de aceea suprafața și costul
    se adună placă cu placă (din `solution.sheets`).
    """
    total_board_area = sum(b.width * b.height for b in solution.sheets)  # mm²
    total_piece_area = sum(p.width * p.height for p in solution.placements)

    # Calcul procente
    if total_board_area > 0:
        utilization = (total_piece_area / total_board_area) * 100
    else:
        utilization = 0.0

    waste_area = total_board_area - total_piece_area
    waste_percent = 100.0 - utilization if total_board_area > 0 else 0.0

    # Costul total = suma costurilor plăcilor folosite
    total_cost = sum(b.cost for b in solution.sheets)

    return Metrics(
        utilization_percent=round(utilization, 2),
        waste_percent=round(waste_percent, 2),
        waste_area_mm2=round(waste_area, 2),
        total_piece_area_mm2=round(total_piece_area, 2),
        total_board_area_mm2=round(total_board_area, 2),
        boards_used=solution.boards_used,
        total_cost=round(total_cost, 2),
        elapsed_ms=round(solution.elapsed_ms, 2),
        unplaced_count=len(solution.unplaced),
    )


def per_board_utilization(solution: Solution) -> list[float]:
    """Returnează procentul de utilizare al fiecărei plăci folosite (în ordine)."""
    piece_area = [0.0] * solution.boards_used
    for p in solution.placements:
        piece_area[p.board_index] += p.width * p.height

    return [
        round(area / (board.width * board.height) * 100, 2)
        for area, board in zip(piece_area, solution.sheets)
    ]


def boards_used_per_type(
    solution: Solution, boards: Board | list[Board],
) -> list[tuple[Board, int]]:
    """Câte plăci s-au folosit din fiecare tip din stoc: [(placă, bucăți), ...]."""
    return [
        (board, sum(1 for sheet in solution.sheets if sheet is board))
        for board in as_board_list(boards)
    ]
