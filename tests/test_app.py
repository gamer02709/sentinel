"""
Teste pentru interfața web FastAPI (app.py).

Trimitem formularul exact cum l-ar trimite browserul și verificăm răspunsul.
"""

import base64
import json
import re

from fastapi.testclient import TestClient

from app import app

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
    assert response.text.count("✓ corect") == 4   # toate soluțiile trec validarea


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

    assert download_link(html, "placa_1.png")[:4] == b"\x89PNG"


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
