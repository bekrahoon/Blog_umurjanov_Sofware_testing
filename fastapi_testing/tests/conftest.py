import json
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import app, get_supplier

RESULTS = []
REPORTS_DIR = Path(__file__).resolve().parent.parent / "reports"


# ---------- Фикстуры ----------
@pytest.fixture
def client():
    # raise_server_exceptions=False — чтобы проверять ответ 500, а не падение теста
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


class FakeSupplier:
    """Подменяет внешний сервис поставщика."""
    def __init__(self, stock=None, exc=None):
        self.stock, self.exc = stock, exc

    def get_stock(self, wheel_id):
        if self.exc:
            raise self.exc
        return self.stock


@pytest.fixture
def mock_supplier():
    def _set(stock=None, exc=None):
        app.dependency_overrides[get_supplier] = lambda: FakeSupplier(stock, exc)
    return _set


@pytest.fixture
def httpx_errors():
    req = httpx.Request("GET", "https://supplier.example.com/api/stock/1")
    return {
        "connect": httpx.ConnectError("Connection refused", request=req),
        "timeout": httpx.ReadTimeout("Timed out", request=req),
        "bad_status": httpx.HTTPStatusError(
            "503", request=req, response=httpx.Response(503, request=req)),
    }


# ---------- Сбор результатов для отчёта ----------
@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    if rep.when == "call" or (rep.when == "setup" and rep.outcome != "passed"):
        kind = "Позитивный" if item.get_closest_marker("positive") else (
            "Негативный" if item.get_closest_marker("negative") else "—")
        doc = (item.function.__doc__ or "").strip()
        RESULTS.append({
            "id": len(RESULTS) + 1,
            "file": item.fspath.basename,
            "name": item.name,
            "type": kind,
            "description": doc,
            "outcome": rep.outcome.upper(),
            "duration": round(rep.duration, 4),
        })


def pytest_sessionfinish(session, exitstatus):
    if not RESULTS:
        return
    REPORTS_DIR.mkdir(exist_ok=True)
    data = {"generated": time.strftime("%d.%m.%Y %H:%M"), "tests": RESULTS}
    (REPORTS_DIR / "results.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
