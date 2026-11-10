"""
Interfața comună pentru toți algoritmii de optimizare 2D.

Fiecare algoritm trebuie să implementeze funcția `solve()` cu aceeași
semnătură, pentru a fi comparabili.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Board, Piece, Solution


class BaseSolver(ABC):
    """Clasă de bază abstractă pentru algoritmii de tăiere 2D."""

    # Numele algoritmului (trebuie suprascris în subclasă)
    name: str = "Base"

    @abstractmethod
    def solve(
        self,
        board: Board,
        pieces: list[Piece],
        kerf: float = 0.0,
    ) -> Solution:
        """Rezolvă problema de bin packing 2D.

        Args:
            board: placa disponibilă (se pot folosi mai multe identice).
            pieces: lista de piese de decupat (cu quantity).
            kerf: lățimea tăieturii (mm), adăugată la fiecare tăietură.

        Returns:
            Un obiect Solution cu piesele amplasate, cele neplasate,
            numărul de plăci folosite și timpul de execuție.
        """

    def _expand_pieces(self, pieces: list[Piece]) -> list[Piece]:
        """Expandează piesele pe baza cantității.

        Fiecare piesă cu quantity=N devine N piese individuale cu
        id-ul '{id_original}_{index}'.

        Args:
            pieces: lista de piese cu quantity >= 1.

        Returns:
            Lista expandată de piese, fiecare cu quantity=1.
        """
        expanded: list[Piece] = []
        for piece in pieces:
            for i in range(piece.quantity):
                expanded.append(
                    Piece(
                        id=f"{piece.id}_{i}",
                        width=piece.width,
                        height=piece.height,
                        quantity=1,
                        can_rotate=piece.can_rotate,
                        label=piece.label or piece.id,
                    )
                )
        return expanded
