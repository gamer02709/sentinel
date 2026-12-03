"""
Teste pentru modulul de metrici.
"""

import pytest

from cutting.models import Board, Placement, Solution
from cutting.metrics import compute_metrics, per_board_utilization, boards_used_per_type


def test_compute_metrics_full_utilization():
    """Placă complet utilizată → 100%."""
    board = Board(width=100, height=100)
    sol = Solution(
        placements=[
            Placement(piece_id="A", board_index=0, x=0, y=0, width=100, height=100),
        ],
        unplaced=[],
        sheets=[board],
    )
    m = compute_metrics(sol)
    assert m.utilization_percent == 100.0
    assert m.waste_percent == 0.0
    assert m.waste_area_mm2 == 0.0


def test_compute_metrics_half_utilization():
    """Piesa ocupă jumătate din placă → 50%."""
    board = Board(width=100, height=100)
    sol = Solution(
        placements=[
            Placement(piece_id="A", board_index=0, x=0, y=0, width=50, height=100),
        ],
        unplaced=[],
        sheets=[board],
    )
    m = compute_metrics(sol)
    assert m.utilization_percent == 50.0
    assert m.waste_percent == 50.0


def test_compute_metrics_cost():
    """Verifică calculul costului."""
    board = Board(width=1000, height=1000, cost_per_m2=10.0)  # 1m², cost 10€
    sol = Solution(
        placements=[
            Placement(piece_id="A", board_index=0, x=0, y=0, width=500, height=500),
        ],
        unplaced=[],
        sheets=[board],
    )
    m = compute_metrics(sol)
    assert m.total_cost == 10.0  # 1 placă × 1m² × 10€/m²


def test_per_board_utilization():
    """Utilizare per placă."""
    board = Board(width=100, height=100)
    sol = Solution(
        placements=[
            Placement(piece_id="A", board_index=0, x=0, y=0, width=100, height=100),
            Placement(piece_id="B", board_index=1, x=0, y=0, width=50, height=50),
        ],
        unplaced=[],
        sheets=[board, board],
    )
    utils = per_board_utilization(sol)
    assert utils[0] == 100.0
    assert utils[1] == 25.0


def test_mixed_board_types_area_and_cost():
    """Plăci de tipuri diferite: suprafața și costul se adună pe fiecare placă."""
    a = Board(width=1000, height=1000, cost_per_m2=10.0)  # 1 m² → 10
    b = Board(width=2000, height=1000, cost_per_m2=5.0)   # 2 m² → 10
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=1000, height=1000),
            Placement(piece_id="B_0", board_index=1, x=0, y=0, width=1000, height=1000),
        ],
        sheets=[a, b],
    )
    m = compute_metrics(sol)
    assert m.total_board_area_mm2 == 3_000_000
    assert m.total_cost == 20.0
    assert m.utilization_percent == pytest.approx(66.67, abs=0.01)
    assert per_board_utilization(sol) == [100.0, 50.0]


def test_boards_used_per_type():
    a = Board(width=100, height=100, quantity=3)
    b = Board(width=200, height=200)
    sol = Solution(sheets=[a, b, a])
    assert boards_used_per_type(sol, [a, b]) == [(a, 2), (b, 1)]


def test_empty_solution_metrics():
    m = compute_metrics(Solution())
    assert m.utilization_percent == 0
    assert m.waste_percent == 0
    assert m.boards_used == 0
