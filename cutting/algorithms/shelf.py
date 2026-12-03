"""
Raftul (shelf) — structura comună pentru algoritmii NFDH și FFDH.

Un raft este o bandă orizontală pe placă: piesele se pun una lângă alta,
de la stânga la dreapta. Înălțimea raftului = înălțimea primei piese
(cea mai înaltă, pentru că piesele sunt sortate descrescător după înălțime).
"""

from __future__ import annotations

from dataclasses import dataclass

from ..models import Board, Piece, Placement
from .base import orientations


@dataclass
class Shelf:
    """Un raft pe o placă."""

    y: float            # coordonata y a raftului (marginea de sus)
    height: float       # înălțimea raftului
    cursor_x: float     # până unde s-a umplut raftul pe orizontală


def place_on_shelf(
    piece: Piece, board: Board, shelf: Shelf, sheet_index: int, kerf: float,
) -> Placement | None:
    """Pune piesa la capătul raftului, dacă încape pe lățime și pe înălțime."""
    for pw, ph, rotated in orientations(piece):
        fits_width = shelf.cursor_x + pw <= board.width + 1e-9
        fits_height = ph <= shelf.height + 1e-9
        if fits_width and fits_height:
            placement = Placement(piece.id, sheet_index, shelf.cursor_x, shelf.y, pw, ph, rotated)
            shelf.cursor_x += pw + kerf
            return placement
    return None


def open_new_shelf(
    piece: Piece, board: Board, shelves: list[Shelf], sheet_index: int, kerf: float,
) -> Placement | None:
    """Deschide un raft nou sub ultimul raft și pune piesa la începutul lui."""
    if shelves:
        last = shelves[-1]
        new_y = last.y + last.height + kerf
    else:
        new_y = 0.0

    for pw, ph, rotated in orientations(piece):
        if pw <= board.width + 1e-9 and new_y + ph <= board.height + 1e-9:
            shelves.append(Shelf(y=new_y, height=ph, cursor_x=pw + kerf))
            return Placement(piece.id, sheet_index, 0.0, new_y, pw, ph, rotated)
    return None
