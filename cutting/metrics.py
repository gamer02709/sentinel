"""
Indicatori (metrici) pentru evaluarea unei soluții de tăiere.

Fiecare funcție primește o soluție și lista de plăci, și returnează
un dicționar cu indicatorii calculați.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Board, Placement, Solution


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


def compute_metrics(solution: Solution, board: Board) -> Metrics:
    """Calculează indicatorii pentru o soluție dată.

    Args:
        solution: soluția generată de un algoritm.
        board: placa (toate plăcile sunt considerate identice).

    Returns:
        Un obiect Metrics cu toți indicatorii.
    """
    boards_used = solution.boards_used
    total_board_area = boards_used * board.width * board.height  # mm²

    # Suprafața totală a pieselor plasate
    total_piece_area = sum(p.width * p.height for p in solution.placements)

    # Calcul procente
    if total_board_area > 0:
        utilization = (total_piece_area / total_board_area) * 100
    else:
        utilization = 0.0

    waste_area = total_board_area - total_piece_area
    waste_percent = 100.0 - utilization

    # Costul total
    total_cost = boards_used * (board.width * board.height / 1_000_000) * board.cost_per_m2

    return Metrics(
        utilization_percent=round(utilization, 2),
        waste_percent=round(waste_percent, 2),
        waste_area_mm2=round(waste_area, 2),
        total_piece_area_mm2=round(total_piece_area, 2),
        total_board_area_mm2=round(total_board_area, 2),
        boards_used=boards_used,
        total_cost=round(total_cost, 2),
        elapsed_ms=round(solution.elapsed_ms, 2),
        unplaced_count=len(solution.unplaced),
    )


def per_board_utilization(
    solution: Solution, board: Board
) -> list[float]:
    """Returnează procentul de utilizare per fiecare placă folosită.

    Args:
        solution: soluția generată de un algoritm.
        board: placa (toate plăcile sunt considerate identice).

    Returns:
        O listă cu utilizarea (%) a fiecărei plăci.
    """
    board_area = board.width * board.height
    if board_area == 0:
        return []

    # Grupăm piesele pe plăci
    board_piece_areas: dict[int, float] = {}
    for p in solution.placements:
        board_piece_areas[p.board_index] = (
            board_piece_areas.get(p.board_index, 0.0) + p.width * p.height
        )

    result = []
    for idx in range(solution.boards_used):
        piece_area = board_piece_areas.get(idx, 0.0)
        result.append(round((piece_area / board_area) * 100, 2))

    return result
