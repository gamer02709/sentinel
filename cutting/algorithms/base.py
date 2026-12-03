"""
Interfața comună pentru toți algoritmii de optimizare 2D.

Toți algoritmii urmează aceiași pași (vezi `BaseSolver.solve`):
1. Expandează piesele după cantitate (P1 × 3 -> P1_0, P1_1, P1_2).
2. Le sortează (fiecare algoritm își alege criteriul: `sort_key`).
3. Ia piesele pe rând și încearcă să le pună pe o placă deja începută
   (`_place_on_sheet`, specific fiecărui algoritm).
4. Dacă nu încape pe nicio placă începută, ia o placă nouă din stoc
   (primul tip din listă care mai are bucăți și pe care încape piesa).
5. Dacă nu mai există nicio placă potrivită, piesa merge în `unplaced`.

Astfel algoritmii diferă DOAR prin sortare și prin felul în care
așază o piesă pe o placă, deci sunt ușor de comparat.
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod

from ..models import Board, Piece, Placement, Solution, as_board_list


def orientations(piece: Piece) -> list[tuple[float, float, bool]]:
    """Variantele de așezare ale piesei: (lățime, înălțime, rotită?)."""
    options = [(piece.width, piece.height, False)]
    if piece.can_rotate and piece.width != piece.height:
        options.append((piece.height, piece.width, True))
    return options


def fits_on_empty_board(piece: Piece, board: Board) -> bool:
    """True dacă piesa încape pe o placă goală (normal sau rotită)."""
    return any(
        pw <= board.width + 1e-9 and ph <= board.height + 1e-9
        for pw, ph, _ in orientations(piece)
    )


class BoardStock:
    """Stocul de plăci: tipurile disponibile și câte bucăți s-au folosit din fiecare."""

    def __init__(self, boards: Board | list[Board]):
        self.boards = as_board_list(boards)
        self.used = [0] * len(self.boards)

    def has_left(self, type_index: int) -> bool:
        """Mai avem plăci de acest tip? (quantity 0 = nelimitat)"""
        quantity = self.boards[type_index].quantity
        return quantity <= 0 or self.used[type_index] < quantity

    def take_board_for(self, piece: Piece) -> Board | None:
        """Scoate din stoc primul tip de placă (în ordinea listei) pe care încape piesa.

        Returnează placa luată sau None dacă nu există nicio placă potrivită.
        """
        for i, board in enumerate(self.boards):
            if self.has_left(i) and fits_on_empty_board(piece, board):
                self.used[i] += 1
                return board
        return None


class BaseSolver(ABC):
    """Clasă de bază abstractă pentru algoritmii de tăiere 2D."""

    # Numele algoritmului (trebuie suprascris în subclasă)
    name: str = "Base"

    # Next Fit: încearcă doar ultima placă începută (NFDH).
    # First Fit: încearcă toate plăcile începute, în ordine (restul).
    only_last_sheet: bool = False

    @staticmethod
    @abstractmethod
    def sort_key(piece: Piece) -> float:
        """Criteriul de sortare (piesele se iau descrescător după el)."""

    @abstractmethod
    def _new_sheet_state(self, board: Board):
        """Starea internă a unei plăci goale (rafturi, dreptunghiuri libere etc.)."""

    @abstractmethod
    def _place_on_sheet(
        self, piece: Piece, board: Board, state, sheet_index: int, kerf: float,
    ) -> Placement | None:
        """Încearcă să așeze piesa pe o placă începută.

        Dacă reușește, actualizează `state` și întoarce Placement; altfel None.
        """

    def solve(
        self,
        boards: Board | list[Board],
        pieces: list[Piece],
        kerf: float = 0.0,
    ) -> Solution:
        """Rezolvă problema de bin packing 2D.

        Args:
            boards: o placă sau lista tipurilor de plăci din stoc
                    (fiecare cu `quantity`; 0 = nelimitat).
            pieces: lista de piese de decupat (cu quantity).
            kerf: lățimea tăieturii (mm), lăsată între piese.

        Returns:
            Un obiect Solution cu piesele amplasate, cele neplasate,
            plăcile folosite și timpul de execuție.
        """
        start = time.perf_counter()
        stock = BoardStock(boards)

        # Pașii 1 și 2: expandare și sortare
        all_pieces = self._expand_pieces(pieces)
        all_pieces.sort(key=self.sort_key, reverse=True)

        sheets: list[Board] = []   # plăcile începute
        states: list = []          # starea fiecărei plăci începute
        placements: list[Placement] = []
        unplaced: list[str] = []

        for piece in all_pieces:
            # Pasul 3: încercăm plăcile deja începute
            first = len(sheets) - 1 if self.only_last_sheet else 0
            placement = None
            for idx in range(max(first, 0), len(sheets)):
                placement = self._place_on_sheet(piece, sheets[idx], states[idx], idx, kerf)
                if placement is not None:
                    break

            # Pasul 4: placă nouă din stoc
            if placement is None:
                board = stock.take_board_for(piece)
                if board is None:
                    # Pasul 5: nu există nicio placă potrivită
                    unplaced.append(piece.id)
                    continue
                sheets.append(board)
                states.append(self._new_sheet_state(board))
                placement = self._place_on_sheet(
                    piece, board, states[-1], len(sheets) - 1, kerf,
                )

            placements.append(placement)

        elapsed = (time.perf_counter() - start) * 1000
        return Solution(
            placements=placements,
            unplaced=unplaced,
            sheets=sheets,
            algorithm_name=self.name,
            elapsed_ms=elapsed,
        )

    def _expand_pieces(self, pieces: list[Piece]) -> list[Piece]:
        """Expandează piesele pe baza cantității.

        Fiecare piesă cu quantity=N devine N piese individuale cu
        id-ul '{id_original}_{index}'.
        """
        expanded: list[Piece] = []
        for piece in pieces:
            for i in range(piece.quantity):
                expanded.append(
                    Piece(
                        id=f"{piece.id}_{i}",
                        width=piece.width,
                        height=piece.height,
                        quantity=1,
                        can_rotate=piece.can_rotate,
                        label=piece.label or piece.id,
                    )
                )
        return expanded
