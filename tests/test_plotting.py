"""
Teste pentru vizualizare: culori stabile și figuri generate pentru fiecare placă.
"""

import os
import subprocess
import sys

from cutting.models import Board, Piece
from cutting.algorithms.maxrects import MaxRectsSolver
from cutting.plotting import _color_for_piece, plot_solution


def test_same_piece_same_color():
    """Toate exemplarele aceleiași piese (P1_0, P1_1) au aceeași culoare."""
    assert _color_for_piece("P1_0") == _color_for_piece("P1_7") == _color_for_piece("P1")


def test_color_is_stable_between_runs():
    """Culoarea nu depinde de pornirea programului (hash() s-ar schimba aici)."""
    code = "from cutting.plotting import _color_for_piece; print(_color_for_piece('Usa'))"
    colors = set()
    for seed in ["1", "2", "3"]:
        env = dict(os.environ, PYTHONHASHSEED=seed)
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env)
        colors.add(out.stdout.strip())
    assert len(colors) == 1


def test_one_figure_per_used_board():
    stock = [Board(width=100, height=100, quantity=1), Board(width=300, height=200)]
    pieces = [Piece(id="A", width=100, height=100, quantity=3)]
    sol = MaxRectsSolver().solve(stock, pieces)
    figs = plot_solution(sol)
    assert len(figs) == sol.boards_used == 2


def test_offcuts_are_drawn_on_the_board():
    from cutting.offcuts import find_offcuts
    stock = [Board(width=1000, height=1000)]
    sol = MaxRectsSolver().solve(stock, [Piece(id="A", width=400, height=1000)])
    offcuts = find_offcuts(sol)
    fig = plot_solution(sol, offcuts)[0]
    # placa + piesa + restul = 3 dreptunghiuri; și eticheta „REST” e scrisă
    assert len(fig.axes[0].patches) == 3
    assert any("REST" in t.get_text() for t in fig.axes[0].texts)


def test_material_chart_from_benchmark():
    from cutting.benchmark import run_benchmark
    from cutting.plotting import plot_comparison_material
    stock = [Board(width=1000, height=1000)]
    results = run_benchmark(stock, [Piece(id="A", width=400, height=600, quantity=2)])
    fig = plot_comparison_material(results)
    assert fig.axes[0].get_title(loc="left") == "Unde merge materialul"


def test_cost_chart_from_benchmark():
    from cutting.benchmark import run_benchmark
    from cutting.plotting import plot_comparison_cost
    results = run_benchmark(Board(width=1000, height=1000), [Piece(id="A", width=400, height=600, quantity=2)])
    fig = plot_comparison_cost(results)
    assert "Cost de producție" in fig.axes[0].get_title(loc="left")
