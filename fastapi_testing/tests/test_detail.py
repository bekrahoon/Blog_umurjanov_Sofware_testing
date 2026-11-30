"""Тесты DETAIL-эндпоинта GET /wheels/{wheel_id}"""
import pytest


# ---------- Позитивные ----------
@pytest.mark.positive
def test_detail_returns_200(client):
    """GET /wheels/1 возвращает 200 и диск с id=1."""
    r = client.get("/wheels/1")
    assert r.status_code == 200
    assert r.json()["id"] == 1


@pytest.mark.positive
def test_detail_correct_data(client):
    """DETAIL возвращает корректные данные диска (BBS CH-R R19 5x112)."""
    data = client.get("/wheels/1").json()
    assert data["brand"] == "BBS"
    assert data["model"] == "CH-R"
    assert data["diameter"] == 19
    assert data["bolt_pattern"] == "5x112"


@pytest.mark.positive
def test_detail_matches_list_item(client):
    """Объект из DETAIL совпадает с тем же объектом из LIST."""
    from_list = next(w for w in client.get("/wheels").json() if w["id"] == 4)
    assert client.get("/wheels/4").json() == from_list


@pytest.mark.positive
def test_detail_content_type_json(client):
    """Ответ DETAIL имеет Content-Type application/json."""
    assert client.get("/wheels/2").headers["content-type"].startswith("application/json")


# ---------- Негативные ----------
@pytest.mark.negative
def test_detail_not_found_404(client):
    """Несуществующий id=999 → 404 Not Found с понятным сообщением."""
    r = client.get("/wheels/999")
    assert r.status_code == 404
    body = r.json()
    assert body["error"] == "Not Found"
    assert "999" in body["detail"]


@pytest.mark.negative
def test_detail_id_not_int(client):
    """id=abc (не число) → 422."""
    assert client.get("/wheels/abc").status_code == 422


@pytest.mark.negative
@pytest.mark.parametrize("wheel_id", [0, -5])
def test_detail_id_not_positive(client, wheel_id):
    """id <= 0 → 422 (валидация Path gt=0)."""
    assert client.get(f"/wheels/{wheel_id}").status_code == 422


@pytest.mark.negative
def test_detail_method_not_allowed(client):
    """DELETE /wheels/1 (метод не поддерживается) → 405."""
    assert client.delete("/wheels/1").status_code == 405
