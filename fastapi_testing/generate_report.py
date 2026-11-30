"""
Генерация документации тестов (Word .docx) с помощью библиотеки python-docx.
Данные берутся из reports/results.json, который pytest создаёт автоматически (tests/conftest.py).

Запуск:  pytest  ->  python generate_report.py
"""
import json
from collections import Counter
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

BASE = Path(__file__).resolve().parent
REPORTS = BASE / "reports"
SHOTS = REPORTS / "screenshots"

GREEN, RED, BLUE = RGBColor(39, 174, 96), RGBColor(192, 57, 43), RGBColor(44, 62, 80)


def shade(cell, color_hex):
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{color_hex}"/>'))


def heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.color.rgb = BLUE


def make_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    for i, text in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = text
        for r in cell.paragraphs[0].runs:
            r.font.bold, r.font.color.rgb = True, RGBColor(255, 255, 255)
        shade(cell, "2980B9")
    for row in rows:
        cells = table.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    table.autofit = False
    grid = table._tbl.tblGrid.findall(qn("w:gridCol"))
    for i, w in enumerate(widths):
        grid[i].set(qn("w:w"), str(int(w * 1440)))
        for cell in table.columns[i].cells:
            cell.width = Inches(w)
    return table


def add_screenshot(doc, filename, caption):
    path = SHOTS / filename
    if not path.exists():
        doc.add_paragraph(f"[Скриншот {filename} не найден]")
        return
    doc.add_picture(str(path), width=Inches(6.0))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap = doc.add_paragraph(caption)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.runs[0].italic = True


def generate():
    data = json.loads((REPORTS / "results.json").read_text(encoding="utf-8"))
    tests = data["tests"]
    total = len(tests)
    outcomes = Counter(t["outcome"] for t in tests)
    kinds = Counter(t["type"] for t in tests)
    passed = outcomes.get("PASSED", 0)

    doc = Document()
    doc.styles["Normal"].font.name = "Arial"
    doc.styles["Normal"].font.size = Pt(11)

    # --- Титул ---
    t = doc.add_paragraph()
    run = t.add_run("Отчёт о тестировании FastAPI\nWheels Shop API")
    run.bold, run.font.size, run.font.color.rgb = True, Pt(18), BLUE
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER

    meta = doc.add_paragraph()
    for label, value in [
        ("Студент: ", "Умуржанов Аба-Бекрахун, группа IT-124"),
        ("Дисциплина: ", "Тестирование программного обеспечения"),
        ("Инструменты: ", "FastAPI, pytest, TestClient, python-docx"),
        ("Дата запуска тестов: ", data["generated"]),
    ]:
        meta.add_run(label).bold = True
        meta.add_run(value + "\n")
    meta.add_run("Статус: ").bold = True
    ok = passed == total
    s = meta.add_run(f"{'ВСЕ ТЕСТЫ ПРОЙДЕНЫ' if ok else 'ЕСТЬ ПАДАЮЩИЕ ТЕСТЫ'} ({passed}/{total})")
    s.bold, s.font.color.rgb = True, GREEN if ok else RED

    # --- 1. Описание API ---
    heading(doc, "1. Описание API")
    doc.add_paragraph(
        "Wheels Shop API — каталог автомобильных дисков. Реализованы LIST и DETAIL эндпоинты, "
        "эндпоинт обращения к внешнему сервису поставщика и единая обработка ошибок: "
        "все ошибки возвращаются в формате {status_code, error, detail}.")
    make_table(doc, ["Метод", "Эндпоинт", "Назначение", "Коды ответа"], [
        ("GET", "/wheels", "LIST — список дисков, фильтры diameter, bolt_pattern, in_stock, цена, пагинация", "200, 400, 422"),
        ("GET", "/wheels/{wheel_id}", "DETAIL — один диск по ID", "200, 404, 422"),
        ("GET", "/wheels/{wheel_id}/stock", "Остаток у внешнего поставщика", "200, 404, 500, 502, 504"),
    ], [0.7, 1.8, 3.0, 1.3])

    # --- 2. Скриншоты документации ---
    heading(doc, "2. Документация Swagger (/docs)")
    add_screenshot(doc, "01_docs_overview.png", "Рис. 1 — Swagger UI: список эндпоинтов")
    add_screenshot(doc, "02_list.png", "Рис. 2 — LIST: GET /wheels?bolt_pattern=5x112&limit=2 → 200")
    add_screenshot(doc, "03_detail.png", "Рис. 3 — DETAIL: GET /wheels/1 → 200")
    add_screenshot(doc, "04_detail_404.png", "Рис. 4 — DETAIL: GET /wheels/999 → 404 Not Found")

    # --- 3. Обработка ошибок ---
    heading(doc, "3. Обработка ошибок")
    make_table(doc, ["Код", "Когда возникает", "Как обрабатывается"], [
        ("400", "min_price > max_price", "HTTPException(400)"),
        ("404", "Диск не найден / несуществующий маршрут", "HTTPException(404) + общий обработчик"),
        ("405", "Неподдерживаемый HTTP-метод", "Обработчик StarletteHTTPException"),
        ("422", "Неверный тип или диапазон параметра", "Обработчик RequestValidationError"),
        ("500", "Непредвиденное исключение в коде", "Глобальный обработчик Exception, трейсбек скрыт"),
        ("502", "Поставщик недоступен или вернул ошибку", "httpx.HTTPError → HTTPException(502)"),
        ("504", "Поставщик не ответил вовремя", "httpx.TimeoutException → HTTPException(504)"),
    ], [0.6, 2.8, 3.4])
    doc.add_paragraph(
        "Ошибки 500/502/504 тестируются подменой внешнего сервиса через "
        "app.dependency_overrides (mock), поэтому тесты не зависят от реальной сети.")

    # --- 4. Сводка ---
    heading(doc, "4. Итоги тестирования")
    make_table(doc, ["Всего", "Позитивных", "Негативных", "Пройдено", "Упало"], [
        (total, kinds.get("Позитивный", 0), kinds.get("Негативный", 0), passed,
         outcomes.get("FAILED", 0) + outcomes.get("ERROR", 0)),
    ], [1.3] * 5)

    # --- 5. Все тесты ---
    heading(doc, "5. Список всех тестов")
    table = make_table(doc, ["№", "Тест", "Тип", "Описание проверки", "Результат"],
                       [(t["id"], f'{t["file"]}::{t["name"]}', t["type"], t["description"], t["outcome"])
                        for t in tests],
                       [0.35, 1.85, 1.1, 2.8, 0.85])
    for row in table.rows[1:]:
        for p in row.cells[1].paragraphs:
            for r in p.runs:
                r.font.size = Pt(8)
        res = row.cells[4]
        for r in res.paragraphs[0].runs:
            r.font.bold = True
            r.font.color.rgb = GREEN if res.text == "PASSED" else RED

    write_markdown(data, total, passed, kinds)
    out = REPORTS / "FastAPI_test_report.docx"
    doc.save(out)
    print(f"Отчёт сохранён: {out}")


def write_markdown(data, total, passed, kinds):
    """Тот же отчёт в Markdown — GitHub показывает его прямо на странице репозитория."""
    lines = [
        "# Отчёт о тестировании FastAPI — Wheels Shop API", "",
        f"**Дата запуска:** {data['generated']}  ",
        f"**Итог:** {passed}/{total} пройдено "
        f"(позитивных: {kinds.get('Позитивный', 0)}, негативных: {kinds.get('Негативный', 0)})", "",
        "Полная версия в Word: [FastAPI_test_report.docx](FastAPI_test_report.docx)", "",
        "## Документация Swagger", "",
        "**LIST** — `GET /wheels?bolt_pattern=5x112&limit=2`", "", "![LIST](screenshots/02_list.png)", "",
        "**DETAIL** — `GET /wheels/1`", "", "![DETAIL](screenshots/03_detail.png)", "",
        "**DETAIL 404** — `GET /wheels/999`", "", "![404](screenshots/04_detail_404.png)", "",
        "## Все тесты", "",
        "| № | Тест | Тип | Описание | Результат |", "|---|---|---|---|---|",
    ]
    for t in data["tests"]:
        mark = "✅ PASSED" if t["outcome"] == "PASSED" else "❌ " + t["outcome"]
        lines.append(f"| {t['id']} | `{t['file']}::{t['name']}` | {t['type']} | {t['description']} | {mark} |")
    (REPORTS / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    generate()
