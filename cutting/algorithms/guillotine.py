"""
Algoritmul Guillotine — Best Short Side Fit cu tăieturi guillotine.

Ideea:
1. Placa începe ca un singur dreptunghi liber.
2. Pentru fiecare piesă, caută dreptunghiul liber în care încape cel mai bine
   (criteriu: Best Short Side Fit — minimizează latura scurtă rămasă).
3. Când o piesă e plasată, dreptunghiul liber e împărțit în DOUĂ
   prin tăieturi guillotine (tăieturi de la margine la margine):
   - Regula de split: împarte pe axa pe care rămâne mai puțin spațiu.
4. Piesele prea mari merg în `unplaced`.

Avantaje: Tăieturile sunt realizabile practic (guillotine = de la o margine la alta).
Dezavantaje: Spațiul e fragmentat de tăieturile drepte.
"""

from __future__ import annotations

import time
from dataclasses import dataclass

from ..models import Board, Piece, Placement, Solution
from .base import BaseSolver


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

    def solve(
        self,
        board: Board,
        pieces: list[Piece],
        kerf: float = 0.0,
    ) -> Solution:
        """Rezolvă problema de tăiere 2D cu algoritmul Guillotine."""
        start = time.perf_counter()

        # Pas 1: Expandăm piesele
        all_pieces = self._expand_pieces(pieces)

        # Pas 2: Sortăm descrescător după arie (piesele mari primele)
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
                result = self._find_best_fit(piece, free_rects, kerf)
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

                    # Split guillotine
                    new_rects = self._guillotine_split(rect, pw, ph, kerf)
                    free_rects.pop(rect_idx)
                    free_rects.extend(new_rects)

                    placed = True
                    break

            if not placed:
                # Placă nouă
                new_free = [
                    _FreeRect(x=0, y=0, width=board.width, height=board.height)
                ]
                result = self._find_best_fit(piece, new_free, kerf)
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

                    new_rects = self._guillotine_split(rect, pw, ph, kerf)
                    new_free.pop(rect_idx)
                    new_free.extend(new_rects)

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

        candidates = [(piece.width, piece.height, False)]
        if piece.can_rotate:
            candidates.append((piece.height, piece.width, True))

        for i, rect in enumerate(free_rects):
            for pw, ph, rotated in candidates:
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
