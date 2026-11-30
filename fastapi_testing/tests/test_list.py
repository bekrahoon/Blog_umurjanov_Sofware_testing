"""Тесты LIST-эндпоинта GET /wheels"""
import pytest


# ---------- Позитивные ----------
@pytest.mark.positive
def test_list_returns_200_and_list(client):
    """GET /wheels возвращает 200 и список всех дисков."""
    r = client.get("/wheels")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) == 6


@pytest.mark.positive
def test_list_item_has_all_fields(client):
    """Каждый элемент списка содержит все поля модели Wheel."""
    fields = {"id", "brand", "model", "diameter", "width", "bolt_pattern", "et", "price", "in_stock"}
    for item in client.get("/wheels").json():
        assert fields == set(item.keys())


@pytest.mark.positive
def test_list_filter_by_diameter(client):
    """Фильтр diameter=18 возвращает только диски R18."""
    data = client.get("/wheels", params={"diameter": 18}).json()
    assert len(data) == 2
    assert all(w["diameter"] == 18 for w in data)


@pytest.mark.positive
def test_list_filter_by_bolt_pattern(client):
    """Фильтр bolt_pattern=5x112 возвращает только диски с PCD 5x112."""
    data = client.get("/wheels", params={"bolt_pattern": "5x112"}).json()
    assert len(data) == 3
    assert all(w["bolt_pattern"] == "5x112" for w in data)


@pytest.mark.positive
def test_list_filter_in_stock(client):
    """Фильтр in_stock=true возвращает только диски в наличии."""
    data = client.get("/wheels", params={"in_stock": "true"}).json()
    assert data and all(w["in_stock"] for w in data)


@pytest.mark.positive
def test_list_filter_price_range(client):
    """Фильтр по цене min_price/max_price работает корректно."""
    data = client.get("/wheels", params={"min_price": 40000, "max_price": 90000}).json()
    assert data and all(40000 <= w["price"] <= 90000 for w in data)


@pytest.mark.positive
def test_list_pagination(client):
    """Пагинация limit/offset возвращает нужный срез."""
    data = client.get("/wheels", params={"limit": 2, "offset": 1}).json()
    assert [w["id"] for w in data] == [2, 3]


@pytest.mark.positive
def test_list_empty_result(client):
    """Фильтр без совпадений возвращает 200 и пустой список (не ошибку)."""
    r = client.get("/wheels", params={"diameter": 24})
    assert r.status_code == 200
    assert r.json() == []


# ---------- Негативные ----------
@pytest.mark.negative
def test_list_diameter_not_int(client):
    """diameter=abc → 422 Validation Error."""
    r = client.get("/wheels", params={"diameter": "abc"})
    assert r.status_code == 422
    assert r.json()["error"] == "Validation Error"


@pytest.mark.negative
@pytest.mark.parametrize("value", [12, 25])
def test_list_diameter_out_of_range(client, value):
    """diameter вне диапазона 13–24 → 422."""
    assert client.get("/wheels", params={"diameter": value}).status_code == 422


@pytest.mark.negative
def test_list_invalid_bolt_pattern(client):
    """Неверный формат PCD (5-112) → 422."""
    assert client.get("/wheels", params={"bolt_pattern": "5-112"}).status_code == 422


@pytest.mark.negative
@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 101}, {"offset": -1}])
def test_list_invalid_pagination(client, params):
    """Недопустимые limit/offset → 422."""
    assert client.get("/wheels", params=params).status_code == 422


@pytest.mark.negative
def test_list_min_price_greater_than_max(client):
    """min_price > max_price → 400 Bad Request."""
    r = client.get("/wheels", params={"min_price": 100000, "max_price": 1000})
    assert r.status_code == 400
    assert r.json()["error"] == "Bad Request"
