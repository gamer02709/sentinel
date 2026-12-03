"""
Validarea corectitudinii unei soluții de tăiere.

Verifică:
0. Plăcile folosite provin din stoc și nu se depășește cantitatea disponibilă.
1. Nicio piesă nu iese din limitele plăcii.
2. Nicio suprapunere între piese de pe aceeași placă.
3. Toate piesele apar fie plasate, fie în lista unplaced.
4. Cantitățile corespund cu cererea inițială.
"""

from __future__ import annotations

from .models import Board, Piece, Placement, Solution, as_board_list


class ValidationError(Exception):
    """Eroare de validare a soluției."""


def validate_solution(
    solution: Solution,
    boards: Board | list[Board],
    pieces: list[Piece],
    kerf: float = 0.0,
) -> list[str]:
    """Validează o soluție și returnează lista de erori găsite.

    Args:
        solution: soluția de validat.
        boards: placa sau lista tipurilor de plăci din stoc.
        pieces: lista de piese cerute.
        kerf: lățimea tăieturii (mm).

    Returns:
        O listă de mesaje de eroare. Lista goală = soluție corectă.
    """
    errors: list[str] = []
    stock = as_board_list(boards)

    # 0. Plăcile folosite trebuie să fie din stoc, fără a depăși cantitatea
    for sheet in solution.sheets:
        if not any(sheet is b for b in stock):
            errors.append(f"Placa {sheet.display_name()} nu face parte din stoc.")
    for b in stock:
        used = sum(1 for sheet in solution.sheets if sheet is b)
        if b.quantity > 0 and used > b.quantity:
            errors.append(
                f"Din placa {b.display_name()} s-au folosit {used} bucăți, "
                f"dar în stoc sunt doar {b.quantity}."
            )

    # 1. Verificăm că nicio piesă nu iese din placă
    for p in solution.placements:
        if p.board_index < 0 or p.board_index >= solution.boards_used:
            errors.append(
                f"Piesa {p.piece_id} este pe placa {p.board_index}, "
                f"dar doar {solution.boards_used} plăci sunt folosite."
            )
            continue

        board = solution.sheets[p.board_index]
        if p.x < -1e-9 or p.y < -1e-9:
            errors.append(
                f"Piesa {p.piece_id} are coordonate negative: ({p.x}, {p.y})."
            )

        if p.x + p.width > board.width + 1e-9:
            errors.append(
                f"Piesa {p.piece_id} depășește lățimea plăcii: "
                f"x={p.x} + w={p.width} = {p.x + p.width} > {board.width}."
            )

        if p.y + p.height > board.height + 1e-9:
            errors.append(
                f"Piesa {p.piece_id} depășește înălțimea plăcii: "
                f"y={p.y} + h={p.height} = {p.y + p.height} > {board.height}."
            )

    # 1b. Nicio placă folosită nu are voie să fie goală
    used_indexes = {p.board_index for p in solution.placements}
    for idx in range(solution.boards_used):
        if idx not in used_indexes:
            errors.append(f"Placa {idx + 1} este numărată ca folosită, dar e goală.")

    # 2. Verificăm suprapunerile (pe aceeași placă)
    by_board: dict[int, list[Placement]] = {}
    for p in solution.placements:
        by_board.setdefault(p.board_index, []).append(p)

    for board_idx, placements in by_board.items():
        for i in range(len(placements)):
            for j in range(i + 1, len(placements)):
                a = placements[i]
                b = placements[j]
                if _rects_overlap(a, b):
                    errors.append(
                        f"Suprapunere pe placa {board_idx}: "
                        f"{a.piece_id} ({a.x},{a.y},{a.width},{a.height}) și "
                        f"{b.piece_id} ({b.x},{b.y},{b.width},{b.height})."
                    )

    # 3. Verificăm că toate piesele sunt contabilizate
    #    Expandăm piesele conform cantităților
    expected_ids: dict[str, int] = {}
    for piece in pieces:
        for i in range(piece.quantity):
            pid = f"{piece.id}_{i}"
            expected_ids[pid] = expected_ids.get(pid, 0) + 1

    placed_ids: dict[str, int] = {}
    for p in solution.placements:
        placed_ids[p.piece_id] = placed_ids.get(p.piece_id, 0) + 1

    unplaced_ids: dict[str, int] = {}
    for uid in solution.unplaced:
        unplaced_ids[uid] = unplaced_ids.get(uid, 0) + 1

    # Fiecare id cerut trebuie să apară exact o dată (plasat sau neplasat)
    all_accounted: dict[str, int] = {}
    for pid, cnt in placed_ids.items():
        all_accounted[pid] = all_accounted.get(pid, 0) + cnt
    for uid, cnt in unplaced_ids.items():
        all_accounted[uid] = all_accounted.get(uid, 0) + cnt

    for pid, expected_count in expected_ids.items():
        actual_count = all_accounted.get(pid, 0)
        if actual_count != expected_count:
            errors.append(
                f"Piesa {pid}: așteptat {expected_count}, "
                f"dar găsit {actual_count} (plasate + neplasate)."
            )

    # Piese în soluție care nu erau cerute
    for pid in all_accounted:
        if pid not in expected_ids:
            errors.append(f"Piesa {pid} apare în soluție dar nu era cerută.")

    return errors


def _rects_overlap(a: Placement, b: Placement) -> bool:
    """Verifică dacă două dreptunghiuri se suprapun (strict)."""
    # Dacă unul este complet la stânga/dreapta/sus/jos celuilalt, NU se suprapun
    eps = 1e-9
    if a.x + a.width <= b.x + eps:
        return False
    if b.x + b.width <= a.x + eps:
        return False
    if a.y + a.height <= b.y + eps:
        return False
    if b.y + b.height <= a.y + eps:
        return False
    return True
