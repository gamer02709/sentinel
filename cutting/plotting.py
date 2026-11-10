"""
Vizualizare matplotlib pentru planurile de tăiere și comparații.

Toate funcțiile returnează un obiect Figure, nu apelează plt.show().
Backend-ul se setează la "Agg" (non-interactiv) automat.
"""

from __future__ import annotations

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.figure import Figure

from .models import Board, Placement, Solution
from .metrics import compute_metrics, per_board_utilization, Metrics


# Paletă de culori stabile per piece_id (hash-based)
_COLORS = [
    "#3B82F6", "#EF4444", "#10B981", "#F59E0B", "#8B5CF6",
    "#EC4899", "#06B6D4", "#84CC16", "#F97316", "#6366F1",
    "#14B8A6", "#E11D48", "#A855F7", "#0EA5E9", "#D946EF",
]


def _color_for_piece(piece_id: str) -> str:
    """Returnează o culoare stabilă pentru un piece_id."""
    # Extragem id-ul de bază (fără sufixul _N)
    base_id = piece_id.rsplit("_", 1)[0] if "_" in piece_id else piece_id
    idx = hash(base_id) % len(_COLORS)
    return _COLORS[idx]


def plot_board(
    board: Board,
    placements: list[Placement],
    board_index: int,
    utilization_percent: float,
) -> Figure:
    """Desenează planul de tăiere al unei singure plăci.

    Args:
        board: placa.
        placements: piesele plasate pe această placă.
        board_index: indexul plăcii (pentru titlu).
        utilization_percent: procentul de utilizare al plăcii.

    Returns:
        Obiect matplotlib Figure.
    """
    # Calculăm dimensiunea figurii proporțional (max 12 inch pe latura mare)
    max_dim = max(board.width, board.height)
    scale = min(12 / max_dim, 0.01)  # max 12 inch
    fig_w = max(board.width * scale, 4)
    fig_h = max(board.height * scale, 3)

    fig, ax = plt.subplots(1, 1, figsize=(fig_w, fig_h + 0.5))

    # Factori de conversie: mm din date → inch pe figură
    mm_to_inch_x = fig_w / board.width
    mm_to_inch_y = fig_h / board.height

    # Conturul plăcii
    board_rect = patches.Rectangle(
        (0, 0), board.width, board.height,
        linewidth=2, edgecolor="black", facecolor="#F3F4F6",
    )
    ax.add_patch(board_rect)

    # Piesele
    for p in placements:
        color = _color_for_piece(p.piece_id)

        # Hașură pentru piesele rotite
        hatch = "///" if p.rotated else None

        rect = patches.Rectangle(
            (p.x, p.y), p.width, p.height,
            linewidth=1.5, edgecolor="black", facecolor=color,
            alpha=0.7, hatch=hatch,
        )
        ax.add_patch(rect)

        # Etichetă în centrul piesei (dacă încape)
        base_id = p.piece_id.rsplit("_", 1)[0] if "_" in p.piece_id else p.piece_id
        label = f"{base_id}\n{p.width:.0f}x{p.height:.0f}"

        # Calculăm dimensiunea piesei in inch pe figură
        piece_w_inches = p.width * mm_to_inch_x
        piece_h_inches = p.height * mm_to_inch_y
        min_inches = min(piece_w_inches, piece_h_inches)

        # Font proportional cu piesa, dar limitat intre 5pt si 9pt
        font_size = max(5, min(9, min_inches * 10))

        # Afișăm doar dacă piesa e destul de mare (~0.5 inch pe figură)
        if min_inches >= 0.45:
            ax.text(
                p.x + p.width / 2, p.y + p.height / 2,
                label, ha="center", va="center",
                fontsize=font_size, fontweight="bold",
                color="white",
            )

    ax.set_xlim(0, board.width)
    ax.set_ylim(0, board.height)
    ax.invert_yaxis()  # Originea sus-stânga
    ax.set_aspect("equal")
    ax.set_xlabel("Lățime (mm)")
    ax.set_ylabel("Înălțime (mm)")
    ax.set_title(
        f"Placă #{board_index + 1}  —  Utilizare: {utilization_percent:.1f}%",
        fontsize=13, fontweight="bold",
    )

    fig.tight_layout()
    return fig


def plot_solution(solution: Solution, board: Board) -> list[Figure]:
    """Desenează planul de tăiere pentru fiecare placă din soluție.

    Returns:
        O listă de figuri matplotlib (una per placă).
    """
    utils = per_board_utilization(solution, board)
    figs: list[Figure] = []

    # Grupăm piesele pe plăci
    by_board: dict[int, list[Placement]] = {}
    for p in solution.placements:
        by_board.setdefault(p.board_index, []).append(p)

    for idx in range(solution.boards_used):
        board_placements = by_board.get(idx, [])
        util = utils[idx] if idx < len(utils) else 0.0
        fig = plot_board(board, board_placements, idx, util)
        figs.append(fig)

    return figs


def plot_comparison_utilization(results: list[dict]) -> Figure:
    """Grafic de comparație: utilizare (%) per algoritm.

    Args:
        results: listă de dicts cu cheile 'algorithm' și 'metrics' (Metrics).

    Returns:
        Obiect matplotlib Figure.
    """
    names = [r["algorithm"] for r in results]
    utils = [r["metrics"].utilization_percent for r in results]

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(names, utils, color=_COLORS[:len(names)], edgecolor="black")

    # Valori pe bare
    for bar, val in zip(bars, utils):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
            f"{val:.1f}%", ha="center", va="bottom", fontweight="bold",
        )

    ax.set_ylabel("Utilizare (%)")
    ax.set_title("Comparație algoritmi — Grad de utilizare", fontweight="bold")
    ax.set_ylim(0, 105)
    fig.tight_layout()
    return fig


def plot_comparison_boards(results: list[dict]) -> Figure:
    """Grafic de comparație: număr de plăci per algoritm."""
    names = [r["algorithm"] for r in results]
    boards = [r["metrics"].boards_used for r in results]

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(names, boards, color=_COLORS[:len(names)], edgecolor="black")

    for bar, val in zip(bars, boards):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
            str(val), ha="center", va="bottom", fontweight="bold",
        )

    ax.set_ylabel("Număr de plăci")
    ax.set_title("Comparație algoritmi — Plăci folosite", fontweight="bold")
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    fig.tight_layout()
    return fig


def plot_comparison_time(results: list[dict]) -> Figure:
    """Grafic de comparație: timp de execuție per algoritm."""
    names = [r["algorithm"] for r in results]
    times = [r["metrics"].elapsed_ms for r in results]

    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(names, times, color=_COLORS[:len(names)], edgecolor="black")

    for bar, val in zip(bars, times):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.01,
            f"{val:.2f}ms", ha="center", va="bottom", fontweight="bold",
        )

    ax.set_ylabel("Timp (ms)")
    ax.set_title("Comparație algoritmi — Timp de execuție", fontweight="bold")
    fig.tight_layout()
    return fig
