"""
Teste pentru interfața web FastAPI (app.py).

Trimitem formularul exact cum l-ar trimite browserul și verificăm răspunsul.
"""

from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def form_data(action: str, **overrides) -> dict:
    """Date de formular valide: o placă și două tipuri de piese."""
    data = {
        "action": action,
        "board_width": "2800",
        "board_height": "2070",
        "board_cost": "15",
        "kerf": "4",
        "algorithm": "maxrects",
        "piece_id": ["P1", "P2"],
        "piece_label": ["Usa", "Polita"],
        "piece_width": ["600", "400"],
        "piece_height": ["800", "300"],
        "piece_quantity": ["2", "4"],
        "piece_can_rotate": ["1", "0"],
    }
    data.update(overrides)
    return data


def test_index_page_loads():
    response = client.get("/")
    assert response.status_code == 200
    assert "Piese de decupat" in response.text
    assert 'value="P1"' in response.text


def test_static_files_are_served():
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_optimize_shows_results_and_board_images():
    response = client.post("/", data=form_data("optimize"))
    assert response.status_code == 200
    assert "Rezultate" in response.text
    assert "data:image/png;base64," in response.text
    assert "Placa 1" in response.text


def test_compare_shows_all_algorithms():
    response = client.post("/", data=form_data("compare"))
    assert response.status_code == 200
    for name in ["NFDH", "FFDH", "Guillotine", "MaxRects"]:
        assert name in response.text
    assert "Toate soluțiile au trecut validarea." in response.text


def test_invalid_input_shows_errors_not_crash():
    response = client.post("/", data=form_data("optimize", piece_width=["-5", "400"], kerf="abc"))
    assert response.status_code == 200
    assert "Randul 1: latimea trebuie &gt; 0." in response.text
    assert "Kerf-ul trebuie" in response.text


def test_no_pieces_shows_error():
    data = form_data("optimize")
    for key in ["piece_id", "piece_label", "piece_width", "piece_height", "piece_quantity", "piece_can_rotate"]:
        del data[key]
    response = client.post("/", data=data)
    assert "Adauga cel putin o piesa." in response.text


def test_unplaced_piece_warning():
    response = client.post("/", data=form_data("optimize", piece_width=["5000", "400"]))
    assert "nu au putut fi amplasate" in response.text


def test_export_csv_and_json():
    csv_resp = client.post("/", data=form_data("export_csv"))
    assert csv_resp.headers["content-type"].startswith("text/csv")
    assert csv_resp.text.startswith("piece_id,board_index,x,y,width,height,rotated")

    json_resp = client.post("/", data=form_data("export_json"))
    assert json_resp.json()["metrics"]["boards_used"] == 1


def test_export_png():
    response = client.post("/", data=form_data("png_0"))
    assert response.headers["content-type"] == "image/png"
    assert response.content[:4] == b"\x89PNG"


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
