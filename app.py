"""
Aplicatia Streamlit pentru optimizarea taierii placilor 2D.

Interfata permite:
- Introducerea dimensiunilor placii si a pieselor
- Selectarea algoritmului si a parametrilor (kerf)
- Vizualizarea planului de taiere
- Compararea algoritmilor
- Export CSV/JSON si descarcare PNG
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

# ---- Configurare pagina ----
st.set_page_config(
    page_title="CutOptim2D — Optimizare taiere placi",
    layout="wide",
)

st.title("CutOptim2D — Optimizare taiere placi")
st.markdown(
    "Aplicatie pentru optimizarea utilizarii placilor de MDF, PAL sau alte materiale "
    "similare, prin algoritmi de **bin packing 2D**."
)

# ---- Algoritmii disponibili ----
ALGORITHMS = {
    "NFDH — Next Fit Decreasing Height": NFDHSolver(),
    "FFDH — First Fit Decreasing Height": FFDHSolver(),
    "Guillotine — Best Short Side Fit": GuillotineSolver(),
    "MaxRects — Best Short Side Fit": MaxRectsSolver(),
}

# ---- Sidebar: parametri placa ----
st.sidebar.header("Placa disponibila")
board_width = st.sidebar.number_input(
    "Latime (mm)", min_value=1, value=2800, step=10,
)
board_height = st.sidebar.number_input(
    "Inaltime (mm)", min_value=1, value=2070, step=10,
)
board_cost = st.sidebar.number_input(
    "Cost per m2 (optional)", min_value=0.0, value=15.0, step=0.5,
)
kerf = st.sidebar.number_input(
    "Kerf — latimea taieturii (mm)", min_value=0.0, value=4.0, step=0.5,
)

board = Board(width=board_width, height=board_height, cost_per_m2=board_cost)

# ---- Selectare algoritm ----
st.sidebar.header("Algoritm")
algo_name = st.sidebar.selectbox("Algoritm", list(ALGORITHMS.keys()))

# ---- Introducere piese ----
st.header("Piese de decupat")

# Initializam lista de piese in session_state
if "pieces_list" not in st.session_state:
    st.session_state.pieces_list = pd.DataFrame({
        "id": ["P1", "P2", "P3"],
        "label": ["Usa dulap", "Polita", "Laterala"],
        "width": [600, 400, 800],
        "height": [800, 300, 500],
        "quantity": [2, 4, 2],
        "can_rotate": [True, True, False],
    })

# Functie ajutatoare pentru generare automata ID unic
def generate_next_piece_id(df: pd.DataFrame) -> str:
    """Genereaza urmatorul ID disponibil (P1, P2, ... sau litere)."""
    existing_ids = set(str(val).strip() for val in df["id"].dropna()) if not df.empty and "id" in df.columns else set()
    idx = 1
    while f"P{idx}" in existing_ids:
        idx += 1
    return f"P{idx}"


# --- Tab-uri: Adauga manual / Tabel / CSV ---
tab_add, tab_table, tab_csv = st.tabs([
    "Adauga piesa", "Tabel editabil", "Incarca CSV"
])

with tab_add:
    st.markdown("Completeaza dimensiunile si apasa **Adauga**. ID-ul este generat automat.")
    auto_id = generate_next_piece_id(st.session_state.pieces_list)

    col_label, col_w, col_h, col_qty, col_rot = st.columns([1.5, 1, 1, 1.2, 0.8])

    with col_label:
        new_label = st.text_input("Eticheta / Denumire", value="", placeholder=f"ex: Piesa {auto_id}", key="add_label")
    with col_w:
        new_width = st.number_input("Latime (mm)", min_value=1, value=500, step=10, key="add_w")
    with col_h:
        new_height = st.number_input("Inaltime (mm)", min_value=1, value=400, step=10, key="add_h")
    with col_qty:
        # Initializam cantitatea daca nu exista
        if "add_piece_qty" not in st.session_state:
            st.session_state.add_piece_qty = 1

        st.caption("Numar bucati")
        btn_dec_col, val_col, btn_inc_col = st.columns([1, 1.5, 1])
        with btn_dec_col:
            if st.button("-", key="qty_dec", use_container_width=True):
                if st.session_state.add_piece_qty > 1:
                    st.session_state.add_piece_qty -= 1
                    st.rerun()
        with val_col:
            st.markdown(
                f"<div style='text-align: center; font-size: 1.1rem; font-weight: bold; padding-top: 4px;'>"
                f"{st.session_state.add_piece_qty}</div>",
                unsafe_allow_html=True,
            )
        with btn_inc_col:
            if st.button("+", key="qty_inc", use_container_width=True):
                st.session_state.add_piece_qty += 1
                st.rerun()
    with col_rot:
        new_rotate = st.checkbox("Rotire", value=True, key="add_rot")

    col_add_btn, col_clear_btn, _ = st.columns([1, 1, 4])
    with col_add_btn:
        if st.button("Adauga", use_container_width=True):
            piece_id = generate_next_piece_id(st.session_state.pieces_list)
            label = new_label.strip() if new_label.strip() else piece_id
            new_qty = st.session_state.add_piece_qty
            new_row = pd.DataFrame({
                "id": [piece_id],
                "label": [label],
                "width": [new_width],
                "height": [new_height],
                "quantity": [new_qty],
                "can_rotate": [new_rotate],
            })
            st.session_state.pieces_list = pd.concat(
                [st.session_state.pieces_list, new_row], ignore_index=True
            )
            # Reset cantitate dupa adaugare
            st.session_state.add_piece_qty = 1
            st.rerun()

    with col_clear_btn:
        if st.button("Sterge tot", use_container_width=True):
            st.session_state.pieces_list = pd.DataFrame(
                columns=["id", "label", "width", "height", "quantity", "can_rotate"]
            )
            st.rerun()

with tab_csv:
    st.markdown("Incarca un fisier CSV cu coloanele: `id`, `width`, `height`, `quantity`, `can_rotate`")
    uploaded = st.file_uploader(
        "Selecteaza fisier CSV",
        type=["csv"],
    )
    if uploaded is not None:
        try:
            df_csv = pd.read_csv(uploaded)
            required = {"id", "width", "height", "quantity"}
            if not required.issubset(set(df_csv.columns)):
                st.error(f"CSV-ul trebuie sa contina coloanele: {required}")
            else:
                if "can_rotate" not in df_csv.columns:
                    df_csv["can_rotate"] = True
                if "label" not in df_csv.columns:
                    df_csv["label"] = df_csv["id"]
                st.session_state.pieces_list = df_csv
                st.success(f"{len(df_csv)} piese incarcate din CSV.")
        except Exception as e:
            st.error(f"Eroare la citirea CSV: {e}")

with tab_table:
    st.markdown("Editeaza direct in tabel. Poti adauga/sterge randuri.")
    edited_df = st.data_editor(
        st.session_state.pieces_list,
        num_rows="dynamic",
        use_container_width=True,
        key="pieces_editor",
    )
    # Sincronizam inapoi in session_state
    st.session_state.pieces_list = edited_df

# Afisam lista curenta de piese (sub taburi)
if not st.session_state.pieces_list.empty:
    st.markdown(f"**{len(st.session_state.pieces_list)} piese** in lista curenta:")
    st.dataframe(st.session_state.pieces_list, use_container_width=True, hide_index=True)
else:
    st.info("Nicio piesa adaugata. Foloseste una din metodele de mai sus.")


# ---- Validare input ----
def validate_input(df: pd.DataFrame) -> list[str]:
    """Valideaza tabelul de piese."""
    errors = []
    if df.empty:
        errors.append("Adauga cel putin o piesa.")
        return errors
    for i, row in df.iterrows():
        if pd.isna(row.get("width")) or row["width"] <= 0:
            errors.append(f"Randul {i+1}: Latimea trebuie > 0.")
        if pd.isna(row.get("height")) or row["height"] <= 0:
            errors.append(f"Randul {i+1}: Inaltimea trebuie > 0.")
        if pd.isna(row.get("quantity")) or row["quantity"] < 1:
            errors.append(f"Randul {i+1}: Cantitatea trebuie >= 1.")
    return errors


def df_to_pieces(df: pd.DataFrame) -> list[Piece]:
    """Converteste DataFrame-ul in lista de Piece."""
    pieces = []
    for i, row in df.iterrows():
        raw_id = row.get("id")
        piece_id = str(raw_id).strip() if pd.notna(raw_id) and str(raw_id).strip() else f"P{i+1}"
        raw_label = row.get("label")
        label = str(raw_label).strip() if pd.notna(raw_label) and str(raw_label).strip() else piece_id
        pieces.append(Piece(
            id=piece_id,
            width=float(row["width"]),
            height=float(row["height"]),
            quantity=int(row["quantity"]),
            can_rotate=bool(row.get("can_rotate", True)),
            label=label,
        ))
    return pieces


# ---- Butoane Optimizare ----
st.divider()
col_opt, col_cmp = st.columns(2)

with col_opt:
    optimize_clicked = st.button("Optimizeaza", type="primary", use_container_width=True)

with col_cmp:
    compare_clicked = st.button("Compara algoritmii", use_container_width=True)


# ---- Rezultat optimizare ----
if optimize_clicked:
    input_errors = validate_input(st.session_state.pieces_list)
    if input_errors:
        for err in input_errors:
            st.error(err)
    else:
        pieces = df_to_pieces(st.session_state.pieces_list)
        solver = ALGORITHMS[algo_name]

        with st.spinner(f"Se calculeaza cu {solver.name}..."):
            solution = solver.solve(board, pieces, kerf)
            metrics = compute_metrics(solution, board)

        # Indicatori
        st.header("Rezultate")

        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Utilizare", f"{metrics.utilization_percent:.1f}%")
        col2.metric("Deseu", f"{metrics.waste_percent:.1f}%")
        col3.metric("Placi folosite", metrics.boards_used)
        col4.metric("Cost total", f"{metrics.total_cost:.2f}")
        col5.metric("Timp", f"{metrics.elapsed_ms:.2f} ms")

        # Avertisment piese neplasate
        if solution.unplaced:
            st.warning(
                f"{len(solution.unplaced)} piese nu au putut fi amplasate: "
                f"{', '.join(solution.unplaced)}"
            )

        # Planuri de taiere
        st.subheader("Planuri de taiere")
        figs = plot_solution(solution, board)
        for fig in figs:
            st.pyplot(fig)

        # Export
        st.subheader("Export rezultate")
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
                "Descarca CSV",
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
                "Descarca JSON",
                data=json.dumps(export_json, indent=2),
                file_name="cutting_plan.json",
                mime="application/json",
            )

        # PNG export (prima placa)
        if figs:
            buf = io.BytesIO()
            figs[0].savefig(buf, format="png", dpi=150, bbox_inches="tight")
            with col_png:
                st.download_button(
                    "Descarca PNG",
                    data=buf.getvalue(),
                    file_name="cutting_plan.png",
                    mime="image/png",
                )


# ---- Comparare algoritmi ----
if compare_clicked:
    input_errors = validate_input(st.session_state.pieces_list)
    if input_errors:
        for err in input_errors:
            st.error(err)
    else:
        pieces = df_to_pieces(st.session_state.pieces_list)

        st.header("Comparatie algoritmi")

        with st.spinner("Se ruleaza toti algoritmii..."):
            results = run_benchmark(board, pieces, kerf)

        # Tabel comparativ
        df_cmp = benchmark_to_dataframe(results)
        st.dataframe(df_cmp, use_container_width=True, hide_index=True)

        # Grafice de comparatie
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
            st.success("Toate solutiile au trecut validarea.")
        else:
            for r in results:
                if r["validation_errors"]:
                    st.error(
                        f"{r['algorithm']}: "
                        + "; ".join(r["validation_errors"])
                    )
