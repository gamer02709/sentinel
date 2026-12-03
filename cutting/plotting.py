"""
Vizualizare matplotlib pentru planurile de tăiere și comparații.

Toate funcțiile returnează un obiect Figure, nu apelează plt.show().
Backend-ul se setează la "Agg" (non-interactiv) automat.
"""

from __future__ import annotations

import zlib

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.figure import Figure

from .models import Board, Placement, Solution, base_piece_id
from .metrics import per_board_utilization


# ---- Stil comun ----
TEXT = "#1F2937"        # text principal
MUTED = "#6B7280"       # text secundar (axe, etichete)
EDGE = "#334155"        # contur piese
BOARD_FILL = "#EEF1F5"  # zona rămasă liberă pe placă

# Paletă de culori pentru piese (deschise, ca textul închis să se citească)
_COLORS = [
    "#8EC5FF", "#FFB86B", "#FF8A8A", "#7DDBC4", "#B7A3FF", "#FFD966",
    "#9FD47F", "#F7A1D4", "#7FC8E8", "#D9B38C", "#C3D17A", "#A3B3FF",
]

# Câte o culoare fixă pentru fiecare algoritm în graficele de comparație
_ALGO_COLORS = ["#94A3B8", "#60A5FA", "#34D399", "#F59E0B", "#A78BFA", "#F472B6"]


def _color_for_piece(piece_id: str) -> str:
    """Returnează o culoare stabilă pentru un piece_id.

    Folosim crc32 (nu hash()), pentru că hash() pe text dă alt rezultat
    la fiecare pornire a programului; crc32 dă mereu același număr.
    """
    idx = zlib.crc32(base_piece_id(piece_id).encode("utf-8")) % len(_COLORS)
    return _COLORS[idx]


def _style_axes(ax) -> None:
    """Aspect curat: fără chenar sus/dreapta, text gri, grilă discretă pe y."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#CBD5E1")
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.yaxis.label.set_color(MUTED)
    ax.xaxis.label.set_color(MUTED)


def plot_board(
    board: Board,
    placements: list[Placement],
    board_index: int,
    utilization_percent: float,
) -> Figure:
    """Desenează planul de tăiere al unei singure plăci.

    Args:
        board: placa (tipul ei, cu dimensiunile).
        placements: piesele plasate pe această placă.
        board_index: indexul plăcii (pentru titlu).
        utilization_percent: procentul de utilizare al plăcii.

    Returns:
        Obiect matplotlib Figure.
    """
    # Figura e proporțională cu placa: latura mare are 7 inch
    max_dim = max(board.width, board.height)
    fig_w = max(7 * board.width / max_dim, 3.5)
    fig_h = max(7 * board.height / max_dim, 2.5)

    fig, ax = plt.subplots(figsize=(fig_w, fig_h + 0.6))

    # Conturul plăcii (zona rămasă e gri deschis)
    ax.add_patch(patches.Rectangle(
        (0, 0), board.width, board.height,
        linewidth=2, edgecolor=TEXT, facecolor=BOARD_FILL, zorder=1,
    ))

    # Câți mm înseamnă un inch pe figură (pentru a decide dacă încape textul)
    mm_per_inch = max_dim / 7

    for p in placements:
        ax.add_patch(patches.Rectangle(
            (p.x, p.y), p.width, p.height,
            linewidth=0.8, edgecolor=EDGE,
            facecolor=_color_for_piece(p.piece_id),
            hatch="//" if p.rotated else None,   # piesele rotite sunt hașurate
            zorder=2,
        ))

        # Etichetă în centrul piesei, doar dacă piesa e destul de mare
        min_inches = min(p.width, p.height) / mm_per_inch
        if min_inches >= 0.35:
            font_size = max(6, min(10, min_inches * 9))
            label = f"{base_piece_id(p.piece_id)}\n{p.width:.0f}×{p.height:.0f}"
            if p.rotated:
                label += " ↻"
            ax.text(
                p.x + p.width / 2, p.y + p.height / 2, label,
                ha="center", va="center", fontsize=font_size,
                fontweight="bold", color=TEXT, zorder=3,
                bbox=dict(boxstyle="round,pad=0.2", facecolor="white",
                          edgecolor="none", alpha=0.75),
            )

    ax.set_xlim(0, board.width)
    ax.set_ylim(0, board.height)
    ax.invert_yaxis()  # Originea sus-stânga
    ax.set_aspect("equal")
    _style_axes(ax)
    ax.set_xlabel("Lățime (mm)", fontsize=9)
    ax.set_ylabel("Înălțime (mm)", fontsize=9)

    name = board.label or "Placă"
    ax.set_title(
        f"#{board_index + 1}  {name}  ·  {board.width:g}×{board.height:g} mm",
        loc="left", fontsize=11, fontweight="bold", color=TEXT,
    )
    ax.set_title(
        f"Utilizare {utilization_percent:.1f}%",
        loc="right", fontsize=11, fontweight="bold", color="#2563EB",
    )

    fig.tight_layout()
    return fig


def plot_solution(solution: Solution) -> list[Figure]:
    """Desenează planul de tăiere pentru fiecare placă din soluție.

    Returns:
        O listă de figuri matplotlib (una per placă folosită).
    """
    utils = per_board_utilization(solution)

    # Grupăm piesele pe plăci
    by_board: dict[int, list[Placement]] = {}
    for p in solution.placements:
        by_board.setdefault(p.board_index, []).append(p)

    return [
        plot_board(board, by_board.get(idx, []), idx, utils[idx])
        for idx, board in enumerate(solution.sheets)
    ]


def _comparison_bar_chart(
    results: list[dict], values: list[float], title: str, ylabel: str, fmt: str,
) -> Figure:
    """Grafic cu bare (câte una per algoritm), cu valoarea scrisă deasupra."""
    names = [r["algorithm"] for r in results]
    colors = [_ALGO_COLORS[i % len(_ALGO_COLORS)] for i in range(len(names))]

    fig, ax = plt.subplots(figsize=(6, 3.8))
    bars = ax.bar(names, values, color=colors, width=0.6, zorder=2)

    # Lăsăm 18% spațiu deasupra celei mai înalte bare, ca textul să nu atingă titlul
    top = max(values) if values and max(values) > 0 else 1
    ax.set_ylim(0, top * 1.18)

    for bar, val in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height() + top * 0.02,
            fmt.format(val), ha="center", va="bottom",
            fontsize=10, fontweight="bold", color=TEXT,
        )

    _style_axes(ax)
    ax.grid(axis="y", color="#E5E7EB", zorder=0)
    ax.set_ylabel(ylabel, fontsize=9)
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=TEXT, pad=12)
    fig.tight_layout()
    return fig


def plot_comparison_utilization(results: list[dict]) -> Figure:
    """Grafic de comparație: utilizare (%) per algoritm.

    Args:
        results: listă de dicts cu cheile 'algorithm' și 'metrics' (Metrics).
    """
    values = [r["metrics"].utilization_percent for r in results]
    fig = _comparison_bar_chart(results, values, "Grad de utilizare", "Utilizare (%)", "{:.1f}%")
    fig.axes[0].set_ylim(0, 110)
    return fig


def plot_comparison_boards(results: list[dict]) -> Figure:
    """Grafic de comparație: număr de plăci per algoritm."""
    values = [r["metrics"].boards_used for r in results]
    fig = _comparison_bar_chart(results, values, "Plăci folosite", "Număr de plăci", "{:.0f}")
    fig.axes[0].yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    return fig


def plot_comparison_time(results: list[dict]) -> Figure:
    """Grafic de comparație: timp de execuție per algoritm."""
    values = [r["metrics"].elapsed_ms for r in results]
    return _comparison_bar_chart(results, values, "Timp de execuție", "Timp (ms)", "{:.2f} ms")
