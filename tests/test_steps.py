"""
Teste pentru pașii algoritmului (animația „pas cu pas”).
"""

import pytest

from cutting.algorithms.ffdh import FFDHSolver
from cutting.algorithms.guillotine import GuillotineSolver
from cutting.algorithms.maxrects import MaxRectsSolver
from cutting.algorithms.nfdh import NFDHSolver
from cutting.models import Board, Piece
from cutting.steps import solution_steps

SOLVERS = [NFDHSolver(), FFDHSolver(), GuillotineSolver(), MaxRectsSolver()]


@pytest.mark.parametrize("solver", SOLVERS, ids=lambda s: s.name)
def test_steps_follow_sort_order_and_placement_order(solver):
    pieces = [Piece("A", 300, 200, 2), Piece("B", 600, 500, 1), Piece("C", 900, 900, 1)]
    solution = solver.solve(Board(1000, 1000), pieces, 0)
    steps = solution_steps(solver, pieces, solution)

    assert [s.number for s in steps] == [1, 2, 3, 4]
    # piesele placate apar în pași exact în ordinea din Solution.placements
    assert [s.placement for s in steps if s.placement] == solution.placements
    # sortare descrescătoare după criteriul algoritmului
    keys = [solver.sort_key(next(p for p in pieces if s.piece_id.startswith(p.id + "_"))) for s in steps]
    assert keys == sorted(keys, reverse=True)


@pytest.mark.parametrize("solver", SOLVERS, ids=lambda s: s.name)
def test_steps_mark_new_boards_and_unplaced(solver):
    # două piese care umplu fiecare o placă + una prea mare
    pieces = [Piece("A", 1000, 1000, 2), Piece("X", 2000, 50, 1, can_rotate=False)]
    solution = solver.solve(Board(1000, 1000), pieces, 0)
    steps = solution_steps(solver, pieces, solution)

    placed = [s for s in steps if s.placement]
    assert [s.new_board for s in placed] == [True, True]
    unplaced = [s for s in steps if s.placement is None]
    assert [s.piece_id for s in unplaced] == solution.unplaced == ["X_0"]
