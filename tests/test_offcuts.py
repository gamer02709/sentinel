"""
Teste pentru resturile reutilizabile (cutting/offcuts.py).
"""

import pytest

from cutting.models import Board, Piece, Placement, Solution
from cutting.offcuts import find_offcuts, find_offcuts_on_board, summarize_leftover
from cutting.algorithms.maxrects import MaxRectsSolver
from cutting.benchmark import ALL_SOLVERS, generate_test_pieces


def _overlap(a, b) -> bool:
    """Dreptunghiurile a și b (cu x, y, width, height) se suprapun?"""
    return not (a.x + a.width <= b.x or b.x + b.width <= a.x
                or a.y + a.height <= b.y or b.y + b.height <= a.y)


def test_empty_board_is_one_big_offcut():
    board = Board(width=1000, height=500)
    offcuts = find_offcuts_on_board(board, [], 0)
    assert len(offcuts) == 1
    assert (offcuts[0].width, offcuts[0].height) == (1000, 500)


def test_piece_in_corner_leaves_largest_offcut_first():
    """Placă 1000×500, piesă 400×500 în stânga → rest 600×500 în dreapta."""
    board = Board(width=1000, height=500)
    piece = Placement("A_0", 0, 0, 0, 400, 500)
    offcuts = find_offcuts_on_board(board, [piece], 0)
    assert len(offcuts) == 1
    assert (offcuts[0].x, offcuts[0].width, offcuts[0].height) == (400, 600, 500)


def test_kerf_is_left_between_piece_and_offcut():
    board = Board(width=1000, height=500)
    piece = Placement("A_0", 0, 0, 0, 400, 500)
    offcut = find_offcuts_on_board(board, [piece], 0, kerf=4)[0]
    assert offcut.x == 404
    assert offcut.width == 596


def test_small_strips_are_scrap_not_offcuts():
    """O fâșie de 100 mm sub piesă e mai îngustă decât latura minimă (200) → deșeu."""
    board = Board(width=1000, height=600)
    piece = Placement("A_0", 0, 0, 0, 1000, 500)
    assert find_offcuts_on_board(board, [piece], 0, min_side=200) == []
    assert len(find_offcuts_on_board(board, [piece], 0, min_side=100)) == 1


def test_offcuts_do_not_overlap_pieces_or_each_other():
    pieces = generate_test_pieces(n=25, min_size=100, max_size=700, seed=5)
    stock = [Board(width=2800, height=2070)]
    for solver in ALL_SOLVERS:
        sol = solver.solve(stock, pieces, kerf=4)
        offcuts = find_offcuts(sol, kerf=4, min_side=150)
        for i, o in enumerate(offcuts):
            board = sol.sheets[o.board_index]
            assert 0 <= o.x and o.x + o.width <= board.width + 1e-9
            assert 0 <= o.y and o.y + o.height <= board.height + 1e-9
            assert min(o.width, o.height) >= 150
            for p in sol.placements:
                if p.board_index == o.board_index:
                    assert not _overlap(o, p), (solver.name, o, p)
            for other in offcuts[i + 1:]:
                if other.board_index == o.board_index:
                    assert not _overlap(o, other)


def test_summary_splits_leftover_into_reusable_and_scrap():
    board = Board(width=1000, height=1000)
    sol = Solution(placements=[Placement("A_0", 0, 0, 0, 600, 1000)], sheets=[board])
    offcuts = find_offcuts(sol)
    s = summarize_leftover(sol, offcuts)
    assert s.leftover_mm2 == 400 * 1000
    assert s.reusable_mm2 == 400 * 1000
    assert s.scrap_mm2 == 0
    assert s.offcut_count == 1
    assert s.reusable_mm2 + s.scrap_mm2 == pytest.approx(s.leftover_mm2)


def test_offcuts_on_every_used_board():
    stock = [Board(width=500, height=500, quantity=1), Board(width=1000, height=1000)]
    pieces = [Piece(id="A", width=500, height=300, quantity=2, can_rotate=False)]
    sol = MaxRectsSolver().solve(stock, pieces)
    offcuts = find_offcuts(sol)
    # Placa 1 (500×500): rest 500×200 sub piesă; placa 2 (1000×1000): rest mare
    assert {o.board_index for o in offcuts} == {0, 1}
