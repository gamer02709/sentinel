"""
Teste pentru modulul de validare a soluțiilor.
"""

import pytest

from cutting.models import Board, Piece, Placement, Solution
from cutting.validation import validate_solution


@pytest.fixture
def board():
    return Board(width=100, height=100)


@pytest.fixture
def pieces():
    return [Piece(id="A", width=50, height=50, quantity=2)]


def test_valid_solution(board, pieces):
    """Soluție corectă → nicio eroare."""
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
            Placement(piece_id="A_1", board_index=0, x=50, y=0, width=50, height=50),
        ],
        unplaced=[],
        boards_used=1,
    )
    errors = validate_solution(sol, board, pieces)
    assert errors == []


def test_piece_outside_board(board, pieces):
    """Piesa depășește marginea plăcii."""
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
            Placement(piece_id="A_1", board_index=0, x=60, y=0, width=50, height=50),
        ],
        unplaced=[],
        boards_used=1,
    )
    errors = validate_solution(sol, board, pieces)
    assert any("depășește" in e for e in errors)


def test_overlap(board, pieces):
    """Două piese se suprapun."""
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
            Placement(piece_id="A_1", board_index=0, x=25, y=25, width=50, height=50),
        ],
        unplaced=[],
        boards_used=1,
    )
    errors = validate_solution(sol, board, pieces)
    assert any("Suprapunere" in e for e in errors)


def test_missing_piece(board):
    """O piesă lipsește din soluție."""
    pieces = [Piece(id="A", width=50, height=50, quantity=2)]
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
        ],
        unplaced=[],  # A_1 lipsește!
        boards_used=1,
    )
    errors = validate_solution(sol, board, pieces)
    assert any("A_1" in e for e in errors)


def test_unplaced_counted(board):
    """Piesele neplasate sunt contabilizate corect."""
    pieces = [Piece(id="A", width=50, height=50, quantity=2)]
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
        ],
        unplaced=["A_1"],
        boards_used=1,
    )
    errors = validate_solution(sol, board, pieces)
    assert errors == []
