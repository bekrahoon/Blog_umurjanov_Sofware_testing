"""
Wheels Shop API — каталог автомобильных дисков.

Эндпоинты:
    GET /wheels               — LIST: список дисков (фильтры + пагинация)
    GET /wheels/{wheel_id}    — DETAIL: один диск по ID
    GET /wheels/{wheel_id}/stock — остаток у внешнего поставщика (502 / 504)

Обработка ошибок: 400, 404, 422, 500, 502, 504 — единый JSON-формат.
"""
from typing import List, Optional

import httpx
from fastapi import Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

app = FastAPI(
    title="Wheels Shop API",
    description="Учебный API каталога автомобильных дисков (тестирование FastAPI).",
    version="1.0.0",
)


# ---------- Модели ----------
class Wheel(BaseModel):
    id: int
    brand: str
    model: str
    diameter: int          # R, дюймы
    width: float           # J
    bolt_pattern: str      # PCD, например "5x112"
    et: int                # вылет, мм
    price: int             # сом
    in_stock: bool


class ErrorResponse(BaseModel):
    status_code: int
    error: str
    detail: str


class StockResponse(BaseModel):
    wheel_id: int
    supplier_stock: int


# ---------- "База данных" ----------
WHEELS = {
    1: Wheel(id=1, brand="BBS", model="CH-R", diameter=19, width=8.5, bolt_pattern="5x112", et=35, price=95000, in_stock=True),
    2: Wheel(id=2, brand="OZ Racing", model="Ultraleggera", diameter=18, width=8.0, bolt_pattern="5x112", et=45, price=72000, in_stock=True),
    3: Wheel(id=3, brand="Enkei", model="RPF1", diameter=17, width=7.5, bolt_pattern="5x114.3", et=48, price=48000, in_stock=False),
    4: Wheel(id=4, brand="Vossen", model="HF-5", diameter=20, width=9.0, bolt_pattern="5x120", et=30, price=130000, in_stock=True),
    5: Wheel(id=5, brand="Replica", model="MB 551", diameter=18, width=8.0, bolt_pattern="5x112", et=43, price=38000, in_stock=True),
    6: Wheel(id=6, brand="Rays", model="TE37", diameter=16, width=7.0, bolt_pattern="4x100", et=40, price=85000, in_stock=False),
}

ERROR_RESPONSES = {
    404: {"model": ErrorResponse, "description": "Ресурс не найден"},
    422: {"model": ErrorResponse, "description": "Ошибка валидации параметров"},
    500: {"model": ErrorResponse, "description": "Внутренняя ошибка сервера"},
}


# ---------- Внешний сервис поставщика ----------
class SupplierClient:
    BASE_URL = "https://supplier.example.com/api"

    def get_stock(self, wheel_id: int) -> int:
        response = httpx.get(f"{self.BASE_URL}/stock/{wheel_id}", timeout=3.0)
        response.raise_for_status()
        return int(response.json()["stock"])


def get_supplier() -> SupplierClient:
    return SupplierClient()


# ---------- Обработчики ошибок (единый формат) ----------
def error_json(status_code: int, error: str, detail: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"status_code": status_code, "error": error, "detail": detail},
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    names = {400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed",
             502: "Bad Gateway", 504: "Gateway Timeout"}
    return error_json(exc.status_code, names.get(exc.status_code, "HTTP Error"), str(exc.detail))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    field = ".".join(str(p) for p in first.get("loc", []))
    return error_json(422, "Validation Error", f"{field}: {first.get('msg')}")


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return error_json(500, "Internal Server Error", "Внутренняя ошибка сервера")


# ---------- Эндпоинты ----------
@app.get("/", tags=["Service"])
def root():
    return {"message": "Wheels Shop API", "docs": "/docs"}


@app.get("/wheels", response_model=List[Wheel], tags=["Wheels"],
         summary="LIST — список дисков", responses={400: {"model": ErrorResponse}, 422: ERROR_RESPONSES[422]})
def list_wheels(
    diameter: Optional[int] = Query(None, ge=13, le=24, description="Диаметр R (13–24)"),
    bolt_pattern: Optional[str] = Query(None, pattern=r"^\d{1,2}x\d{2,3}(\.\d)?$", description="PCD, например 5x112"),
    in_stock: Optional[bool] = Query(None, description="Только в наличии"),
    min_price: Optional[int] = Query(None, ge=0),
    max_price: Optional[int] = Query(None, ge=0),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=400, detail="min_price не может быть больше max_price")

    result = list(WHEELS.values())
    if diameter is not None:
        result = [w for w in result if w.diameter == diameter]
    if bolt_pattern is not None:
        result = [w for w in result if w.bolt_pattern == bolt_pattern]
    if in_stock is not None:
        result = [w for w in result if w.in_stock == in_stock]
    if min_price is not None:
        result = [w for w in result if w.price >= min_price]
    if max_price is not None:
        result = [w for w in result if w.price <= max_price]
    return result[offset: offset + limit]


@app.get("/wheels/{wheel_id}", response_model=Wheel, tags=["Wheels"],
         summary="DETAIL — диск по ID", responses={404: ERROR_RESPONSES[404], 422: ERROR_RESPONSES[422]})
def get_wheel(wheel_id: int = Path(..., gt=0, description="ID диска")):
    wheel = WHEELS.get(wheel_id)
    if wheel is None:
        raise HTTPException(status_code=404, detail=f"Диск с id={wheel_id} не найден")
    return wheel


@app.get("/wheels/{wheel_id}/stock", response_model=StockResponse, tags=["Wheels"],
         summary="Остаток у поставщика",
         responses={**ERROR_RESPONSES,
                    502: {"model": ErrorResponse, "description": "Поставщик недоступен / вернул ошибку"},
                    504: {"model": ErrorResponse, "description": "Поставщик не ответил вовремя"}})
def get_wheel_stock(wheel_id: int = Path(..., gt=0), supplier: SupplierClient = Depends(get_supplier)):
    if wheel_id not in WHEELS:
        raise HTTPException(status_code=404, detail=f"Диск с id={wheel_id} не найден")
    try:
        stock = supplier.get_stock(wheel_id)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Сервис поставщика не ответил вовремя")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Сервис поставщика недоступен")
    return StockResponse(wheel_id=wheel_id, supplier_stock=stock)
