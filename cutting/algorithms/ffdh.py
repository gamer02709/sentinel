"""
Algoritmul FFDH — First Fit Decreasing Height.

Ideea:
1. Sortează piesele descrescător după înălțime.
2. Menține o listă de rafturi (shelves) pe fiecare placă.
3. Pentru fiecare piesă, caută PRIMUL raft în care încape (pe lățime).
   - Dacă nu încape pe niciun raft, creează unul nou.
   - Dacă nu încape nici pe un raft nou (placa e plină), trece la o placă nouă.
4. Piesele prea mari merg în `unplaced`.

Diferența față de NFDH: FFDH încearcă TOATE rafturile existente,
nu doar cel curent — rezultă o utilizare mai bună a spațiului.

Avantaje: Simplu, rezultate mai bune ca NFDH.
Dezavantaje: Tot un algoritm greedy, nu optimal.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from ..models import Board, Piece, Placement, Solution
from .base import BaseSolver


@dataclass
class _Shelf:
    """Un raft (shelf) pe o placă."""

    y: float            # coordonata y a raftului
    height: float       # înălțimea raftului (= piesa cea mai înaltă)
    cursor_x: float     # cât s-a umplut pe orizontală


class FFDHSolver(BaseSolver):
    """First Fit Decreasing Height — algoritm shelf mai eficient."""

    name = "FFDH"

    def solve(
        self,
        board: Board,
        pieces: list[Piece],
        kerf: float = 0.0,
    ) -> Solution:
        """Rezolvă problema de tăiere 2D cu algoritmul FFDH."""
        start = time.perf_counter()

        # Pas 1: Expandăm piesele
        all_pieces = self._expand_pieces(pieces)

        # Pas 2: Sortăm descrescător după înălțime
        all_pieces.sort(key=lambda p: p.height, reverse=True)

        placements: list[Placement] = []
        unplaced: list[str] = []

        # Starea: listă de plăci, fiecare cu o listă de rafturi
        boards_shelves: list[list[_Shelf]] = [[]]  # o placă inițială goală

        for piece in all_pieces:
            placed = False

            # Încearcă pe fiecare placă existentă
            for board_idx, shelves in enumerate(boards_shelves):
                result = self._try_place_on_board(
                    piece, board, shelves, board_idx, kerf,
                )
                if result is not None:
                    placements.append(result)
                    placed = True
                    break

            if not placed:
                # Placă nouă
                new_shelves: list[_Shelf] = []
                boards_shelves.append(new_shelves)
                board_idx = len(boards_shelves) - 1
                result = self._try_place_on_board(
                    piece, board, new_shelves, board_idx, kerf,
                )
                if result is not None:
                    placements.append(result)
                    placed = True

            if not placed:
                # Piesa e prea mare pentru orice placă
                unplaced.append(piece.id)

        elapsed = (time.perf_counter() - start) * 1000

        return Solution(
            placements=placements,
            unplaced=unplaced,
            boards_used=len(boards_shelves),
            algorithm_name=self.name,
            elapsed_ms=elapsed,
        )

    def _try_place_on_board(
        self,
        piece: Piece,
        board: Board,
        shelves: list[_Shelf],
        board_idx: int,
        kerf: float,
    ) -> Placement | None:
        """Încearcă să plaseze piesa pe o placă (pe un raft existent sau nou).

        Returnează un Placement dacă reușește, altfel None.
        """
        # Candidații: normal și rotit
        candidates = [(piece.width, piece.height, False)]
        if piece.can_rotate:
            candidates.append((piece.height, piece.width, True))

        # Încearcă pe fiecare raft existent (First Fit)
        for shelf in shelves:
            for pw, ph, rotated in candidates:
                if (shelf.cursor_x + pw <= board.width + 1e-9
                        and ph <= shelf.height + 1e-9):
                    placement = Placement(
                        piece_id=piece.id,
                        board_index=board_idx,
                        x=shelf.cursor_x,
                        y=shelf.y,
                        width=pw,
                        height=ph,
                        rotated=rotated,
                    )
                    shelf.cursor_x += pw + kerf
                    return placement

        # Raft nou
        if shelves:
            last = shelves[-1]
            new_y = last.y + last.height + kerf
        else:
            new_y = 0.0

        for pw, ph, rotated in candidates:
            if (pw <= board.width + 1e-9
                    and new_y + ph <= board.height + 1e-9):
                shelves.append(_Shelf(y=new_y, height=ph, cursor_x=pw + kerf))
                return Placement(
                    piece_id=piece.id,
                    board_index=board_idx,
                    x=0.0,
                    y=new_y,
                    width=pw,
                    height=ph,
                    rotated=rotated,
                )

        return None
