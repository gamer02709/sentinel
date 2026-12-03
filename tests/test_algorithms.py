"""
Teste pentru algoritmii de tăiere 2D.

Cazuri testate:
- O singură piesă care încape perfect
- Mai multe piese pe o singură placă
- Piese care necesită mai multe plăci
- Piese prea mari (unplaced)
- Rotire activată/dezactivată
- Kerf (lățimea tăieturii)
"""

import pytest

from cutting.models import Board, Piece
from cutting.algorithms.nfdh import NFDHSolver
from cutting.algorithms.ffdh import FFDHSolver
from cutting.algorithms.guillotine import GuillotineSolver
from cutting.algorithms.maxrects import MaxRectsSolver
from cutting.validation import validate_solution


# ---- Instanțe de test ----
SOLVERS = [NFDHSolver(), FFDHSolver(), GuillotineSolver(), MaxRectsSolver()]
SOLVER_IDS = [s.name for s in SOLVERS]


# ---- Fixture-uri ----
@pytest.fixture
def small_board():
    """Placă mică 100×100 mm."""
    return Board(width=100, height=100)


@pytest.fixture
def standard_board():
    """Placă standard 2800×2070 mm (PAL standard)."""
    return Board(width=2800, height=2070)


# ---- Teste parametrizate pe toți algoritmii ----
@pytest.mark.parametrize("solver", SOLVERS, ids=SOLVER_IDS)
class TestAllSolvers:
    """Teste care rulează pe fiecare algoritm."""

    def test_single_piece_fits_exactly(self, solver, small_board):
        """O piesă care ocupă exact placa."""
        pieces = [Piece(id="A", width=100, height=100, quantity=1)]
        sol = solver.solve(small_board, pieces)

        assert len(sol.placements) == 1
        assert len(sol.unplaced) == 0
        assert sol.boards_used == 1
        errors = validate_solution(sol, small_board, pieces)
        assert errors == []

    def test_two_pieces_side_by_side(self, solver, small_board):
        """Două piese care încap una lângă alta."""
        pieces = [Piece(id="A", width=50, height=100, quantity=2)]
        sol = solver.solve(small_board, pieces)

        assert len(sol.placements) == 2
        assert len(sol.unplaced) == 0
        errors = validate_solution(sol, small_board, pieces)
        assert errors == []

    def test_piece_too_large(self, solver, small_board):
        """O piesă mai mare decât placa → unplaced."""
        pieces = [Piece(id="X", width=200, height=200, quantity=1, can_rotate=False)]
        sol = solver.solve(small_board, pieces)

        assert len(sol.placements) == 0
        assert len(sol.unplaced) == 1
        errors = validate_solution(sol, small_board, pieces)
        assert errors == []

    def test_multiple_boards_needed(self, solver, small_board):
        """Piese care nu încap pe o singură placă → mai multe plăci."""
        # 3 piese de 60×60 pe o placă de 100×100 → cel puțin 2 plăci
        pieces = [Piece(id="B", width=60, height=60, quantity=3, can_rotate=False)]
        sol = solver.solve(small_board, pieces)

        assert len(sol.placements) == 3
        assert len(sol.unplaced) == 0
        assert sol.boards_used >= 2
        errors = validate_solution(sol, small_board, pieces)
        assert errors == []

    def test_rotation_helps(self, solver, small_board):
        """O piesă care încape doar dacă e rotită."""
        # Piesa 80×30 pe o placă 100×100 încape oricum,
        # dar două piese de 80×60 nu încap fără rotire pe 100×100
        # Cu rotire: 60×80 + 60×80 nu încap side-by-side (120>100)
        # Hai un caz mai clar: placă 100×50, piesă 30×80.
        # Fără rotire: 30×80 nu încape (80>50 pe înălțime)
        # Cu rotire: 80×30 încape (30<=50)
        narrow_board = Board(width=100, height=50)
        pieces = [Piece(id="R", width=30, height=80, quantity=1, can_rotate=True)]
        sol = solver.solve(narrow_board, pieces)

        assert len(sol.placements) == 1
        assert sol.placements[0].rotated is True
        assert len(sol.unplaced) == 0
        errors = validate_solution(sol, narrow_board, pieces)
        assert errors == []

    def test_rotation_disabled(self, solver):
        """Piesa nu încape dacă rotirea e dezactivată."""
        narrow_board = Board(width=100, height=50)
        pieces = [Piece(id="NR", width=30, height=80, quantity=1, can_rotate=False)]
        sol = solver.solve(narrow_board, pieces)

        assert len(sol.placements) == 0
        assert len(sol.unplaced) == 1

    def test_kerf_reduces_capacity(self, solver, small_board):
        """Cu kerf mare, încap mai puține piese pe o placă."""
        # 2 piese de 50×100 pe o placă de 100×100 → fără kerf, încap ambele
        pieces = [Piece(id="K", width=50, height=100, quantity=2, can_rotate=False)]

        sol_no_kerf = solver.solve(small_board, pieces, kerf=0)
        sol_kerf = solver.solve(small_board, pieces, kerf=10)

        # Fără kerf, ambele încap pe 1 placă
        assert sol_no_kerf.boards_used == 1
        # Cu kerf=10mm, 50+10+50=110 > 100 → a doua piesă nu încape pe aceeași placă
        assert sol_kerf.boards_used >= 2

    def test_empty_input(self, solver, small_board):
        """Fără piese → soluție goală."""
        sol = solver.solve(small_board, [])

        assert len(sol.placements) == 0
        assert len(sol.unplaced) == 0

    def test_mixed_sizes(self, solver, standard_board):
        """Mix de piese de dimensiuni diferite."""
        pieces = [
            Piece(id="P1", width=800, height=600, quantity=2),
            Piece(id="P2", width=400, height=300, quantity=4),
            Piece(id="P3", width=200, height=200, quantity=6),
        ]
        sol = solver.solve(standard_board, pieces)

        # Toate piesele trebuie plasate (12 piese, placă mare)
        total_expanded = 2 + 4 + 6
        assert len(sol.placements) + len(sol.unplaced) == total_expanded
        errors = validate_solution(sol, standard_board, pieces)
        assert errors == []

    def test_solution_has_algorithm_name(self, solver, small_board):
        """Soluția conține numele algoritmului."""
        pieces = [Piece(id="A", width=50, height=50, quantity=1)]
        sol = solver.solve(small_board, pieces)
        assert sol.algorithm_name == solver.name

    def test_solution_has_elapsed_time(self, solver, small_board):
        """Soluția conține timpul de execuție."""
        pieces = [Piece(id="A", width=50, height=50, quantity=1)]
        sol = solver.solve(small_board, pieces)
        assert sol.elapsed_ms >= 0


# ---- Stoc cu mai multe tipuri de plăci ----
@pytest.mark.parametrize("solver", SOLVERS, ids=SOLVER_IDS)
class TestBoardStock:
    """Teste pentru lucrul cu mai multe tipuri de plăci și cantități limitate."""

    def test_too_big_piece_does_not_open_empty_board(self, solver, small_board):
        """O piesă prea mare merge în unplaced și NU consumă o placă goală."""
        pieces = [Piece(id="X", width=500, height=500, quantity=2, can_rotate=False)]
        sol = solver.solve(small_board, pieces)
        assert sol.boards_used == 0
        assert len(sol.unplaced) == 2

    def test_limited_quantity(self, solver):
        """Stoc de 2 plăci, dar piesele ar avea nevoie de 3 → o piesă rămâne neplasată."""
        stock = [Board(width=100, height=100, quantity=2)]
        pieces = [Piece(id="A", width=100, height=100, quantity=3)]
        sol = solver.solve(stock, pieces)
        assert sol.boards_used == 2
        assert sol.unplaced == ["A_2"]
        assert validate_solution(sol, stock, pieces) == []

    def test_uses_boards_in_stock_order(self, solver):
        """Se folosește întâi primul tip din listă, apoi următorul."""
        small = Board(width=100, height=100, quantity=1, label="Rest")
        big = Board(width=300, height=300, quantity=0, label="Mare")
        pieces = [Piece(id="A", width=100, height=100, quantity=2)]
        sol = solver.solve([small, big], pieces)
        assert sol.sheets[0] is small
        assert sol.sheets[1] is big
        assert validate_solution(sol, [small, big], pieces) == []

    def test_piece_goes_to_board_where_it_fits(self, solver):
        """O piesă care nu încape pe primul tip ia direct tipul pe care încape."""
        small = Board(width=100, height=100, quantity=5)
        big = Board(width=400, height=400, quantity=1)
        pieces = [Piece(id="L", width=300, height=300, quantity=1)]
        sol = solver.solve([small, big], pieces)
        assert sol.sheets == [big]
        assert sol.unplaced == []

    def test_mixed_stock_realistic_is_valid(self, solver):
        """Caz realist cu două tipuri de plăci: soluția trece validarea."""
        stock = [
            Board(width=1200, height=800, quantity=2, label="Rest"),
            Board(width=2800, height=2070, quantity=0, label="PAL"),
        ]
        pieces = [
            Piece(id="P1", width=800, height=600, quantity=3),
            Piece(id="P2", width=400, height=300, quantity=5),
            Piece(id="P3", width=1500, height=700, quantity=2, can_rotate=False),
        ]
        sol = solver.solve(stock, pieces, kerf=4)
        assert sol.unplaced == []
        assert validate_solution(sol, stock, pieces, kerf=4) == []
