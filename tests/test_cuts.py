"""
Teste pentru lungimea de tăiere și costul tăierii (cutting/cuts.py).
"""

from cutting.models import Board, Piece, Placement, Solution
from cutting.cuts import cut_length_on_board, cut_lengths, cutting_cost
from cutting.benchmark import ALL_SOLVERS, generate_test_pieces

BOARD = Board(width=1000, height=1000)


def test_piece_filling_the_board_needs_no_cut():
    assert cut_length_on_board(BOARD, [Placement("A_0", 0, 0, 0, 1000, 1000)]) == 0


def test_full_height_strip_needs_one_cut():
    """Piesă 400×1000 lipită de stânga: o singură tăietură verticală de 1 m."""
    assert cut_length_on_board(BOARD, [Placement("A_0", 0, 0, 0, 400, 1000)]) == 1000


def test_piece_in_corner_needs_two_cuts():
    """Piesă 400×300 în colțul stânga-sus: latura din dreapta (300) + cea de jos (400)."""
    assert cut_length_on_board(BOARD, [Placement("A_0", 0, 0, 0, 400, 300)]) == 700


def test_shared_cut_between_neighbours_counted_once():
    """Două fâșii 400×1000 cu kerf 4 între ele: tăieturi la x=400 și x=804 → 2 m, nu 3 m."""
    pieces = [
        Placement("A_0", 0, 0, 0, 400, 1000),
        Placement("A_1", 0, 404, 0, 400, 1000),
    ]
    assert cut_length_on_board(BOARD, pieces, kerf=4) == 2000


def test_neighbours_further_than_kerf_need_separate_cuts():
    pieces = [
        Placement("A_0", 0, 0, 0, 400, 1000),
        Placement("A_1", 0, 500, 0, 400, 1000),
    ]
    assert cut_length_on_board(BOARD, pieces, kerf=4) == 3000


def test_grid_of_four_pieces():
    """4 piese 500×500 care umplu placa: o tăietură verticală + una orizontală = 2 m."""
    pieces = [
        Placement("A_0", 0, 0, 0, 500, 500), Placement("A_1", 0, 500, 0, 500, 500),
        Placement("A_2", 0, 0, 500, 500, 500), Placement("A_3", 0, 500, 500, 500, 500),
    ]
    assert cut_length_on_board(BOARD, pieces) == 2000


def test_cutting_cost():
    assert cutting_cost(2500, price_per_m=2.0) == 5.0
    assert cutting_cost(2500, price_per_m=0) == 0


def test_cut_length_is_between_sensible_limits_for_all_algorithms():
    """Nu poate fi mai mare decât suma perimetrelor și nici negativă."""
    pieces = generate_test_pieces(n=20, min_size=100, max_size=700, seed=9)
    stock = Board(width=2800, height=2070)
    for solver in ALL_SOLVERS:
        sol = solver.solve(stock, pieces, kerf=4)
        lengths = cut_lengths(sol, kerf=4)
        perimeters = sum(2 * (p.width + p.height) for p in sol.placements)
        assert len(lengths) == sol.boards_used
        assert 0 < sum(lengths) <= perimeters
