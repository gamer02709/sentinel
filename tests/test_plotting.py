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
