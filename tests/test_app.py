"""
Teste pentru interfața web FastAPI (app.py).

Trimitem formularul exact cum l-ar trimite browserul și verificăm răspunsul.
"""

import base64
import json
import re

from fastapi.testclient import TestClient

from app import ALGORITHMS, app, cutting_lists
from cutting.models import Board, Piece
from examples import EXAMPLES

client = TestClient(app)

PIECE_KEYS = ["piece_id", "piece_label", "piece_width", "piece_height", "piece_quantity", "piece_can_rotate"]


def form_data(action: str, **overrides) -> dict:
    """Date de formular valide: un tip de placă (nelimitat) și două tipuri de piese."""
    data = {
        "action": action,
        "kerf": "4",
        "algorithm": "maxrects",
        "stock_label": ["PAL"],
        "stock_width": ["2800"],
        "stock_height": ["2070"],
        "stock_quantity": [""],
        "stock_cost": ["15"],
        "piece_id": ["P1", "P2"],
        "piece_label": ["Usa", "Polita"],
        "piece_width": ["600", "400"],
        "piece_height": ["800", "300"],
        "piece_quantity": ["2", "4"],
        "piece_can_rotate": ["1", "0"],
    }
    data.update(overrides)
    return data


def download_link(html: str, filename: str) -> bytes:
    """Conținutul unui link de descărcare data:...;base64 din pagină."""
    match = re.search(rf'download="{re.escape(filename)}" href="data:[^;]+;base64,([^"]+)"', html)
    assert match, f"lipsește linkul pentru {filename}"
    return base64.b64decode(match.group(1))


def test_index_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Piese de decupat" in response.text
    assert "Plăci din stoc" in response.text
    assert 'value="P1"' in response.text


def test_static_files_are_served():
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_optimize_shows_results_and_board_images():
    response = client.post("/", data=form_data("optimize"))
    assert response.status_code == 200
    assert "Consum din stoc" in response.text
    assert "data:image/png;base64," in response.text
    assert "#1 PAL" in response.text


def test_compare_shows_all_algorithms():
    response = client.post("/", data=form_data("compare"))
    assert response.status_code == 200
    for name in ["NFDH", "FFDH", "Guillotine", "MaxRects"]:
        assert name in response.text
    assert "Cel mai bun" in response.text
    assert response.text.count(" corect</span>") == 4   # toate soluțiile trec validarea


def test_view_plan_from_comparison_uses_that_algorithm():
    response = client.post("/", data=form_data("optimize:ffdh"))
    assert "FFDH <span class=\"muted\">" in response.text
    assert 'value="ffdh" checked' in response.text


def test_invalid_input_shows_errors_not_crash():
    response = client.post("/", data=form_data("optimize", piece_width=["-5", "400"], kerf="abc"))
    assert response.status_code == 200
    assert "Piesa 1: latimea trebuie &gt; 0." in response.text
    assert "Kerf-ul trebuie" in response.text


def test_invalid_stock_shows_error():
    response = client.post("/", data=form_data("optimize", stock_width=["0"]))
    assert "Placa 1: latimea trebuie &gt; 0." in response.text


def test_no_pieces_shows_error():
    data = form_data("optimize")
    for key in PIECE_KEYS:
        del data[key]
    response = client.post("/", data=data)
    assert "Adauga cel putin o piesa." in response.text


def test_unplaced_piece_warning():
    response = client.post("/", data=form_data("optimize", piece_width=["5000", "400"]))
    assert "nu au putut fi amplasate" in response.text
    assert "P1 · Usa × 2" in response.text


def test_multiple_board_types_with_limited_stock():
    """Două tipuri de plăci: restul (1 buc.) se folosește primul, apoi PAL-ul."""
    data = form_data(
        "optimize",
        stock_label=["Rest", "PAL"],
        stock_width=["700", "2800"],
        stock_height=["900", "2070"],
        stock_quantity=["1", ""],
        stock_cost=["0", "15"],
        piece_quantity=["3", "4"],
    )
    html = client.post("/", data=data).text
    assert "#1 Rest" in html
    assert "#2 PAL" in html
    exported = json.loads(download_link(html, "plan_taiere.json"))
    assert [s["used"] for s in exported["stock"]] == [1, 1]
    assert exported["placements"][0]["board_label"] == "Rest"


def test_downloads_match_the_displayed_result():
    """CSV/JSON/PNG sunt puse în pagină, deci conțin exact rezultatul afișat."""
    html = client.post("/", data=form_data("optimize")).text

    csv_text = download_link(html, "plan_taiere.csv").decode("utf-8")
    assert csv_text.startswith("board,board_label,board_width,board_height,piece_id,piece_label,x,y")
    assert len(csv_text.strip().splitlines()) == 1 + 6   # antet + 6 piese

    exported = json.loads(download_link(html, "plan_taiere.json"))
    assert exported["metrics"]["boards_used"] == 1
    assert exported["algorithm"] == "MaxRects"

    # linkul PNG descarcă imaginea afișată (o ia din <img id="plan-1"> la clic)
    assert 'download="placa_1.png" href="#" data-png-from="plan-1"' in html
    image = re.search(r'id="plan-1" class="zoomable" src="data:image/png;base64,([^"]+)"', html).group(1)
    assert base64.b64decode(image)[:4] == b"\x89PNG"


def test_csv_upload_replaces_pieces():
    csv_text = "id,width,height,quantity,can_rotate\nA,100,200,3,false\nB,50,60,1,true\n"
    response = client.post(
        "/",
        data=form_data("upload"),
        files={"csv_file": ("piese.csv", csv_text, "text/csv")},
    )
    assert "2 piese incarcate din CSV." in response.text
    assert 'value="A"' in response.text
    assert 'value="P1"' not in response.text


def test_csv_upload_missing_columns():
    response = client.post(
        "/",
        data=form_data("upload"),
        files={"csv_file": ("piese.csv", "id,width\nA,100\n", "text/csv")},
    )
    assert "lipsesc coloanele" in response.text


# ---- Resturi reutilizabile ----

def test_result_shows_reusable_offcuts():
    html = client.post("/", data=form_data("optimize")).text
    assert "Resturi reutilizabile" in html
    assert "Deșeu real" in html
    assert 'name="offcut_stock_json"' in html
    exported = json.loads(download_link(html, "plan_taiere.json"))
    assert exported["offcuts"], "JSON-ul trebuie să conțină resturile"
    assert exported["metrics"]["reusable_m2"] > 0


def test_huge_min_side_means_no_offcuts():
    html = client.post("/", data=form_data("optimize", min_offcut="5000")).text
    assert "tot materialul rămas e deșeu" in html
    assert 'name="offcut_stock_json"' not in html


def test_invalid_min_offcut_shows_error():
    html = client.post("/", data=form_data("optimize", min_offcut="0")).text
    assert "Latura minima a unui rest" in html


def _hidden(html: str, name: str) -> str:
    """Valoarea unui câmp ascuns din pagină (JSON, cu ghilimelele decodate)."""
    match = re.search(rf'name="{name}" value="([^"]+)"', html)
    return match.group(1).replace("&#34;", '"')


def test_add_offcuts_puts_them_first_in_stock():
    """Fluxul complet: optimizez, apoi apăs „Pune resturile în stoc”."""
    html = client.post("/", data=form_data("optimize")).text
    offcut_json = _hidden(html, "offcut_stock_json")
    rows = json.loads(offcut_json)

    html = client.post("/", data=form_data(
        "add_offcuts", offcut_stock_json=offcut_json, stock_used_json=_hidden(html, "stock_used_json"),
    )).text
    assert "resturi adaugate in stoc" in html
    labels = re.findall(r'name="stock_label" value="([^"]*)"', html)
    assert labels[: len(rows)] == [r["label"] for r in rows]   # resturile sunt primele
    assert labels[-1] == "PAL"                                 # placa nelimitată rămâne, ultima
    assert labels[0].startswith("Rest PAL")


def test_add_offcuts_removes_used_limited_boards():
    """Restul de 700×900 (1 buc.) e tăiat → dispare din stoc; restul lui primește eticheta „Rest”."""
    data = form_data(
        "optimize",
        stock_label=["Rest", "PAL"], stock_width=["700", "2800"], stock_height=["900", "2070"],
        stock_quantity=["1", ""], stock_cost=["0", "15"],
    )
    html = client.post("/", data=data).text
    data.update(
        action="add_offcuts",
        offcut_stock_json=_hidden(html, "offcut_stock_json"),
        stock_used_json=_hidden(html, "stock_used_json"),
    )
    html = client.post("/", data=data).text
    labels = re.findall(r'name="stock_label" value="([^"]*)"', html)
    quantities = re.findall(r'name="stock_quantity" value="([^"]*)"', html)
    assert "Rest Rest" not in html
    assert labels[-1] == "PAL" and quantities[-1] == ""        # nelimitat → rămâne
    assert "scazute din stoc" in html
    # placa „Rest” originală (700×900) nu mai e în stoc
    widths = re.findall(r'name="stock_width" value="([^"]*)"', html)
    assert ("Rest", "700") not in list(zip(labels, widths))


def test_comparison_has_reusable_and_scrap_columns():
    html = client.post("/", data=form_data("compare")).text
    assert "Rest reutil. (m²)" in html
    assert "Deșeu real (m²)" in html
    assert html.count('alt="Grafic de comparație') == 5


# ---- Minimul teoretic ----

def test_result_shows_theoretical_minimum():
    html = client.post("/", data=form_data("optimize")).text
    assert "minim teoretic: 1" in html          # 6 piese mici → încap pe o placă
    assert "Numărul de plăci e optim." in html


def test_comparison_shows_boards_over_minimum():
    data = form_data("compare", piece_quantity=["20", "30"], stock_width=["1500"], stock_height=["1000"])
    html = client.post("/", data=data).text
    assert "Peste minim" in html
    assert "Minim teoretic: <strong>" in html


# ---- Pagina de benchmark ----

def test_benchmark_page_runs_all_sets():
    from cutting.benchmark import BENCHMARK_CONFIGS
    html = client.get("/benchmark").text
    for cfg in BENCHMARK_CONFIGS:
        assert cfg["name"] in html
    assert "Rezumat pe algoritm" in html
    assert "status-bad" not in html            # nicio eroare de validare
    assert html.count("Cel mai bun") == len(BENCHMARK_CONFIGS) + 1   # câte unul pe set + explicația


def test_benchmark_is_reproducible_and_seed_changes_data():
    same_1 = client.get("/benchmark?seed=0").text
    same_2 = client.get("/benchmark").text
    other = client.get("/benchmark?seed=3").text
    table = lambda h: re.findall(r"seed (\d+)", h)
    assert table(same_1) == table(same_2)
    assert table(other) == [str(int(s) + 3) for s in table(same_1)]


def test_benchmark_invalid_seed_shows_error():
    html = client.get("/benchmark?seed=abc").text
    assert "Varianta de date trebuie" in html


def test_navigation_between_pages():
    assert 'href="/benchmark"' in client.get("/").text
    assert 'class="active">Benchmark' in client.get("/benchmark").text


# ---- Costul tăierii ----

def test_result_shows_production_cost_with_cutting():
    html = client.post("/", data=form_data("optimize", cut_price="3")).text
    assert "Cost producție" in html
    assert "m tăiere" in html
    exported = json.loads(download_link(html, "plan_taiere.json"))
    m = exported["metrics"]
    assert m["cut_length_m"] > 0
    assert abs(m["cutting_cost"] - m["cut_length_m"] * 3) < 0.05   # metri × preț (lungimea e rotunjită)
    assert m["production_cost"] == round(m["material_cost"] + m["cutting_cost"], 2)


def test_zero_cut_price_means_only_material_cost():
    html = client.post("/", data=form_data("optimize", cut_price="0")).text
    m = json.loads(download_link(html, "plan_taiere.json"))["metrics"]
    assert m["cutting_cost"] == 0
    assert m["production_cost"] == m["material_cost"]


def test_invalid_cut_price_shows_error():
    html = client.post("/", data=form_data("optimize", cut_price="-1")).text
    assert "Pretul relativ al taierii trebuie" in html


def test_comparison_and_benchmark_show_cutting():
    html = client.post("/", data=form_data("compare")).text
    assert "Tăiere (m)" in html and "Cost producție" in html
    assert "Tăiere (m)" in client.get("/benchmark").text


# ---------------------------------------------------------------------
# Exemple, proiect salvat, lista de tăiere, planuri în comparație, temă
# ---------------------------------------------------------------------

def test_every_example_loads_and_optimizes():
    for key, ex in EXAMPLES.items():
        html = client.post("/", data={"action": f"example:{key}", "kerf": "4", "algorithm": "maxrects"}).text
        assert ex["name"] in html and "alert-error" not in html
        assert f'value="{ex["pieces"][0]["id"]}"' in html

        # exemplul trebuie să fie valid și să se poată optimiza fără piese neamplasate
        data = form_data(
            "optimize",
            stock_label=[r["label"] for r in ex["stock"]],
            stock_width=[r["width"] for r in ex["stock"]],
            stock_height=[r["height"] for r in ex["stock"]],
            stock_quantity=[r["quantity"] for r in ex["stock"]],
            stock_cost=[r["cost"] for r in ex["stock"]],
            piece_id=[r["id"] for r in ex["pieces"]],
            piece_label=[r["label"] for r in ex["pieces"]],
            piece_width=[r["width"] for r in ex["pieces"]],
            piece_height=[r["height"] for r in ex["pieces"]],
            piece_quantity=[r["quantity"] for r in ex["pieces"]],
            piece_can_rotate=["1" if r["can_rotate"] else "0" for r in ex["pieces"]],
        )
        html = client.post("/", data=data).text
        assert "Planuri de tăiere" in html
        assert "nu au putut fi amplasate" not in html, key


def test_unknown_example_shows_error():
    html = client.post("/", data=form_data("example:nu_exista")).text
    assert "Exemplu necunoscut" in html


# Formularul paginii „înainte" de a deschide un proiect
DEFAULT_FORM = {"kerf": "4", "algorithm": "maxrects", "piece_id": "P9", "piece_label": "Laterala",
                "piece_width": "800", "piece_height": "500", "piece_quantity": "2", "piece_can_rotate": "0"}


def test_save_and_load_project_round_trip():
    data = form_data("save_project", kerf="3", cut_price="5")
    response = client.post("/", data=data)
    assert response.status_code == 200
    assert "attachment" in response.headers["content-disposition"]
    project = response.json()
    assert project["format"] == "cutoptim2d-project"
    assert project["settings"]["kerf"] == "3"
    assert [r["id"] for r in project["pieces"]] == ["P1", "P2"]
    assert project["pieces"][1]["can_rotate"] is False

    # deschidem proiectul pornind de la pagina implicită: tabelele și setările se înlocuiesc
    files = {"project_file": ("proiect.json", response.content, "application/json")}
    html = client.post("/", data={"action": "load_project", **DEFAULT_FORM}, files=files).text
    assert "Proiect deschis" in html
    assert 'name="kerf" value="3"' in html
    assert 'name="cut_price" value="5"' in html
    assert 'value="Polita"' in html and 'value="Laterala"' not in html


def test_result_json_can_be_reopened_as_project():
    html = client.post("/", data=form_data("optimize")).text
    exported = download_link(html, "plan_taiere.json")
    files = {"project_file": ("plan_taiere.json", exported, "application/json")}
    html = client.post("/", data={"action": "load_project", **DEFAULT_FORM}, files=files).text
    assert "Proiect deschis" in html
    assert 'value="Usa"' in html


def test_load_invalid_project_shows_error():
    for content in [b"nu e json", b'{"format": "altceva"}', b'{"format": "cutoptim2d-project", "stock": 3}']:
        files = {"project_file": ("x.json", content, "application/json")}
        html = client.post("/", data={"action": "load_project", **DEFAULT_FORM}, files=files).text
        assert "Proiectul nu a putut fi deschis" in html
    html = client.post("/", data={"action": "load_project", **DEFAULT_FORM}).text
    assert "Alege un fisier de proiect" in html


def test_cutting_list_under_each_board():
    html = client.post("/", data=form_data("optimize")).text
    assert html.count('class="data cut-list"') == html.count("Planul de tăiere pentru placa")
    assert "Listă de tăiere — placa #1" in html
    assert "600 × 800" in html   # dimensiunile cerute, nu cele după rotire


def test_cutting_lists_count_every_placed_piece():
    pieces = [Piece("A", 600, 800, 3, True, "Usa"), Piece("B", 300, 200, 5, True, "Polita")]
    solution = ALGORITHMS["maxrects"].solve([Board(1000, 1000)], pieces, 4)
    lists = cutting_lists(solution, pieces)
    assert len(lists) == solution.boards_used
    assert sum(r["count"] for rows in lists for r in rows) == len(solution.placements)
    for rows in lists:
        ids = [r["id"] for r in rows]
        assert ids == sorted(ids)   # ordinea din tabelul de piese


def test_comparison_shows_plans_side_by_side():
    html = client.post("/", data=form_data("compare")).text
    assert "Planurile, unul lângă altul" in html
    assert html.count('class="card plan-col') == 4
    assert html.count("Vezi planul complet") == 4


def test_print_and_theme_controls_present():
    html = client.post("/", data=form_data("optimize")).text
    assert "data-print" in html and "Fișă de tăiere" in html
    assert 'id="theme-toggle"' in client.get("/benchmark?seed=0").text
    assert client.get("/static/theme.js").status_code == 200



# ---------------------------------------------------------------------
# Câmpuri greșite marcate în tabel + limite pentru comenzi mari
# ---------------------------------------------------------------------

def _invalid_names(html: str) -> list[str]:
    """Numele câmpurilor marcate greșit (aria-invalid) din pagină, în ordine."""
    return re.findall(r'name="([a-z_]+)"[^>]*aria-invalid="true"', html)


def test_invalid_fields_are_marked_in_the_table():
    data = form_data("optimize", piece_width=["600", "-5"], piece_id=["P1", "P1"],
                     stock_cost=["-1"], kerf="-2")
    html = client.post("/", data=data).text
    assert _invalid_names(html) == ["stock_cost", "piece_id", "piece_width", "kerf"]
    # mesajul e chiar lângă câmp, legat prin aria-describedby
    assert 'aria-describedby="err-piece-2-width"' in html
    assert 'id="err-piece-2-width">latimea trebuie &gt; 0.</span>' in html
    assert "Corectează câmpurile marcate cu roșu (4)" in html
    # rândul 1 de piese e corect, deci nu e marcat
    assert "err-piece-1-width" not in html


def test_valid_form_has_no_marked_fields():
    html = client.post("/", data=form_data("optimize")).text
    assert 'aria-invalid' not in html


def test_many_piece_rows_are_accepted():
    # peste 1000 de câmpuri în formular (limita implicită din Starlette)
    n = 300
    data = form_data(
        "optimize",
        piece_id=[f"P{i}" for i in range(n)], piece_label=["x"] * n,
        piece_width=["100"] * n, piece_height=["80"] * n,
        piece_quantity=["1"] * n, piece_can_rotate=["1"] * n,
    )
    response = client.post("/", data=data)
    assert response.status_code == 200
    assert "Planuri de tăiere" in response.text


def test_too_many_pieces_shows_error_instead_of_running():
    from app import MAX_TOTAL_PIECES
    html = client.post("/", data=form_data("compare", piece_quantity=[str(MAX_TOTAL_PIECES), "1"])).text
    assert "Prea multe piese" in html
    assert "Planurile, unul lângă altul" not in html


def test_comparison_shows_at_most_a_few_plans_per_algorithm():
    from app import MAX_COMPARE_PLANS
    # piese mari pe plăci mici -> multe plăci
    data = form_data("compare", stock_width=["700"], stock_height=["900"],
                     piece_quantity=["12", "1"])
    html = client.post("/", data=data).text
    images = html.count('alt="NFDH: placa')
    assert images == MAX_COMPARE_PLANS
    assert "încă " in html and "plăci în planul complet" in html


# ---------------------------------------------------------------------
# Pas cu pas, plan mărit, contor la încărcare
# ---------------------------------------------------------------------

def test_animation_page_has_one_svg_per_board_and_all_steps():
    html = client.post("/", data=form_data("animate")).text
    assert 'id="animation"' in html
    data = json.loads(re.search(r'<script type="application/json" id="animation-data">(.*?)</script>', html, re.S).group(1))
    assert len(data) == 6                                  # 2 + 4 bucăți
    assert [s["number"] for s in data] == list(range(1, 7))
    boards = re.findall(r'<div class="anim-board"[^>]*>\s*<svg', html)
    assert len(boards) == html.count('class="anim-board"') >= 1   # un SVG matplotlib pe placă
    # fiecare piesă din SVG are id-ul pasului ei
    for s in data:
        assert f'id="step-{s["number"]}"' in html
    assert "→ placa #1" in data[0]["text"]


def test_animation_for_another_algorithm_from_comparison():
    html = client.post("/", data=form_data("animate:nfdh")).text
    assert "Pas cu pas" in html and "Next Fit Decreasing Height" in html
    assert "înălțime, descrescător" in html


def test_animation_refuses_too_many_pieces():
    from app import MAX_ANIMATION_STEPS
    html = client.post("/", data=form_data("animate", piece_quantity=[str(MAX_ANIMATION_STEPS), "1"])).text
    assert "Animatia pas cu pas merge pana la" in html
    assert 'id="animation"' not in html


def test_plans_are_zoomable_and_counted_while_streaming():
    html = client.post("/", data=form_data("optimize")).text
    assert 'id="zoom-dialog"' in html
    assert html.count('class="zoomable"') >= html.count("data-drawn") >= 1
    assert re.search(r'class="stream-loading" data-total="\d+"', html)
    html = client.post("/", data=form_data("compare")).text
    total = int(re.search(r'class="stream-loading" data-total="(\d+)"', html).group(1))
    assert total == html.count("data-drawn")


# ---------------------------------------------------------------------
# Etichete pentru piese + tabele (ordonare plăci, sortare, căutare, anulare)
# ---------------------------------------------------------------------

def test_piece_labels_one_per_piece_in_table_order():
    from app import piece_labels
    pieces = [Piece("A", 600, 800, 3, True, "Usa"), Piece("B", 300, 200, 5, False, "Polita")]
    solution = ALGORITHMS["maxrects"].solve([Board(1000, 1000)], pieces, 4)
    labels = piece_labels(solution, pieces)

    assert len(labels) == len(solution.placements) == 8
    # placă cu placă, de sus în jos
    keys = [(l["board"], ) for l in labels]
    assert keys == sorted(keys)
    # fiecare bucată are numărul ei: 1/3, 2/3, 3/3
    assert sorted(l["nr"] for l in labels if l["id"] == "A") == [1, 2, 3]
    assert all(l["of"] == 3 for l in labels if l["id"] == "A")
    # dimensiunile cerute, nu cele după rotire
    assert all((l["width"], l["height"]) == (600, 800) for l in labels if l["id"] == "A")


def test_result_page_has_labels_section():
    html = client.post("/", data=form_data("optimize")).text
    assert "data-print-labels" in html
    assert html.count('class="piece-label"') == 6          # 2 + 4 bucăți
    assert "Etichete pentru piese (6)" in html
    assert "built-in method" not in html                    # cheile nu se confundă cu metode de dict
    assert re.search(r'<span>1 / 2</span>', html)


def test_tables_have_move_sort_search_and_undo_controls():
    html = client.get("/").text
    # săgeți ↑↓ doar la plăci (ordinea lor contează); 2 rânduri + șablon
    assert html.count('data-move="up"') == 3
    assert 'data-sort="piece_width"' in html and 'id="piece-search"' in html
    # căutarea nu are `name`, deci nu se trimite cu formularul
    assert re.search(r'<input type="search" id="piece-search"(?![^>]*name=)', html)
    assert 'id="undo-toast"' in html
    # etichete pentru cardurile de pe telefon
    assert 'data-label="Lățime (mm)"' in html
