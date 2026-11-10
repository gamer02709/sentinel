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
    quantity: int = 1     # câte plăci identice sunt disponibile
    cost_per_m2: float = 0.0  # cost per metru pătrat (opțional)
    label: str = ""       # etichetă opțională, ex: "PAL Alb 18mm"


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
    boards_used: int = 0        # câte plăci au fost utilizate
    algorithm_name: str = ""    # numele algoritmului folosit
    elapsed_ms: float = 0.0    # timpul de execuție (milisecunde)
