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

import time
from dataclasses import dataclass

from ..models import Board, Piece, Placement, Solution
from .base import BaseSolver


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

    def solve(
        self,
        board: Board,
        pieces: list[Piece],
        kerf: float = 0.0,
    ) -> Solution:
        """Rezolvă problema de tăiere 2D cu algoritmul MaxRects."""
        start = time.perf_counter()

        # Pas 1: Expandăm piesele
        all_pieces = self._expand_pieces(pieces)

        # Pas 2: Sortăm descrescător după arie
        all_pieces.sort(key=lambda p: p.width * p.height, reverse=True)

        placements: list[Placement] = []
        unplaced: list[str] = []

        # Lista de dreptunghiuri libere per placă
        boards_free: list[list[_FreeRect]] = [
            [_FreeRect(x=0, y=0, width=board.width, height=board.height)]
        ]

        for piece in all_pieces:
            placed = False

            # Caută cel mai bun dreptunghi liber pe toate plăcile
            for board_idx, free_rects in enumerate(boards_free):
                result = self._find_best_fit(piece, free_rects)
                if result is not None:
                    rect_idx, pw, ph, rotated = result
                    rect = free_rects[rect_idx]

                    placements.append(Placement(
                        piece_id=piece.id,
                        board_index=board_idx,
                        x=rect.x,
                        y=rect.y,
                        width=pw,
                        height=ph,
                        rotated=rotated,
                    ))

                    # Spargem toate dreptunghiurile libere care se intersectează
                    px, py = rect.x, rect.y
                    self._split_free_rects(free_rects, px, py, pw, ph, kerf)

                    # Eliminăm dreptunghiurile conținute de altele
                    self._prune_free_rects(free_rects)

                    placed = True
                    break

            if not placed:
                # Placă nouă
                new_free = [
                    _FreeRect(x=0, y=0, width=board.width, height=board.height)
                ]
                result = self._find_best_fit(piece, new_free)
                if result is not None:
                    rect_idx, pw, ph, rotated = result
                    rect = new_free[rect_idx]

                    boards_free.append(new_free)
                    board_idx = len(boards_free) - 1

                    placements.append(Placement(
                        piece_id=piece.id,
                        board_index=board_idx,
                        x=rect.x,
                        y=rect.y,
                        width=pw,
                        height=ph,
                        rotated=rotated,
                    ))

                    px, py = rect.x, rect.y
                    self._split_free_rects(new_free, px, py, pw, ph, kerf)
                    self._prune_free_rects(new_free)

                    placed = True

            if not placed:
                unplaced.append(piece.id)

        elapsed = (time.perf_counter() - start) * 1000

        return Solution(
            placements=placements,
            unplaced=unplaced,
            boards_used=len(boards_free),
            algorithm_name=self.name,
            elapsed_ms=elapsed,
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

        candidates = [(piece.width, piece.height, False)]
        if piece.can_rotate:
            candidates.append((piece.height, piece.width, True))

        for i, rect in enumerate(free_rects):
            for pw, ph, rotated in candidates:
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
