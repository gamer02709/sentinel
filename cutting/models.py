"""
Modele de date pentru optimizarea tăierii plăcilor 2D.

Toate dimensiunile sunt în milimetri.
Originea: colțul stânga-sus al plăcii, x spre dreapta, y în jos.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Board:
    """Placă disponibilă din stoc (MDF, PAL etc.)."""

    width: float          # lățime (mm)
    height: float         # înălțime (mm)
    quantity: int = 0     # câte plăci de acest tip sunt în stoc (0 = nelimitat)
    cost_per_m2: float = 0.0  # cost per metru pătrat (opțional)
    label: str = ""       # etichetă opțională, ex: "PAL Alb 18mm"

    @property
    def area_m2(self) -> float:
        """Suprafața plăcii în m²."""
        return self.width * self.height / 1_000_000

    @property
    def cost(self) -> float:
        """Costul unei plăci întregi."""
        return self.area_m2 * self.cost_per_m2

    def display_name(self) -> str:
        """Nume afișat: eticheta (dacă există) sau dimensiunile."""
        size = f"{self.width:g}×{self.height:g}"
        return f"{self.label} ({size})" if self.label else size


@dataclass
class Piece:
    """Piesă care trebuie decupată."""

    id: str               # identificator unic
    width: float          # lățime (mm)
    height: float         # înălțime (mm)
    quantity: int = 1     # câte bucăți din această piesă sunt necesare
    can_rotate: bool = True   # dacă piesa poate fi rotită cu 90°
    label: str = ""       # etichetă opțională, ex: "Ușă dulap"


@dataclass
class Placement:
    """Amplasarea unei piese pe o placă."""

    piece_id: str         # id-ul piesei originale
    board_index: int      # indexul plăcii pe care e plasată (0-based)
    x: float              # coordonata x a colțului stânga-sus (mm)
    y: float              # coordonata y a colțului stânga-sus (mm)
    width: float          # lățime după eventuala rotire (mm)
    height: float         # înălțime după eventuala rotire (mm)
    rotated: bool = False # True dacă piesa a fost rotită cu 90°


@dataclass
class Solution:
    """Rezultatul complet al unui algoritm de optimizare."""

    placements: list[Placement] = field(default_factory=list)
    unplaced: list[str] = field(default_factory=list)  # id-urile pieselor care nu au încăput
    # Plăcile folosite, în ordine: sheets[i] este tipul plăcii cu board_index == i
    sheets: list[Board] = field(default_factory=list)
    algorithm_name: str = ""    # numele algoritmului folosit
    elapsed_ms: float = 0.0    # timpul de execuție (milisecunde)

    @property
    def boards_used(self) -> int:
        """Câte plăci au fost folosite."""
        return len(self.sheets)


def as_board_list(boards: Board | list[Board]) -> list[Board]:
    """Acceptă o singură placă sau o listă de plăci și întoarce mereu o listă."""
    if isinstance(boards, Board):
        return [boards]
    return list(boards)


def base_piece_id(expanded_id: str) -> str:
    """Id-ul piesei originale: 'P1_3' -> 'P1' (sufixul _N vine din cantitate)."""
    return expanded_id.rsplit("_", 1)[0] if "_" in expanded_id else expanded_id
