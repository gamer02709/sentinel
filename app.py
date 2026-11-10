"""
Aplicația Streamlit pentru optimizarea tăierii plăcilor 2D.

Interfața permite:
- Introducerea dimensiunilor plăcii și a pieselor
- Selectarea algoritmului și a parametrilor (kerf)
- Vizualizarea planului de tăiere
- Compararea algoritmilor
- Export CSV/JSON și descărcare PNG
"""

import io
import json

import streamlit as st
import pandas as pd

from cutting.models import Board, Piece
from cutting.metrics import compute_metrics, per_board_utilization
from cutting.algorithms.nfdh import NFDHSolver
from cutting.algorithms.ffdh import FFDHSolver
from cutting.algorithms.guillotine import GuillotineSolver
from cutting.algorithms.maxrects import MaxRectsSolver
from cutting.plotting import (
    plot_solution,
    plot_comparison_utilization,
    plot_comparison_boards,
    plot_comparison_time,
)
from cutting.benchmark import run_benchmark, benchmark_to_dataframe

# ---- Configurare pagină ----
st.set_page_config(
    page_title="CutOptim2D — Optimizare tăiere plăci",
    page_icon="🪵",
    layout="wide",
)

st.title("🪵 CutOptim2D — Optimizare tăiere plăci")
st.markdown(
    "Aplicație pentru optimizarea utilizării plăcilor de MDF, PAL sau alte materiale "
    "similare, prin algoritmi de **bin packing 2D**."
)

# ---- Algoritmii disponibili ----
ALGORITHMS = {
    "NFDH — Next Fit Decreasing Height": NFDHSolver(),
    "FFDH — First Fit Decreasing Height": FFDHSolver(),
    "Guillotine — Best Short Side Fit": GuillotineSolver(),
    "MaxRects — Best Short Side Fit": MaxRectsSolver(),
}

# ---- Sidebar: parametri placă ----
st.sidebar.header("📐 Placă disponibilă")
board_width = st.sidebar.number_input(
    "Lățime (mm)", min_value=1, value=2800, step=10,
)
board_height = st.sidebar.number_input(
    "Înălțime (mm)", min_value=1, value=2070, step=10,
)
board_cost = st.sidebar.number_input(
    "Cost per m² (opțional)", min_value=0.0, value=15.0, step=0.5,
)
kerf = st.sidebar.number_input(
    "Kerf — lățimea tăieturii (mm)", min_value=0.0, value=4.0, step=0.5,
)

board = Board(width=board_width, height=board_height, cost_per_m2=board_cost)

# ---- Selectare algoritm ----
st.sidebar.header("⚙️ Algoritm")
algo_name = st.sidebar.selectbox("Algoritm", list(ALGORITHMS.keys()))

# ---- Introducere piese ----
st.header("📋 Piese de decupat")

col_upload, col_manual = st.columns([1, 2])

with col_upload:
    st.subheader("Încarcă din CSV")
    uploaded = st.file_uploader(
        "CSV cu coloanele: id, width, height, quantity, can_rotate",
        type=["csv"],
    )

# Date implicite pentru tabelul editabil
default_pieces = pd.DataFrame({
    "id": ["A", "B", "C"],
    "label": ["Ușă dulap", "Poliță", "Laterală"],
    "width": [600, 400, 800],
    "height": [800, 300, 500],
    "quantity": [2, 4, 2],
    "can_rotate": [True, True, False],
})

with col_manual:
    st.subheader("Editează manual")
    if uploaded is not None:
        try:
            df_pieces = pd.read_csv(uploaded)
            # Asigurăm coloanele necesare
            required = {"id", "width", "height", "quantity"}
            if not required.issubset(set(df_pieces.columns)):
                st.error(f"CSV-ul trebuie să conțină coloanele: {required}")
                df_pieces = default_pieces
            else:
                if "can_rotate" not in df_pieces.columns:
                    df_pieces["can_rotate"] = True
                if "label" not in df_pieces.columns:
                    df_pieces["label"] = df_pieces["id"]
        except Exception as e:
            st.error(f"Eroare la citirea CSV: {e}")
            df_pieces = default_pieces
    else:
        df_pieces = default_pieces

    edited_df = st.data_editor(
        df_pieces,
        num_rows="dynamic",
        use_container_width=True,
        key="pieces_editor",
    )

# ---- Validare input ----
def validate_input(df: pd.DataFrame) -> list[str]:
    """Validează tabelul de piese."""
    errors = []
    if df.empty:
        errors.append("Adaugă cel puțin o piesă.")
        return errors
    for i, row in df.iterrows():
        if pd.isna(row.get("id")) or str(row["id"]).strip() == "":
            errors.append(f"Rândul {i+1}: ID-ul este gol.")
        if pd.isna(row.get("width")) or row["width"] <= 0:
            errors.append(f"Rândul {i+1}: Lățimea trebuie > 0.")
        if pd.isna(row.get("height")) or row["height"] <= 0:
            errors.append(f"Rândul {i+1}: Înălțimea trebuie > 0.")
        if pd.isna(row.get("quantity")) or row["quantity"] < 1:
            errors.append(f"Rândul {i+1}: Cantitatea trebuie ≥ 1.")
    return errors


def df_to_pieces(df: pd.DataFrame) -> list[Piece]:
    """Convertește DataFrame-ul în listă de Piece."""
    pieces = []
    for _, row in df.iterrows():
        pieces.append(Piece(
            id=str(row["id"]).strip(),
            width=float(row["width"]),
            height=float(row["height"]),
            quantity=int(row["quantity"]),
            can_rotate=bool(row.get("can_rotate", True)),
            label=str(row.get("label", row["id"])).strip(),
        ))
    return pieces


# ---- Buton Optimizare ----
st.divider()
col_opt, col_cmp = st.columns(2)

with col_opt:
    optimize_clicked = st.button("🚀 Optimizează", type="primary", use_container_width=True)

with col_cmp:
    compare_clicked = st.button("📊 Compară algoritmii", use_container_width=True)


# ---- Rezultat optimizare ----
if optimize_clicked:
    input_errors = validate_input(edited_df)
    if input_errors:
        for err in input_errors:
            st.error(err)
    else:
        pieces = df_to_pieces(edited_df)
        solver = ALGORITHMS[algo_name]

        with st.spinner(f"Se calculează cu {solver.name}..."):
            solution = solver.solve(board, pieces, kerf)
            metrics = compute_metrics(solution, board)

        # Indicatori
        st.header("📊 Rezultate")

        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Utilizare", f"{metrics.utilization_percent:.1f}%")
        col2.metric("Deșeu", f"{metrics.waste_percent:.1f}%")
        col3.metric("Plăci folosite", metrics.boards_used)
        col4.metric("Cost total", f"{metrics.total_cost:.2f}")
        col5.metric("Timp", f"{metrics.elapsed_ms:.2f} ms")

        # Avertisment piese neplasate
        if solution.unplaced:
            st.warning(
                f"⚠️ {len(solution.unplaced)} piese nu au putut fi amplasate: "
                f"{', '.join(solution.unplaced)}"
            )

        # Planuri de tăiere
        st.subheader("🪵 Planuri de tăiere")
        figs = plot_solution(solution, board)
        for fig in figs:
            st.pyplot(fig)

        # Export
        st.subheader("💾 Export rezultate")
        col_csv, col_json, col_png = st.columns(3)

        # CSV export
        export_data = []
        for p in solution.placements:
            export_data.append({
                "piece_id": p.piece_id,
                "board_index": p.board_index,
                "x": p.x,
                "y": p.y,
                "width": p.width,
                "height": p.height,
                "rotated": p.rotated,
            })
        df_export = pd.DataFrame(export_data)

        with col_csv:
            st.download_button(
                "📥 Descarcă CSV",
                data=df_export.to_csv(index=False),
                file_name="cutting_plan.csv",
                mime="text/csv",
            )

        # JSON export
        export_json = {
            "algorithm": solution.algorithm_name,
            "board": {"width": board.width, "height": board.height},
            "kerf": kerf,
            "metrics": {
                "utilization_percent": metrics.utilization_percent,
                "waste_percent": metrics.waste_percent,
                "boards_used": metrics.boards_used,
                "total_cost": metrics.total_cost,
            },
            "placements": export_data,
            "unplaced": solution.unplaced,
        }
        with col_json:
            st.download_button(
                "📥 Descarcă JSON",
                data=json.dumps(export_json, indent=2),
                file_name="cutting_plan.json",
                mime="application/json",
            )

        # PNG export (prima placă)
        if figs:
            buf = io.BytesIO()
            figs[0].savefig(buf, format="png", dpi=150, bbox_inches="tight")
            with col_png:
                st.download_button(
                    "📥 Descarcă PNG",
                    data=buf.getvalue(),
                    file_name="cutting_plan.png",
                    mime="image/png",
                )


# ---- Comparare algoritmi ----
if compare_clicked:
    input_errors = validate_input(edited_df)
    if input_errors:
        for err in input_errors:
            st.error(err)
    else:
        pieces = df_to_pieces(edited_df)

        st.header("📊 Comparație algoritmi")

        with st.spinner("Se rulează toți algoritmii..."):
            results = run_benchmark(board, pieces, kerf)

        # Tabel comparativ
        df_cmp = benchmark_to_dataframe(results)
        st.dataframe(df_cmp, use_container_width=True, hide_index=True)

        # Grafice de comparație
        col1, col2 = st.columns(2)
        with col1:
            fig_util = plot_comparison_utilization(results)
            st.pyplot(fig_util)

        with col2:
            fig_boards = plot_comparison_boards(results)
            st.pyplot(fig_boards)

        fig_time = plot_comparison_time(results)
        st.pyplot(fig_time)

        # Validare
        all_valid = all(len(r["validation_errors"]) == 0 for r in results)
        if all_valid:
            st.success("✅ Toate soluțiile au trecut validarea.")
        else:
            for r in results:
                if r["validation_errors"]:
                    st.error(
                        f"❌ {r['algorithm']}: "
                        + "; ".join(r["validation_errors"])
                    )
