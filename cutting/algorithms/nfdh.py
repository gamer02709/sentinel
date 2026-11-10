"""
Algoritmul NFDH — Next Fit Decreasing Height.

Ideea:
1. Sortează piesele descrescător după înălțime.
2. Menține un singur „raft" (shelf) activ la un moment dat.
3. Pentru fiecare piesă, încearcă s-o pună pe raftul curent.
   - Dacă nu încape pe lățime, creează un raft nou deasupra.
   - Dacă nu încape nici pe un raft nou (depășește placa), trece la o placă nouă.
4. Când piesa nu încape pe nicio placă (prea mare), o pune în `unplaced`.

Avantaje: Simplu, rapid — O(n log n).
Dezavantaje: Nu folosește spațiul eficient; un singur raft activ.
"""

from __future__ import annotations

import time

from ..models import Board, Piece, Placement, Solution
from .base import BaseSolver


class NFDHSolver(BaseSolver):
    """Next Fit Decreasing Height — cel mai simplu algoritm shelf."""

    name = "NFDH"

    def solve(
        self,
        board: Board,
        pieces: list[Piece],
        kerf: float = 0.0,
    ) -> Solution:
        """Rezolvă problema de tăiere 2D cu algoritmul NFDH."""
        start = time.perf_counter()

        # Pas 1: Expandăm piesele (quantity → piese individuale)
        all_pieces = self._expand_pieces(pieces)

        # Pas 2: Sortăm descrescător după înălțime
        all_pieces.sort(key=lambda p: p.height, reverse=True)

        placements: list[Placement] = []
        unplaced: list[str] = []

        # Starea raftului curent
        board_index = 0
        shelf_y = 0.0       # coordonata y a raftului curent
        shelf_height = 0.0   # înălțimea raftului curent
        cursor_x = 0.0       # poziția curentă pe x în raft

        for piece in all_pieces:
            # Determinăm dimensiunile (cu posibilă rotire)
            fits = self._try_fit(
                piece, board, cursor_x, shelf_y, shelf_height,
                kerf, is_new_shelf=False,
            )

            if fits is None:
                # Nu încape pe raftul curent → raft nou pe aceeași placă
                new_shelf_y = shelf_y + shelf_height + kerf
                fits = self._try_fit(
                    piece, board, 0.0, new_shelf_y, 0.0,
                    kerf, is_new_shelf=True,
                )

                if fits is None:
                    # Nu încape pe această placă → placă nouă
                    board_index += 1
                    shelf_y = 0.0
                    shelf_height = 0.0
                    cursor_x = 0.0
                    fits = self._try_fit(
                        piece, board, 0.0, 0.0, 0.0,
                        kerf, is_new_shelf=True,
                    )

                    if fits is None:
                        # Piesa e prea mare pentru orice placă
                        unplaced.append(piece.id)
                        continue

                # Actualizăm la raft nou
                if shelf_height > 0:
                    shelf_y = shelf_y + shelf_height + kerf
                shelf_height = fits["ph"]
                cursor_x = 0.0

            # Plasăm piesa
            pw, ph, rotated = fits["pw"], fits["ph"], fits["rotated"]
            placements.append(Placement(
                piece_id=piece.id,
                board_index=board_index,
                x=cursor_x,
                y=shelf_y,
                width=pw,
                height=ph,
                rotated=rotated,
            ))
            cursor_x += pw + kerf

            # Actualizăm înălțimea raftului (maximul pieselor de pe raft)
            if ph > shelf_height:
                shelf_height = ph

        elapsed = (time.perf_counter() - start) * 1000

        return Solution(
            placements=placements,
            unplaced=unplaced,
            boards_used=board_index + 1 if placements else 0,
            algorithm_name=self.name,
            elapsed_ms=elapsed,
        )

    def _try_fit(
        self,
        piece: Piece,
        board: Board,
        cursor_x: float,
        shelf_y: float,
        shelf_height: float,
        kerf: float,
        is_new_shelf: bool,
    ) -> dict | None:
        """Încearcă să plaseze piesa la poziția curentă.

        Returnează un dict cu pw, ph, rotated dacă se potrivește,
        sau None dacă nu încape.
        """
        candidates = [(piece.width, piece.height, False)]
        if piece.can_rotate:
            candidates.append((piece.height, piece.width, True))

        for pw, ph, rotated in candidates:
            # Verificăm dacă încape pe lățime
            if cursor_x + pw > board.width + 1e-9:
                continue
            # Verificăm dacă încape pe înălțime
            if is_new_shelf:
                # Raft nou: verificăm că shelf_y + ph nu depășește placa
                if shelf_y + ph > board.height + 1e-9:
                    continue
            else:
                # Raft existent: piesa trebuie să încapă în înălțimea raftului
                # SAU dacă raftul e gol (shelf_height == 0), orice înălțime merge
                if shelf_height > 0 and ph > shelf_height + 1e-9:
                    continue
                if shelf_y + ph > board.height + 1e-9:
                    continue
            return {"pw": pw, "ph": ph, "rotated": rotated}

        return None
