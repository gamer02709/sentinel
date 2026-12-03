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

from dataclasses import dataclass

from ..models import Board, Piece, Placement
from .base import BaseSolver, orientations


@dataclass
class _FreeRect:
    """Un dreptunghi liber maximal."""

    x: float
    y: float
    width: float
    height: float


class MaxRectsSolver(BaseSolver):
    """MaxRects — Best Short Side Fit."""

    name = "MaxRects"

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
        """Pune piesa în cel mai potrivit dreptunghi liber și actualizează lista."""
        result = self._find_best_fit(piece, free_rects)
        if result is None:
            return None

        rect_idx, pw, ph, rotated = result
        rect = free_rects[rect_idx]
        px, py = rect.x, rect.y

        # Spargem toate dreptunghiurile libere care se intersectează cu piesa
        self._split_free_rects(free_rects, px, py, pw, ph, kerf)
        # Eliminăm dreptunghiurile conținute în altele
        self._prune_free_rects(free_rects)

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
        free_rects: list[_FreeRect],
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

    def _split_free_rects(
        self,
        free_rects: list[_FreeRect],
        px: float,
        py: float,
        pw: float,
        ph: float,
        kerf: float,
    ) -> None:
        """Sparge dreptunghiurile libere care se intersectează cu piesa plasată.

        Fiecare dreptunghi liber care se suprapune cu piesa e înlocuit
        cu până la 4 sub-dreptunghiuri maximale.
        """
        # Zona ocupată de piesă (+ kerf)
        occ_x2 = px + pw + kerf
        occ_y2 = py + ph + kerf

        i = 0
        while i < len(free_rects):
            rect = free_rects[i]
            rx2 = rect.x + rect.width
            ry2 = rect.y + rect.height

            # Verificăm dacă se intersectează
            if (px >= rx2 - 1e-9 or occ_x2 <= rect.x + 1e-9
                    or py >= ry2 - 1e-9 or occ_y2 <= rect.y + 1e-9):
                i += 1
                continue

            # Se intersectează → eliminăm și adăugăm sub-dreptunghiuri
            free_rects.pop(i)

            # Stânga: de la rect.x la px
            if px > rect.x + 1e-9:
                free_rects.append(_FreeRect(
                    x=rect.x, y=rect.y,
                    width=px - rect.x, height=rect.height,
                ))

            # Dreapta: de la occ_x2 la rx2
            if occ_x2 < rx2 - 1e-9:
                free_rects.append(_FreeRect(
                    x=occ_x2, y=rect.y,
                    width=rx2 - occ_x2, height=rect.height,
                ))

            # Sus: de la rect.y la py
            if py > rect.y + 1e-9:
                free_rects.append(_FreeRect(
                    x=rect.x, y=rect.y,
                    width=rect.width, height=py - rect.y,
                ))

            # Jos: de la occ_y2 la ry2
            if occ_y2 < ry2 - 1e-9:
                free_rects.append(_FreeRect(
                    x=rect.x, y=occ_y2,
                    width=rect.width, height=ry2 - occ_y2,
                ))

            # Nu incrementăm i, pentru că am scos elementul curent

    def _prune_free_rects(self, free_rects: list[_FreeRect]) -> None:
        """Elimină dreptunghiurile care sunt complet conținute de altele."""
        i = 0
        while i < len(free_rects):
            j = 0
            removed = False
            while j < len(free_rects):
                if i == j:
                    j += 1
                    continue
                # Verificăm dacă free_rects[i] e conținut de free_rects[j]
                a = free_rects[i]
                b = free_rects[j]
                if (a.x >= b.x - 1e-9
                        and a.y >= b.y - 1e-9
                        and a.x + a.width <= b.x + b.width + 1e-9
                        and a.y + a.height <= b.y + b.height + 1e-9):
                    free_rects.pop(i)
                    removed = True
                    break
                j += 1
            if not removed:
                i += 1
