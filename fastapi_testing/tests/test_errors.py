"""Тесты обработки серверных ошибок: 404, 500, 502, 504"""
import pytest


@pytest.mark.positive
def test_stock_success(client, mock_supplier):
    """Поставщик доступен → 200 и остаток на складе."""
    mock_supplier(stock=12)
    r = client.get("/wheels/1/stock")
    assert r.status_code == 200
    assert r.json() == {"wheel_id": 1, "supplier_stock": 12}


@pytest.mark.negative
def test_unknown_route_404(client):
    """Несуществующий маршрут /unknown → 404 в едином формате ошибки."""
    r = client.get("/unknown")
    assert r.status_code == 404
    assert set(r.json()) == {"status_code", "error", "detail"}


@pytest.mark.negative
def test_stock_wheel_not_found_404(client, mock_supplier):
    """Остаток для несуществующего диска → 404 (поставщик не вызывается)."""
    mock_supplier(stock=5)
    assert client.get("/wheels/999/stock").status_code == 404


@pytest.mark.negative
def test_supplier_connection_error_502(client, mock_supplier, httpx_errors):
    """Поставщик недоступен (ConnectError) → 502 Bad Gateway."""
    mock_supplier(exc=httpx_errors["connect"])
    r = client.get("/wheels/1/stock")
    assert r.status_code == 502
    assert r.json()["error"] == "Bad Gateway"


@pytest.mark.negative
def test_supplier_bad_status_502(client, mock_supplier, httpx_errors):
    """Поставщик вернул 503 → наш API отвечает 502 Bad Gateway."""
    mock_supplier(exc=httpx_errors["bad_status"])
    assert client.get("/wheels/1/stock").status_code == 502


@pytest.mark.negative
def test_supplier_timeout_504(client, mock_supplier, httpx_errors):
    """Поставщик не ответил вовремя (Timeout) → 504 Gateway Timeout."""
    mock_supplier(exc=httpx_errors["timeout"])
    r = client.get("/wheels/1/stock")
    assert r.status_code == 504
    assert r.json()["error"] == "Gateway Timeout"


@pytest.mark.negative
def test_unexpected_error_500(client, mock_supplier):
    """Непредвиденное исключение в коде → 500, без утечки трейсбека."""
    mock_supplier(exc=ValueError("secret internal bug"))
    r = client.get("/wheels/1/stock")
    assert r.status_code == 500
    body = r.json()
    assert body["error"] == "Internal Server Error"
    assert "secret" not in body["detail"]
