"""
Exemple de comenzi gata făcute, pentru butoanele „Încarcă exemplu” din pagină.

Sunt date realiste pentru o firmă de mobilă (dimensiuni în mm, PAL de 18 mm):
la prezentare nu mai trebuie tastate piesele, un clic încarcă stocul și
piesele în tabele. Rândurile au același format ca tabelele din formular
(text), deci pot fi modificate apoi în pagină ca orice alte date.

Piesele vizibile cu fibră (fronturi, laterale) au `can_rotate = False`,
ca desenul lemnului să rămână pe verticală.
"""

from __future__ import annotations


def _piece(pid: str, label: str, width: int, height: int, quantity: int, can_rotate: bool = True) -> dict:
    """Un rând din tabelul de piese."""
    return {
        "id": pid, "label": label, "width": str(width), "height": str(height),
        "quantity": str(quantity), "can_rotate": can_rotate,
    }


def _board(label: str, width: int, height: int, quantity: int | None, cost: float) -> dict:
    """Un rând din tabelul de plăci (quantity None = nelimitat)."""
    return {
        "label": label, "width": str(width), "height": str(height),
        "quantity": "" if quantity is None else str(quantity), "cost": f"{cost:g}",
    }


EXAMPLES = {
    "bucatarie": {
        "name": "Bucătărie",
        "description": "4 corpuri jos + 3 corpuri sus, cu fronturi",
        "stock": [
            _board("PAL Alb 18mm", 2800, 2070, None, 15),
        ],
        "pieces": [
            _piece("J1", "Laterală corp jos", 720, 560, 8, can_rotate=False),
            _piece("J2", "Fund corp jos", 564, 560, 4),
            _piece("J3", "Poliță corp jos", 564, 520, 4),
            _piece("J4", "Legătură sus", 564, 100, 8),
            _piece("S1", "Laterală corp sus", 720, 320, 6, can_rotate=False),
            _piece("S2", "Fund/capac corp sus", 564, 320, 6),
            _piece("S3", "Poliță corp sus", 564, 300, 3),
            _piece("F1", "Ușă", 716, 396, 8, can_rotate=False),
            _piece("F2", "Front sertar", 596, 176, 3, can_rotate=False),
        ],
    },
    "dulap": {
        "name": "Dulap",
        "description": "dulap cu 2 uși, 1200 × 2000 mm, din rest + placă nouă",
        "stock": [
            _board("Rest PAL Stejar", 2070, 1300, 1, 0),
            _board("PAL Stejar 18mm", 2800, 2070, None, 18),
        ],
        "pieces": [
            _piece("D1", "Laterală", 2000, 600, 2, can_rotate=False),
            _piece("D2", "Capac / fund", 1164, 600, 2),
            _piece("D3", "Despărțitor", 1928, 580, 1, can_rotate=False),
            _piece("D4", "Poliță", 560, 580, 6),
            _piece("D5", "Ușă", 1996, 596, 2, can_rotate=False),
            _piece("D6", "Plintă", 1164, 100, 1),
            _piece("D7", "Sertar - față", 550, 180, 4),
        ],
    },
    "comanda_mare": {
        "name": "Comandă mare",
        "description": "birouri + rafturi + noptiere, stoc cu resturi și plăci limitate",
        "stock": [
            _board("Rest PAL Alb", 1400, 900, 2, 0),
            _board("Rest PAL Alb", 900, 600, 3, 0),
            _board("PAL Alb 18mm", 2800, 2070, 4, 15),
            _board("PAL Alb 18mm (comandă)", 2800, 2070, None, 17),
        ],
        "pieces": [
            _piece("B1", "Blat birou", 1400, 700, 3, can_rotate=False),
            _piece("B2", "Laterală birou", 720, 680, 6, can_rotate=False),
            _piece("B3", "Panou spate birou", 1300, 400, 3),
            _piece("B4", "Corp sertare - laterală", 600, 500, 6),
            _piece("B5", "Front sertar", 396, 140, 9, can_rotate=False),
            _piece("R1", "Laterală raft", 1800, 300, 8, can_rotate=False),
            _piece("R2", "Poliță raft", 764, 300, 20),
            _piece("N1", "Laterală noptieră", 500, 400, 8),
            _piece("N2", "Blat noptieră", 450, 400, 4),
            _piece("N3", "Fund noptieră", 414, 380, 4),
            _piece("N4", "Front sertar noptieră", 446, 170, 8, can_rotate=False),
            _piece("X1", "Plintă", 764, 80, 10),
        ],
    },
}
