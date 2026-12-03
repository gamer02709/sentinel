"""
Algoritmul MaxRects — Best Short Side Fit.

Ideea:
1. Placa începe ca un singur dreptunghi liber.
2. Pentru fiecare piesă, caută dreptunghiul liber cu cel mai bun fit
   (Best Short Side Fit — minimizează latura scurtă rămasă).
3. După plasare, dreptunghiul liber e împărțit în DOUĂ dreptunghiuri
   maximale (care se pot suprapune între ele).
4. Se elimină dreptunghiurile libere care sunt complet conținute de altele.

Diferența față de Guillotine: MaxRects menține dreptunghiuri maximale
care se pot suprapune, ceea ce permite o utilizare mai bună a spațiului.

Avantaje: Rezultate foarte bune, aproape de optim pentru multe cazuri.
Dezavantaje: Mai lent (O(n²) per plasare), tăieturile nu sunt neapărat guillotine.
"""

from __future__ import annotations

from ..models import Board, Piece, Placement
from ..geometry import FreeRect, prune_contained, subtract_area
from .base import BaseSolver, orientations


class MaxRectsSolver(BaseSolver):
    """MaxRects — Best Short Side Fit."""

    name = "MaxRects"

    @staticmethod
    def sort_key(piece: Piece) -> float:
        """Descrescător după arie (piesele mari primele)."""
        return piece.width * piece.height

    def _new_sheet_state(self, board: Board) -> list[FreeRect]:
        """Placa goală = un singur dreptunghi liber, cât toată placa."""
        return [FreeRect(x=0, y=0, width=board.width, height=board.height)]

    def _place_on_sheet(
        self, piece: Piece, board: Board, free_rects: list[FreeRect],
        sheet_index: int, kerf: float,
    ) -> Placement | None:
        """Pune piesa în cel mai potrivit dreptunghi liber și actualizează lista."""
        result = self._find_best_fit(piece, free_rects)
        if result is None:
            return None

        rect_idx, pw, ph, rotated = result
        rect = free_rects[rect_idx]
        px, py = rect.x, rect.y

        # Scoatem zona piesei (+ kerf la dreapta și jos) din toate dreptunghiurile libere
        subtract_area(free_rects, px, py, px + pw + kerf, py + ph + kerf)
        # Eliminăm dreptunghiurile conținute în altele
        prune_contained(free_rects)

        return Placement(
            piece_id=piece.id,
            board_index=sheet_index,
            x=px,
            y=py,
            width=pw,
            height=ph,
            rotated=rotated,
        )

    def _find_best_fit(
        self,
        piece: Piece,
        free_rects: list[FreeRect],
    ) -> tuple[int, float, float, bool] | None:
        """Caută cel mai bun dreptunghi liber (Best Short Side Fit)."""
        best_idx = -1
        best_short_side = float("inf")
        best_pw = 0.0
        best_ph = 0.0
        best_rotated = False

        for i, rect in enumerate(free_rects):
            for pw, ph, rotated in orientations(piece):
                if pw <= rect.width + 1e-9 and ph <= rect.height + 1e-9:
                    leftover_w = rect.width - pw
                    leftover_h = rect.height - ph
                    short_side = min(leftover_w, leftover_h)

                    if short_side < best_short_side:
                        best_short_side = short_side
                        best_idx = i
                        best_pw = pw
                        best_ph = ph
                        best_rotated = rotated

        if best_idx >= 0:
            return (best_idx, best_pw, best_ph, best_rotated)
        return None
