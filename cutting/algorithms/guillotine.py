"""
Algoritmul Guillotine — Best Short Side Fit cu tăieturi guillotine.

Ideea:
1. Placa începe ca un singur dreptunghi liber.
2. Pentru fiecare piesă, caută dreptunghiul liber în care încape cel mai bine
   (criteriu: Best Short Side Fit — minimizează latura scurtă rămasă).
3. Când o piesă e plasată, dreptunghiul liber e împărțit în DOUĂ
   prin tăieturi guillotine (tăieturi de la margine la margine):
   - Regula de split: împarte pe axa pe care rămâne mai puțin spațiu.
4. Dacă piesa nu încape pe nicio placă începută, se ia o placă nouă din stoc;
   dacă nu încape pe nicio placă din stoc, merge în `unplaced`.

Avantaje: Tăieturile sunt realizabile practic (guillotine = de la o margine la alta).
Dezavantaje: Spațiul e fragmentat de tăieturile drepte.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..models import Board, Piece, Placement
from .base import BaseSolver, orientations


@dataclass
class _FreeRect:
    """Un dreptunghi liber pe o placă."""

    x: float
    y: float
    width: float
    height: float


class GuillotineSolver(BaseSolver):
    """Guillotine — Best Short Side Fit cu split rule."""

    name = "Guillotine"

    @staticmethod
    def sort_key(piece: Piece) -> float:
        """Descrescător după arie (piesele mari primele)."""
        return piece.width * piece.height

    def _new_sheet_state(self, board: Board) -> list[_FreeRect]:
        """Placa goală = un singur dreptunghi liber, cât toată placa."""
        return [_FreeRect(x=0, y=0, width=board.width, height=board.height)]

    def _place_on_sheet(
        self, piece: Piece, board: Board, free_rects: list[_FreeRect],
        sheet_index: int, kerf: float,
    ) -> Placement | None:
        """Pune piesa în cel mai potrivit dreptunghi liber, apoi îl taie în două."""
        result = self._find_best_fit(piece, free_rects, kerf)
        if result is None:
            return None

        rect_idx, pw, ph, rotated = result
        rect = free_rects.pop(rect_idx)
        free_rects.extend(self._guillotine_split(rect, pw, ph, kerf))
        return Placement(
            piece_id=piece.id,
            board_index=sheet_index,
            x=rect.x,
            y=rect.y,
            width=pw,
            height=ph,
            rotated=rotated,
        )

    def _find_best_fit(
        self,
        piece: Piece,
        free_rects: list[_FreeRect],
        kerf: float,
    ) -> tuple[int, float, float, bool] | None:
        """Caută cel mai bun dreptunghi liber (Best Short Side Fit).

        Returnează (index, pw, ph, rotated) sau None.
        """
        best_idx = -1
        best_short_side = float("inf")
        best_pw = 0.0
        best_ph = 0.0
        best_rotated = False

        for i, rect in enumerate(free_rects):
            for pw, ph, rotated in orientations(piece):
                if pw <= rect.width + 1e-9 and ph <= rect.height + 1e-9:
                    # Calculăm latura scurtă rămasă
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

    def _guillotine_split(
        self,
        rect: _FreeRect,
        pw: float,
        ph: float,
        kerf: float,
    ) -> list[_FreeRect]:
        """Împarte dreptunghiul liber în două după plasarea piesei.

        Regula de split: împarte pe axa pe care rămâne mai mult spațiu.
        Asta minimizează fragmentarea.
        """
        result: list[_FreeRect] = []

        remaining_w = rect.width - pw - kerf
        remaining_h = rect.height - ph - kerf

        if remaining_w > remaining_h:
            # Split vertical: dreptunghiul din dreapta ia toată înălțimea
            # Dreptunghiul de sub piesă (doar pe lățimea piesei)
            if remaining_h + kerf > 1e-9:
                result.append(_FreeRect(
                    x=rect.x,
                    y=rect.y + ph + kerf,
                    width=pw,
                    height=rect.height - ph - kerf,
                ))
            # Dreptunghiul din dreapta (toată înălțimea)
            if remaining_w + kerf > 1e-9:
                result.append(_FreeRect(
                    x=rect.x + pw + kerf,
                    y=rect.y,
                    width=rect.width - pw - kerf,
                    height=rect.height,
                ))
        else:
            # Split orizontal: dreptunghiul de jos ia toată lățimea
            # Dreptunghiul din dreapta (doar pe înălțimea piesei)
            if remaining_w + kerf > 1e-9:
                result.append(_FreeRect(
                    x=rect.x + pw + kerf,
                    y=rect.y,
                    width=rect.width - pw - kerf,
                    height=ph,
                ))
            # Dreptunghiul de sub piesă (toată lățimea)
            if remaining_h + kerf > 1e-9:
                result.append(_FreeRect(
                    x=rect.x,
                    y=rect.y + ph + kerf,
                    width=rect.width,
                    height=rect.height - ph - kerf,
                ))

        return result
