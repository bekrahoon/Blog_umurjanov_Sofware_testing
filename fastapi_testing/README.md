# Wheels Shop API — тестирование FastAPI

Учебный API каталога автомобильных дисков: LIST/DETAIL, позитивные и негативные тесты,
обработка ошибок (400, 404, 405, 422, 500, 502, 504) и автоматический отчёт в Word.

## Структура
```
app/main.py            — API (эндпоинты + обработчики ошибок)
tests/conftest.py      — фикстуры, mock поставщика, сбор результатов в reports/results.json
tests/test_list.py     — тесты GET /wheels (LIST)
tests/test_detail.py   — тесты GET /wheels/{id} (DETAIL)
tests/test_errors.py   — тесты серверных ошибок 404/500/502/504
generate_report.py     — документация тестов через python-docx
reports/               — скриншоты Swagger и итоговый FastAPI_test_report.docx
```

## Запуск
```bash
cd fastapi_testing
pip install -r requirements.txt
uvicorn app.main:app --reload     # документация: http://127.0.0.1:8000/docs
pytest -v                          # 32 теста
python generate_report.py          # -> reports/FastAPI_test_report.docx
```

## Отчёт
📄 **[reports/REPORT.md](reports/REPORT.md)** — результаты всех тестов и скриншоты Swagger (LIST/DETAIL).
Word-версия: [reports/FastAPI_test_report.docx](reports/FastAPI_test_report.docx)
