"""
Vizualizare matplotlib pentru planurile de tăiere și comparații.

Toate funcțiile returnează un obiect Figure, nu apelează plt.show().
Backend-ul se setează la "Agg" (non-interactiv) automat.
"""

from __future__ import annotations

from collections.abc import Iterator

import textwrap
import zlib

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.figure import Figure

from .models import Board, Placement, Solution, base_piece_id
from .metrics import per_board_utilization
from .offcuts import Offcut


# ---- Stil comun ----
TEXT = "#2A324B"        # text principal
MUTED = "#5F6478"       # text secundar (axe, etichete)
EDGE = "#2A324B"        # contur piese
BOARD_FILL = "#E1E5EE"  # zona rămasă liberă pe placă (deșeu)
OFFCUT_FILL = "#DCEBE3"  # rest reutilizabil
OFFCUT_EDGE = "#3D7F63"

# Paletă de culori pentru piese: tonuri deschise, potolite, pornite de la paleta paginii
# (piersică #F7C59F, lavandă #C7CCDB), ca textul închis să se citească pe ele
_COLORS = [
    "#F7C59F", "#B9C3E3", "#E7B7B0", "#B5D3C7", "#D6C6E6", "#F1DDA8",
    "#A9C6DE", "#E9C9D6", "#C9D6A8", "#E3C2A2", "#BBD0E8", "#D3B9A8",
]

# Câte o culoare fixă pentru fiecare algoritm în graficele de comparație
# (verificată pentru daltonism: perechile vecine rămân distincte)
_ALGO_COLORS = ["#2E4A9E", "#D4733A", "#9B4F96", "#1A9C8A", "#7B93D9", "#A35C24"]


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
        ax.spines[side].set_color("#C7CCDB")
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.yaxis.label.set_color(MUTED)
    ax.xaxis.label.set_color(MUTED)


def plot_board(
    board: Board,
    placements: list[Placement],
    board_index: int,
    utilization_percent: float,
    offcuts: list[Offcut] | None = None,
    gids: list[str] | None = None,
) -> Figure:
    """Desenează planul de tăiere al unei singure plăci.

    Args:
        board: placa (tipul ei, cu dimensiunile).
        placements: piesele plasate pe această placă.
        board_index: indexul plăcii (pentru titlu).
        utilization_percent: procentul de utilizare al plăcii.
        offcuts: resturile reutilizabile de pe placă (desenate verde, punctat).
        gids: opțional, câte un id pentru fiecare piesă (în ordinea din `placements`).
            La salvarea ca SVG, piesa și eticheta ei primesc id-urile `<gid>` și
            `<gid>-label`; animația „pas cu pas” le ascunde / afișează după id.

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

    # Resturile reutilizabile: verde deschis, contur punctat
    for o in offcuts or []:
        ax.add_patch(patches.Rectangle(
            (o.x, o.y), o.width, o.height,
            linewidth=1.2, linestyle="--", edgecolor=OFFCUT_EDGE,
            facecolor=OFFCUT_FILL, zorder=1.5,
        ))
        if min(o.width, o.height) / mm_per_inch >= 0.35:
            ax.text(
                o.x + o.width / 2, o.y + o.height / 2,
                f"REST\n{o.width:.0f}×{o.height:.0f}",
                ha="center", va="center", fontsize=8,
                color=OFFCUT_EDGE, fontweight="bold", zorder=1.6,
            )

    for i, p in enumerate(placements):
        gid = gids[i] if gids else None
        ax.add_patch(patches.Rectangle(
            (p.x, p.y), p.width, p.height,
            linewidth=0.8, edgecolor=EDGE,
            facecolor=_color_for_piece(p.piece_id),
            hatch="//" if p.rotated else None,   # piesele rotite sunt hașurate
            zorder=2, gid=gid,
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
                gid=f"{gid}-label" if gid else None,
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
        loc="right", fontsize=11, fontweight="bold", color=TEXT,
    )

    fig.tight_layout()
    return fig


def iter_board_figures(solution: Solution, offcuts: list[Offcut] | None = None) -> Iterator[Figure]:
    """Desenează plăcile soluției pe rând: o figură nouă abia când e cerută.

    Așa, cine primește figurile le poate salva și închide una câte una,
    deci în memorie stă o singură figură, chiar dacă soluția are sute de plăci.
    """
    utils = per_board_utilization(solution)

    # Grupăm piesele și resturile pe plăci
    by_board: dict[int, list[Placement]] = {}
    for p in solution.placements:
        by_board.setdefault(p.board_index, []).append(p)
    offcuts_by_board: dict[int, list[Offcut]] = {}
    for o in offcuts or []:
        offcuts_by_board.setdefault(o.board_index, []).append(o)

    for idx, board in enumerate(solution.sheets):
        yield plot_board(board, by_board.get(idx, []), idx, utils[idx], offcuts_by_board.get(idx, []))


def plot_solution(solution: Solution, offcuts: list[Offcut] | None = None) -> list[Figure]:
    """Desenează planul de tăiere pentru fiecare placă din soluție.

    Returns:
        O listă de figuri matplotlib (una per placă folosită).
    """
    return list(iter_board_figures(solution, offcuts))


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
    ax.grid(axis="y", color="#E1E5EE", zorder=0)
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


def plot_comparison_material(results: list[dict]) -> Figure:
    """Grafic de comparație: cum se împarte suprafața plăcilor folosite.

    Pentru fiecare algoritm, o bară de 100%: piese / rest reutilizabil / deșeu real.
    Rezultatele trebuie să aibă cheia 'leftover' (LeftoverSummary) — vezi run_benchmark.
    """
    names = [r["algorithm"] for r in results]
    pieces, reusable, scrap = [], [], []
    for r in results:
        total = r["metrics"].total_board_area_mm2 or 1
        pieces.append(r["metrics"].total_piece_area_mm2 / total * 100)
        reusable.append(r["leftover"].reusable_mm2 / total * 100)
        scrap.append(r["leftover"].scrap_mm2 / total * 100)

    fig, ax = plt.subplots(figsize=(6, 3.8))
    layers = [
        (pieces, "Piese", "#2A324B", "#FFFFFF"),
        (reusable, "Rest reutilizabil", "#8FC4A9", TEXT),
        (scrap, "Deșeu real", "#C7CCDB", TEXT),
    ]
    bottom = [0.0] * len(names)
    for values, label, color, text_color in layers:
        ax.bar(names, values, bottom=bottom, color=color, width=0.6, label=label, zorder=2)
        for i, val in enumerate(values):
            if val >= 6:   # scriem procentul doar dacă segmentul e destul de înalt
                ax.text(i, bottom[i] + val / 2, f"{val:.0f}%", ha="center", va="center",
                        fontsize=9, fontweight="bold", color=text_color)
        bottom = [b + v for b, v in zip(bottom, values)]

    _style_axes(ax)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% din suprafața plăcilor", fontsize=9)
    ax.set_title("Unde merge materialul", loc="left", fontsize=12,
                 fontweight="bold", color=TEXT, pad=12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3,
              frameon=False, fontsize=9)
    fig.tight_layout()
    return fig


def plot_benchmark_summary(set_names: list[str], results_per_set: list[list[dict]]) -> Figure:
    """Grafic rezumat al benchmark-ului: utilizarea fiecărui algoritm pe fiecare set de date.

    Args:
        set_names: numele seturilor de date (pe axa x).
        results_per_set: pentru fiecare set, lista de rezultate din run_benchmark.
    """
    algo_names = [r["algorithm"] for r in results_per_set[0]]
    n_algos = len(algo_names)
    bar_width = 0.8 / n_algos

    fig, ax = plt.subplots(figsize=(11, 4.2))
    for a, name in enumerate(algo_names):
        values = [results[a]["metrics"].utilization_percent for results in results_per_set]
        # Barele algoritmilor stau una lângă alta în jurul fiecărui set
        positions = [i - 0.4 + bar_width * (a + 0.5) for i in range(len(set_names))]
        ax.bar(positions, values, width=bar_width, label=name,
               color=_ALGO_COLORS[a % len(_ALGO_COLORS)], zorder=2)

    ax.set_xticks(range(len(set_names)))
    ax.set_xticklabels([textwrap.fill(n, 16) for n in set_names], fontsize=9)
    ax.set_ylim(0, 105)
    _style_axes(ax)
    ax.grid(axis="y", color="#E1E5EE", zorder=0)
    ax.set_ylabel("Utilizare (%)", fontsize=9)
    ax.set_title("Utilizarea pe fiecare set de date", loc="left", fontsize=12,
                 fontweight="bold", color=TEXT, pad=12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=n_algos,
              frameon=False, fontsize=9)
    fig.tight_layout()
    return fig


def plot_comparison_cost(results: list[dict]) -> Figure:
    """Grafic de comparație: costul de producție = material + tăiere, per algoritm.

    Rezultatele trebuie să aibă cheile 'cutting_cost' și 'production_cost' (vezi run_benchmark).
    """
    names = [r["algorithm"] for r in results]
    material = [r["metrics"].total_cost for r in results]
    cutting = [r["cutting_cost"] for r in results]
    totals = [r["production_cost"] for r in results]

    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.bar(names, material, color="#2A324B", width=0.6, label="Material", zorder=2)
    ax.bar(names, cutting, bottom=material, color="#F7C59F", width=0.6, label="Tăiere", zorder=2)

    top = max(totals) if totals and max(totals) > 0 else 1
    for i, total in enumerate(totals):
        ax.text(i, total + top * 0.02, f"{total:.2f}", ha="center", va="bottom",
                fontsize=10, fontweight="bold", color=TEXT)

    _style_axes(ax)
    ax.set_ylim(0, top * 1.18)
    ax.grid(axis="y", color="#E1E5EE", zorder=0)
    ax.set_ylabel("Cost", fontsize=9)
    ax.set_title("Cost de producție (material + tăiere)", loc="left", fontsize=12,
                 fontweight="bold", color=TEXT, pad=12)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False, fontsize=9)
    fig.tight_layout()
    return fig
