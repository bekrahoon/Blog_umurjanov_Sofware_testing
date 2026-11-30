# Отчёт о тестировании FastAPI — Wheels Shop API

**Дата запуска:** 30.11.2026 13:07  
**Итог:** 32/32 пройдено (позитивных: 13, негативных: 19)

Полная версия в Word: [FastAPI_test_report.docx](FastAPI_test_report.docx)

## Документация Swagger

**LIST** — `GET /wheels?bolt_pattern=5x112&limit=2`

![LIST](screenshots/02_list.png)

**DETAIL** — `GET /wheels/1`

![DETAIL](screenshots/03_detail.png)

**DETAIL 404** — `GET /wheels/999`

![404](screenshots/04_detail_404.png)

## Все тесты

| № | Тест | Тип | Описание | Результат |
|---|---|---|---|---|
| 1 | `test_detail.py::test_detail_returns_200` | Позитивный | GET /wheels/1 возвращает 200 и диск с id=1. | ✅ PASSED |
| 2 | `test_detail.py::test_detail_correct_data` | Позитивный | DETAIL возвращает корректные данные диска (BBS CH-R R19 5x112). | ✅ PASSED |
| 3 | `test_detail.py::test_detail_matches_list_item` | Позитивный | Объект из DETAIL совпадает с тем же объектом из LIST. | ✅ PASSED |
| 4 | `test_detail.py::test_detail_content_type_json` | Позитивный | Ответ DETAIL имеет Content-Type application/json. | ✅ PASSED |
| 5 | `test_detail.py::test_detail_not_found_404` | Негативный | Несуществующий id=999 → 404 Not Found с понятным сообщением. | ✅ PASSED |
| 6 | `test_detail.py::test_detail_id_not_int` | Негативный | id=abc (не число) → 422. | ✅ PASSED |
| 7 | `test_detail.py::test_detail_id_not_positive[0]` | Негативный | id <= 0 → 422 (валидация Path gt=0). | ✅ PASSED |
| 8 | `test_detail.py::test_detail_id_not_positive[-5]` | Негативный | id <= 0 → 422 (валидация Path gt=0). | ✅ PASSED |
| 9 | `test_detail.py::test_detail_method_not_allowed` | Негативный | DELETE /wheels/1 (метод не поддерживается) → 405. | ✅ PASSED |
| 10 | `test_errors.py::test_stock_success` | Позитивный | Поставщик доступен → 200 и остаток на складе. | ✅ PASSED |
| 11 | `test_errors.py::test_unknown_route_404` | Негативный | Несуществующий маршрут /unknown → 404 в едином формате ошибки. | ✅ PASSED |
| 12 | `test_errors.py::test_stock_wheel_not_found_404` | Негативный | Остаток для несуществующего диска → 404 (поставщик не вызывается). | ✅ PASSED |
| 13 | `test_errors.py::test_supplier_connection_error_502` | Негативный | Поставщик недоступен (ConnectError) → 502 Bad Gateway. | ✅ PASSED |
| 14 | `test_errors.py::test_supplier_bad_status_502` | Негативный | Поставщик вернул 503 → наш API отвечает 502 Bad Gateway. | ✅ PASSED |
| 15 | `test_errors.py::test_supplier_timeout_504` | Негативный | Поставщик не ответил вовремя (Timeout) → 504 Gateway Timeout. | ✅ PASSED |
| 16 | `test_errors.py::test_unexpected_error_500` | Негативный | Непредвиденное исключение в коде → 500, без утечки трейсбека. | ✅ PASSED |
| 17 | `test_list.py::test_list_returns_200_and_list` | Позитивный | GET /wheels возвращает 200 и список всех дисков. | ✅ PASSED |
| 18 | `test_list.py::test_list_item_has_all_fields` | Позитивный | Каждый элемент списка содержит все поля модели Wheel. | ✅ PASSED |
| 19 | `test_list.py::test_list_filter_by_diameter` | Позитивный | Фильтр diameter=18 возвращает только диски R18. | ✅ PASSED |
| 20 | `test_list.py::test_list_filter_by_bolt_pattern` | Позитивный | Фильтр bolt_pattern=5x112 возвращает только диски с PCD 5x112. | ✅ PASSED |
| 21 | `test_list.py::test_list_filter_in_stock` | Позитивный | Фильтр in_stock=true возвращает только диски в наличии. | ✅ PASSED |
| 22 | `test_list.py::test_list_filter_price_range` | Позитивный | Фильтр по цене min_price/max_price работает корректно. | ✅ PASSED |
| 23 | `test_list.py::test_list_pagination` | Позитивный | Пагинация limit/offset возвращает нужный срез. | ✅ PASSED |
| 24 | `test_list.py::test_list_empty_result` | Позитивный | Фильтр без совпадений возвращает 200 и пустой список (не ошибку). | ✅ PASSED |
| 25 | `test_list.py::test_list_diameter_not_int` | Негативный | diameter=abc → 422 Validation Error. | ✅ PASSED |
| 26 | `test_list.py::test_list_diameter_out_of_range[12]` | Негативный | diameter вне диапазона 13–24 → 422. | ✅ PASSED |
| 27 | `test_list.py::test_list_diameter_out_of_range[25]` | Негативный | diameter вне диапазона 13–24 → 422. | ✅ PASSED |
| 28 | `test_list.py::test_list_invalid_bolt_pattern` | Негативный | Неверный формат PCD (5-112) → 422. | ✅ PASSED |
| 29 | `test_list.py::test_list_invalid_pagination[params0]` | Негативный | Недопустимые limit/offset → 422. | ✅ PASSED |
| 30 | `test_list.py::test_list_invalid_pagination[params1]` | Негативный | Недопустимые limit/offset → 422. | ✅ PASSED |
| 31 | `test_list.py::test_list_invalid_pagination[params2]` | Негативный | Недопустимые limit/offset → 422. | ✅ PASSED |
| 32 | `test_list.py::test_list_min_price_greater_than_max` | Негативный | min_price > max_price → 400 Bad Request. | ✅ PASSED |
