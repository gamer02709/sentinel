"""
Teste pentru modulul de metrici.
"""

from cutting.models import Board, Placement, Solution
from cutting.metrics import compute_metrics, per_board_utilization


def test_compute_metrics_full_utilization():
    """Placă complet utilizată → 100%."""
    board = Board(width=100, height=100)
    sol = Solution(
        placements=[
            Placement(piece_id="A", board_index=0, x=0, y=0, width=100, height=100),
        ],
        unplaced=[],
        boards_used=1,
    )
    m = compute_metrics(sol, board)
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
        boards_used=1,
    )
    m = compute_metrics(sol, board)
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
        boards_used=1,
    )
    m = compute_metrics(sol, board)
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
        boards_used=2,
    )
    utils = per_board_utilization(sol, board)
    assert utils[0] == 100.0
    assert utils[1] == 25.0
