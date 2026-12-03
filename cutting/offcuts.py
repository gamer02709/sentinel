"""
Resturi reutilizabile — ce se poate păstra din materialul rămas.

După tăiere, suprafața neocupată de piese se împarte în:
- rest reutilizabil: dreptunghiuri destul de mari ca să fie folosite la o
  comandă viitoare (ambele laturi >= `min_side`, implicit 200 mm);
- deșeu real: tot restul (fâșii înguste, colțuri mici, tăieturile de kerf).

Cum găsim resturile pe o placă (funcționează la fel pentru orice algoritm):
1. Calculăm spațiul liber ca listă de dreptunghiuri libere maximale.
   Fiecare piesă e „umflată" cu kerf pe toate laturile, pentru că între
   piesă și rest trebuie să treacă pânza fierăstrăului.
2. Alegem cel mai mare dreptunghi liber care are ambele laturi >= `min_side`.
3. Îl scoatem din spațiul liber (tot cu kerf în jurul lui) și repetăm pasul 2
   până nu mai găsim niciunul destul de mare.
Resturile obținute nu se suprapun nici cu piesele, nici între ele.
"""

from __future__ import annotations

from dataclasses import dataclass

from .geometry import EPS, FreeRect, prune_contained, subtract_area
from .models import Board, Placement, Solution

DEFAULT_MIN_SIDE = 200.0   # mm — sub această latură, bucata e considerată deșeu


@dataclass
class Offcut:
    """Un rest reutilizabil de pe o placă."""

    board_index: int   # placa pe care se află (0-based)
    x: float
    y: float
    width: float
    height: float

    @property
    def area_mm2(self) -> float:
        """Aria în mm²."""
        return self.width * self.height


@dataclass
class LeftoverSummary:
    """Cum se împarte materialul rămas (tot ce nu e piesă)."""

    leftover_mm2: float    # material rămas = suprafața plăcilor - suprafața pieselor
    reusable_mm2: float    # din care: resturi reutilizabile
    scrap_mm2: float       # din care: deșeu real
    offcut_count: int      # câte resturi reutilizabile


def free_space(board: Board, placements: list[Placement], kerf: float = 0.0) -> list[FreeRect]:
    """Spațiul liber de pe o placă, ca dreptunghiuri libere maximale."""
    free = [FreeRect(0, 0, board.width, board.height)]
    for p in placements:
        subtract_area(free, p.x - kerf, p.y - kerf, p.x + p.width + kerf, p.y + p.height + kerf)
        prune_contained(free)
    return free


def find_offcuts_on_board(
    board: Board,
    placements: list[Placement],
    board_index: int,
    kerf: float = 0.0,
    min_side: float = DEFAULT_MIN_SIDE,
) -> list[Offcut]:
    """Resturile reutilizabile de pe o singură placă (cele mai mari primele)."""
    free = free_space(board, placements, kerf)
    offcuts: list[Offcut] = []

    while True:
        # Pasul 2: candidați = dreptunghiuri cu ambele laturi destul de mari
        candidates = [r for r in free if min(r.width, r.height) >= min_side - EPS]
        if not candidates:
            break
        best = max(candidates, key=lambda r: r.area)
        offcuts.append(Offcut(board_index, best.x, best.y, best.width, best.height))

        # Pasul 3: restul ales nu mai e liber (nici fâșia de kerf din jurul lui)
        subtract_area(free, best.x - kerf, best.y - kerf,
                      best.x + best.width + kerf, best.y + best.height + kerf)
        prune_contained(free)

    return offcuts


def find_offcuts(
    solution: Solution, kerf: float = 0.0, min_side: float = DEFAULT_MIN_SIDE,
) -> list[Offcut]:
    """Resturile reutilizabile de pe toate plăcile folosite într-o soluție."""
    by_board: dict[int, list[Placement]] = {}
    for p in solution.placements:
        by_board.setdefault(p.board_index, []).append(p)

    offcuts: list[Offcut] = []
    for idx, board in enumerate(solution.sheets):
        offcuts.extend(find_offcuts_on_board(board, by_board.get(idx, []), idx, kerf, min_side))
    return offcuts


def summarize_leftover(solution: Solution, offcuts: list[Offcut]) -> LeftoverSummary:
    """Împarte materialul rămas în rest reutilizabil și deșeu real."""
    board_area = sum(b.width * b.height for b in solution.sheets)
    piece_area = sum(p.width * p.height for p in solution.placements)
    leftover = board_area - piece_area
    reusable = sum(o.area_mm2 for o in offcuts)
    return LeftoverSummary(
        leftover_mm2=round(leftover, 2),
        reusable_mm2=round(reusable, 2),
        scrap_mm2=round(leftover - reusable, 2),
        offcut_count=len(offcuts),
    )
