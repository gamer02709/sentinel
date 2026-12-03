"""
Algoritmul NFDH — Next Fit Decreasing Height.

Ideea:
1. Sortează piesele descrescător după înălțime.
2. Pe placă se lucrează cu un singur „raft" (shelf) activ: ultimul deschis.
3. Pentru fiecare piesă, încearcă s-o pună pe raftul curent.
   - Dacă nu încape, deschide un raft nou sub el (rafturile vechi nu mai sunt folosite).
   - Dacă nu încape nici un raft nou, trece la o placă nouă din stoc
     (plăcile vechi nu mai sunt folosite — de aici „Next Fit").
4. Când piesa nu încape pe nicio placă din stoc, o pune în `unplaced`.

Avantaje: Simplu, rapid — O(n log n).
Dezavantaje: Nu folosește spațiul eficient; un singur raft și o singură placă activă.
"""

from __future__ import annotations

from ..models import Board, Piece, Placement
from .base import BaseSolver
from .shelf import Shelf, open_new_shelf, place_on_shelf


class NFDHSolver(BaseSolver):
    """Next Fit Decreasing Height — cel mai simplu algoritm shelf."""

    name = "NFDH"
    only_last_sheet = True   # Next Fit: doar placa curentă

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
        """Încearcă DOAR raftul curent (ultimul), apoi un raft nou."""
        if shelves:
            placement = place_on_shelf(piece, board, shelves[-1], sheet_index, kerf)
            if placement is not None:
                return placement
        return open_new_shelf(piece, board, shelves, sheet_index, kerf)
