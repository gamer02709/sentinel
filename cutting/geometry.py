"""
Geometrie simplă cu dreptunghiuri libere.

Folosită de algoritmul MaxRects (spațiul liber de pe o placă) și de
căutarea resturilor reutilizabile (`offcuts.py`).

Ideea „dreptunghiurilor libere maximale": spațiul liber de pe placă este
descris ca o listă de dreptunghiuri care se pot suprapune între ele;
fiecare este cât se poate de mare (nu poate fi extins în nicio direcție).
"""

from __future__ import annotations

from dataclasses import dataclass

EPS = 1e-9


@dataclass
class FreeRect:
    """Un dreptunghi liber pe o placă (mm, originea sus-stânga)."""

    x: float
    y: float
    width: float
    height: float

    @property
    def area(self) -> float:
        """Aria în mm²."""
        return self.width * self.height


def subtract_area(
    free_rects: list[FreeRect], x1: float, y1: float, x2: float, y2: float,
) -> None:
    """Scoate zona ocupată [x1, x2] × [y1, y2] din lista de dreptunghiuri libere.

    Fiecare dreptunghi liber care se suprapune cu zona e înlocuit cu până la
    4 bucăți maximale: partea din stânga, din dreapta, de sus și de jos.
    Lista se modifică pe loc.
    """
    i = 0
    while i < len(free_rects):
        rect = free_rects[i]
        rx2 = rect.x + rect.width
        ry2 = rect.y + rect.height

        # Nu se intersectează → îl păstrăm
        if (x1 >= rx2 - EPS or x2 <= rect.x + EPS
                or y1 >= ry2 - EPS or y2 <= rect.y + EPS):
            i += 1
            continue

        # Se intersectează → îl scoatem și adăugăm bucățile rămase
        free_rects.pop(i)

        if x1 > rect.x + EPS:      # stânga: de la rect.x la x1
            free_rects.append(FreeRect(rect.x, rect.y, x1 - rect.x, rect.height))
        if x2 < rx2 - EPS:         # dreapta: de la x2 la rx2
            free_rects.append(FreeRect(x2, rect.y, rx2 - x2, rect.height))
        if y1 > rect.y + EPS:      # sus: de la rect.y la y1
            free_rects.append(FreeRect(rect.x, rect.y, rect.width, y1 - rect.y))
        if y2 < ry2 - EPS:         # jos: de la y2 la ry2
            free_rects.append(FreeRect(rect.x, y2, rect.width, ry2 - y2))

        # Nu incrementăm i: pe poziția i a venit acum alt element


def prune_contained(free_rects: list[FreeRect]) -> None:
    """Elimină dreptunghiurile complet conținute în altele (lista se modifică pe loc)."""
    i = 0
    while i < len(free_rects):
        a = free_rects[i]
        contained = any(
            j != i
            and a.x >= b.x - EPS
            and a.y >= b.y - EPS
            and a.x + a.width <= b.x + b.width + EPS
            and a.y + a.height <= b.y + b.height + EPS
            for j, b in enumerate(free_rects)
        )
        if contained:
            free_rects.pop(i)
        else:
            i += 1
