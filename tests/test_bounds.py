"""
Teste pentru limita inferioară teoretică (cutting/bounds.py).
"""

from cutting.models import Board, Piece
from cutting.bounds import lower_bound
from cutting.benchmark import ALL_SOLVERS, BENCHMARK_CONFIGS, generate_test_pieces
from cutting.metrics import compute_metrics


def test_area_bound_single_board_type():
    """Aria pieselor = 2,5 plăci → minim 3 plăci."""
    board = Board(width=100, height=100, cost_per_m2=1000)  # 0,01 m² → 10 lei/placă
    pieces = [Piece(id="A", width=50, height=100, quantity=5)]
    lb = lower_bound(board, pieces)
    assert lb.piece_area_mm2 == 25_000
    assert lb.min_boards == 3
    assert lb.min_cost == 25.0   # se plătește doar aria pieselor


def test_largest_boards_are_counted_first():
    small = Board(width=100, height=100, quantity=10)
    big = Board(width=1000, height=1000, quantity=1)
    pieces = [Piece(id="A", width=500, height=500, quantity=3)]   # 0,75 m²
    assert lower_bound([small, big], pieces).min_boards == 1


def test_limited_stock_that_cannot_cover_the_area():
    board = Board(width=100, height=100, quantity=1)
    pieces = [Piece(id="A", width=100, height=100, quantity=2)]
    lb = lower_bound(board, pieces)
    assert lb.min_boards is None
    assert lb.min_cost is None


def test_cheapest_material_first_for_cost():
    free_rest = Board(width=100, height=100, quantity=1, cost_per_m2=0)      # 0,01 m² gratis
    pal = Board(width=1000, height=1000, cost_per_m2=10)
    pieces = [Piece(id="A", width=100, height=200, quantity=1)]             # 0,02 m²
    lb = lower_bound([free_rest, pal], pieces)
    assert lb.min_cost == 0.1    # 0,01 m² gratis + 0,01 m² × 10


def test_pieces_that_fit_nowhere_are_ignored():
    board = Board(width=100, height=100)
    pieces = [Piece(id="OK", width=50, height=50), Piece(id="BIG", width=500, height=500)]
    assert lower_bound(board, pieces).piece_area_mm2 == 2500


def test_no_algorithm_beats_the_lower_bound():
    """Verificarea esențială: niciun algoritm nu folosește mai puțin decât minimul."""
    for cfg in BENCHMARK_CONFIGS:
        pieces = generate_test_pieces(**cfg["pieces_args"])
        lb = lower_bound(cfg["board"], pieces)
        for solver in ALL_SOLVERS:
            sol = solver.solve(cfg["board"], pieces, cfg["kerf"])
            if not sol.unplaced:
                assert sol.boards_used >= lb.min_boards, (cfg["name"], solver.name)
                assert compute_metrics(sol).total_cost >= lb.min_cost - 0.01
