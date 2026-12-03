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
        sheets=[board],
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
        sheets=[board],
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
        sheets=[board],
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
        sheets=[board],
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
        sheets=[board],
    )
    errors = validate_solution(sol, board, pieces)
    assert errors == []


def test_stock_quantity_exceeded(pieces):
    """S-au folosit mai multe plăci decât există în stoc."""
    limited = Board(width=100, height=100, quantity=1)
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
            Placement(piece_id="A_1", board_index=1, x=0, y=0, width=50, height=50),
        ],
        sheets=[limited, limited],
    )
    errors = validate_solution(sol, [limited], pieces)
    assert any("în stoc sunt doar 1" in e for e in errors)


def test_board_not_from_stock(board, pieces):
    """Placa folosită nu face parte din stocul dat."""
    other = Board(width=100, height=100)
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
            Placement(piece_id="A_1", board_index=0, x=50, y=0, width=50, height=50),
        ],
        sheets=[other],
    )
    errors = validate_solution(sol, [board], pieces)
    assert any("nu face parte din stoc" in e for e in errors)


def test_empty_board_is_error(board, pieces):
    """O placă numărată ca folosită, dar fără piese."""
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
            Placement(piece_id="A_1", board_index=0, x=50, y=0, width=50, height=50),
        ],
        sheets=[board, board],
    )
    errors = validate_solution(sol, board, pieces)
    assert any("e goală" in e for e in errors)


def test_bounds_use_the_right_board_type(pieces):
    """Limitele se verifică pe tipul plăcii pe care stă piesa."""
    small = Board(width=60, height=60)
    big = Board(width=200, height=200)
    sol = Solution(
        placements=[
            Placement(piece_id="A_0", board_index=0, x=0, y=0, width=50, height=50),
            Placement(piece_id="A_1", board_index=1, x=100, y=100, width=50, height=50),
        ],
        sheets=[small, big],
    )
    assert validate_solution(sol, [small, big], pieces) == []

    sol.sheets = [big, small]  # acum A_1 iese din placa mică
    errors = validate_solution(sol, [small, big], pieces)
    assert any("depășește" in e for e in errors)
