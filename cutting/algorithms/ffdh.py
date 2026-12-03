"""
Algoritmul FFDH — First Fit Decreasing Height.

Ideea:
1. Sortează piesele descrescător după înălțime.
2. Menține o listă de rafturi (shelves) pe fiecare placă.
3. Pentru fiecare piesă, caută PRIMUL raft (de pe orice placă începută) în care încape.
   - Dacă nu încape pe niciun raft, deschide unul nou pe prima placă unde e loc.
   - Dacă nu e loc nicăieri, ia o placă nouă din stoc.
4. Piesele care nu încap pe nicio placă din stoc merg în `unplaced`.

Diferența față de NFDH: FFDH încearcă TOATE rafturile și plăcile existente,
nu doar pe cele curente — rezultă o utilizare mai bună a spațiului.

Avantaje: Simplu, rezultate mai bune ca NFDH.
Dezavantaje: Tot un algoritm greedy, nu optimal.
"""

from __future__ import annotations

from ..models import Board, Piece, Placement
from .base import BaseSolver
from .shelf import Shelf, open_new_shelf, place_on_shelf


class FFDHSolver(BaseSolver):
    """First Fit Decreasing Height — algoritm shelf mai eficient."""

    name = "FFDH"

    @staticmethod
    def sort_key(piece: Piece) -> float:
        """Descrescător după înălțime."""
        return piece.height

    def _new_sheet_state(self, board: Board) -> list[Shelf]:
        """O placă goală nu are niciun raft."""
        return []

    def _place_on_sheet(
        self, piece: Piece, board: Board, shelves: list[Shelf], sheet_index: int, kerf: float,
    ) -> Placement | None:
        """Încearcă fiecare raft existent (First Fit), apoi un raft nou."""
        for shelf in shelves:
            placement = place_on_shelf(piece, board, shelf, sheet_index, kerf)
            if placement is not None:
                return placement
        return open_new_shelf(piece, board, shelves, sheet_index, kerf)
