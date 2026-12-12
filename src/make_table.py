from __future__ import annotations

import json
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "table"
OUT.mkdir(parents=True, exist_ok=True)
METRICS = json.loads((ROOT / "assets" / "metrics.json").read_text(encoding="utf-8"))
METADATA = json.loads((ROOT / "assets" / "metadata.json").read_text(encoding="utf-8"))

NAVY = "082B54"
BLUE = "0868AC"
CYAN = "00A9CE"
LIGHT = "EAF3F8"
GREEN = "DDF2E9"
RED = "FCE5E5"
GRAY = "607284"
WHITE = "FFFFFF"
THIN = Side(style="thin", color="DCE6ED")


def style_header(ws, row: int, start: int, end: int) -> None:
    for cell in ws.iter_cols(min_col=start, max_col=end, min_row=row, max_row=row):
        for item in cell:
            item.fill = PatternFill("solid", fgColor=NAVY)
            item.font = Font(color=WHITE, bold=True, size=10)
            item.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            item.border = Border(bottom=THIN)
    ws.row_dimensions[row].height = 36


def title(ws, text: str, subtitle: str, columns: int) -> None:
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=columns)
    ws.cell(1, 1, text)
    ws.cell(1, 1).font = Font(size=17, bold=True, color=NAVY)
    ws.cell(1, 1).alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 30
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=columns)
    ws.cell(2, 1, subtitle)
    ws.cell(2, 1).font = Font(size=9, color=GRAY, italic=True)
    ws.cell(2, 1).alignment = Alignment(wrap_text=True)
    ws.row_dimensions[2].height = 30


def auto_width(ws, limits: dict[int, float] | None = None) -> None:
    for column in range(1, ws.max_column + 1):
        if limits and column in limits:
            ws.column_dimensions[get_column_letter(column)].width = limits[column]
            continue
        length = max(len(str(ws.cell(row, column).value or "")) for row in range(1, ws.max_row + 1))
        ws.column_dimensions[get_column_letter(column)].width = min(max(length + 2, 11), 26)


def build_comparison(wb: Workbook) -> None:
    ws = wb.active
    ws.title = "Главное сравнение"
    title(ws, "Сравнение управляющего цикла без нейросети и с нейросетью",
          "Среднее по 20 независимым модельным эпизодам; ±95% ДИ. Не является результатом испытаний реального протеза.", 15)
    headers = [
        "Сценарий", "n", "RMSE без NN, °", "RMSE с NN, °", "Δ RMSE, %",
        "RMSE после события без NN, °", "RMSE после события с NN, °", "Δ после события, %",
        "Пик без NN, °", "Пик с NN, °", "Возврат без NN, с", "Возврат с NN, с",
        "Демпфирование RMSE без NN", "Демпфирование RMSE с NN", "Вывод",
    ]
    for index, value in enumerate(headers, 1):
        ws.cell(4, index, value)
    style_header(ws, 4, 1, len(headers))
    scenario_names = {
        "nominal": "Номинальная серия · J,k варьируются",
        "load_step": "Скачок нагрузки · +50% J",
        "terrain_change": "Смена опоры · +65% k",
    }
    for row, key in enumerate(["nominal", "load_step", "terrain_change"], 5):
        data = METRICS["repeated"][key]
        base = data["baseline"]
        nn = data["neural"]
        rmse_delta = 100 * (1 - nn["rmse_deg"]["mean"] / base["rmse_deg"]["mean"])
        is_nominal = key == "nominal"
        post_delta = None if is_nominal else 100 * (1 - nn["post_event_rmse_deg"]["mean"] / base["post_event_rmse_deg"]["mean"])
        conclusion = (
            "Средняя ошибка ниже, пик чуть выше: NN нужна не ради номинала"
            if is_nominal else
            "Устойчивый выигрыш после изменения объекта; интервалы не перекрываются"
        )
        values = [
            scenario_names[key], 20,
            base["rmse_deg"]["mean"], nn["rmse_deg"]["mean"], rmse_delta,
            None if is_nominal else base["post_event_rmse_deg"]["mean"],
            None if is_nominal else nn["post_event_rmse_deg"]["mean"], post_delta,
            base["peak_error_deg"]["mean"], nn["peak_error_deg"]["mean"],
            None if is_nominal else base["recovery_s"]["mean"], None if is_nominal else nn["recovery_s"]["mean"],
            base["damping_rmse"]["mean"] if is_nominal else base["post_event_damping_rmse"]["mean"],
            nn["damping_rmse"]["mean"] if is_nominal else nn["post_event_damping_rmse"]["mean"],
            conclusion,
        ]
        for column, value in enumerate(values, 1):
            cell = ws.cell(row, column, value)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = Border(bottom=THIN)
            if row % 2:
                cell.fill = PatternFill("solid", fgColor="F7FAFC")
        ws.row_dimensions[row].height = 54
        ws.cell(row, 5).number_format = '0.0"%";[Red]-0.0"%"'
        ws.cell(row, 8).number_format = '0.0"%";[Red]-0.0"%"'
        for column in [3, 4, 6, 7, 9, 10, 11, 12, 13, 14]:
            ws.cell(row, column).number_format = "0.000"
        ws.cell(row, 5).fill = PatternFill("solid", fgColor=GREEN if rmse_delta >= 0 else RED)
        if post_delta is not None:
            ws.cell(row, 8).fill = PatternFill("solid", fgColor=GREEN if post_delta >= 0 else RED)
    ws.cell(9, 1, "Доверительные интервалы")
    ws.cell(9, 1).font = Font(bold=True, color=NAVY)
    ci_headers = ["Сценарий", "Метрика", "Без NN · среднее", "−95% ДИ", "+95% ДИ", "С NN · среднее", "−95% ДИ", "+95% ДИ"]
    for index, value in enumerate(ci_headers, 1):
        ws.cell(10, index, value)
    style_header(ws, 10, 1, len(ci_headers))
    row = 11
    for key in ["load_step", "terrain_change"]:
        for controller in ["baseline", "neural"]:
            pass
        metric = METRICS["repeated"][key]["baseline"]["post_event_rmse_deg"]
        neural = METRICS["repeated"][key]["neural"]["post_event_rmse_deg"]
        values = [scenario_names[key], "RMSE после события, °", metric["mean"], metric["mean"] - metric["ci95"],
                  metric["mean"] + metric["ci95"], neural["mean"], neural["mean"] - neural["ci95"], neural["mean"] + neural["ci95"]]
        for column, value in enumerate(values, 1):
            ws.cell(row, column, value)
            ws.cell(row, column).border = Border(bottom=THIN)
            ws.cell(row, column).alignment = Alignment(wrap_text=True)
        row += 1
    chart = BarChart()
    chart.type = "col"
    chart.style = 10
    chart.title = "RMSE после возмущения"
    chart.y_axis.title = "Ошибка, °"
    chart.x_axis.title = "Сценарий"
    data = Reference(ws, min_col=6, max_col=7, min_row=4, max_row=7)
    categories = Reference(ws, min_col=1, min_row=5, max_row=7)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(categories)
    chart.height = 8
    chart.width = 17
    ws.add_chart(chart, "J10")
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = "A4:O7"
    auto_width(ws, {1: 34, 2: 7, 15: 44})


def build_representative(wb: Workbook) -> None:
    ws = wb.create_sheet("Эпизоды и отказы")
    title(ws, "Представительные эпизоды и отказные сценарии",
          "Один зафиксированный seed на сценарий; для статистических выводов используется лист «Главное сравнение».", 12)
    headers = ["Сценарий", "Контур", "RMSE, °", "RMSE после события, °", "Пик, °", "p95 |e|, °",
               "Возврат, с", "RMSE c", "RMSE c после события", "Fallback, %", "Обнаружение, с", "Интерпретация"]
    for index, value in enumerate(headers, 1):
        ws.cell(4, index, value)
    style_header(ws, 4, 1, len(headers))
    names = {
        "nominal": "Штатный цикл",
        "load_step": "Скачок нагрузки",
        "terrain_change": "Смена опоры",
        "sensor_drift": "Дрейф гироскопа",
        "packet_loss": "Потеря пакетов",
    }
    row = 5
    for key, name in names.items():
        for controller in ["baseline", "neural"]:
            data = METRICS["representative"][key][controller]
            detection = data.get("fault_detection_s", data.get("stale_detection_s"))
            if key == "sensor_drift":
                conclusion = "Дрейф обнаружен, нейросетевая добавка отключена" if controller == "neural" else "База не использует гироскоп для компенсации"
            elif key == "packet_loss":
                conclusion = "Старые пакеты отклонены, затем поток восстановлен" if controller == "neural" else "В базовом контуре нет NN-зависимости от потока"
            elif key == "nominal":
                conclusion = "Небольшой проигрыш NN: адаптация не нужна" if controller == "neural" else "Минимальная ошибка в точке настройки"
            else:
                conclusion = "Компенсация уменьшает отклонение от эталона" if controller == "neural" else "Фиксированный закон не учитывает изменение объекта"
            values = [name, "С NN" if controller == "neural" else "Без NN", data["rmse_deg"], data.get("post_event_rmse_deg"),
                      data["peak_error_deg"], data["p95_abs_error_deg"], data.get("recovery_s"), data["damping_rmse"],
                      data.get("post_event_damping_rmse"), 100 * data["fallback_fraction"], detection, conclusion]
            for column, value in enumerate(values, 1):
                cell = ws.cell(row, column, value)
                cell.border = Border(bottom=THIN)
                cell.alignment = Alignment(vertical="center", wrap_text=True)
                if controller == "neural":
                    cell.fill = PatternFill("solid", fgColor="F0FAFC")
            ws.row_dimensions[row].height = 38
            row += 1
    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A4:L{row - 1}"
    auto_width(ws, {1: 24, 2: 12, 12: 48})


def build_parameters(wb: Workbook) -> None:
    ws = wb.create_sheet("Параметры объекта")
    title(ws, "Параметры протеза, влияющие на управляющий цикл",
          "Значения относятся к учебной обобщённой модели, а не к паспорту Ottobock или другого коммерческого изделия.", 6)
    headers = ["Параметр", "Номинал / диапазон", "Единицы", "Влияние на контур", "Как учитывается", "Риск ошибки"]
    for index, value in enumerate(headers, 1):
        ws.cell(4, index, value)
    style_header(ws, 4, 1, len(headers))
    rows = [
        ["Эффективная инерция J", "0,055; обучение 0,045–0,068; тест +50%", "кг·м²", "Меняет инерционный отклик и оптимальное c = 2√(Jk)", "NN-компенсация; варьирование по эпизодам", "Недооценка J → недостаточное демпфирование"],
        ["Жёсткость k", "35; обучение 27–45; тест +65%", "Н·м/рад", "Меняет собственную частоту и требуемое демпфирование", "Сценарий смены опоры; ограничение Δc", "Переизбыток c → вялый отклик"],
        ["Коэффициент демпфирования c", "0,4–8,0", "Н·м·с/рад", "Непосредственное управляющее воздействие гидравлики", "Насыщение и журналирование фактического c", "Команда вне физических ограничений"],
        ["Постоянная клапана τv", "0,04; обучение 0,03–0,055", "с", "Задержка реализации целевого c", "PID 100 Гц, anti-windup", "Сравнение по запрошенной, а не фактической команде"],
        ["Период дискретизации Δt", "0,01", "с", "Цикл датчиков и PID", "Единая шкала времени", "Джиттер и наложение спектров"],
        ["Окно признаков", "20 отсчётов = 0,20", "с", "Контекст для оценки возмущения", "Только прошлые и текущие отсчёты", "Смешение фаз и дополнительная задержка"],
        ["Частота инференса", "50", "Гц", "Обновление поправки каждые 20 мс", "Удержание команды между вызовами", "Устаревшая поправка"],
        ["Бюджет packet age", "45", "мс", "Допустимая свежесть входа", "Watchdog и возврат к c₀(φ)", "Работа по старому пакету"],
        ["Поток телеметрии", "7,2 КБ/с · 25,92 МБ/ч", "—", "Объём хранения и буфера", "RAW append-only; буфер 15 мин = 6,48 МБ", "Потеря контекста эпизода"],
    ]
    for row_index, values in enumerate(rows, 5):
        for column, value in enumerate(values, 1):
            cell = ws.cell(row_index, column, value)
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            cell.border = Border(bottom=THIN)
        ws.row_dimensions[row_index].height = 58
    ws.freeze_panes = "A5"
    auto_width(ws, {1: 29, 2: 35, 3: 17, 4: 43, 5: 40, 6: 42})


def build_protocol(wb: Workbook) -> None:
    ws = wb.create_sheet("Протокол")
    title(ws, "Паспорт воспроизводимого эксперимента",
          "Каждая цифра в таблице может быть восстановлена из исходного кода, конфигурации и версии модели.", 4)
    rows = [
        ("Статус", "Учебная симуляция", "Не клинический результат", "Обязательная оговорка"),
        ("Seed", METADATA["seed"], "Фиксированный", "Повторная генерация"),
        ("Модель", "MLP 32–32–16–1, ReLU", "Выход Δĉ", "50 Гц"),
        ("Окно", "20 отсчётов", "200 мс", "Причинные признаки"),
        ("Обучающие эпизоды", METADATA["training"]["episodes"], "2 раунда агрегации", "Сбор на замкнутом контуре"),
        ("Обучающие окна", METADATA["training"]["samples"], "Групповой split", "Эпизоды не пересекаются"),
        ("Тестовая серия", "20 эпизодов на сценарий", "95% ДИ", "Независимые seed"),
        ("R² residual · train", METADATA["training"]["train_r2_residual"], "Не является итоговой метрикой контура", "Контроль обучения"),
        ("Инференс p50, мс", METADATA["inference"]["p50_ms"], "Host / NumPy", "Не embedded"),
        ("Инференс p95, мс", METADATA["inference"]["p95_ms"], "Host / NumPy", "Не embedded"),
        ("Инференс p99, мс", METADATA["inference"]["p99_ms"], "Host / NumPy", "Не embedded"),
        ("SHA-256 модели", METADATA["model_sha256"], "Файл assets/model.json", "Идентичность артефакта"),
        ("Допуск восстановления", "±0,75°", "Скользящий RMSE 100 мс", "Удержание 250 мс"),
        ("Ограничение поправки", "±2,5 Н·м·с/рад", "Deadband 0,10", "Фильтр 0,4/0,6"),
    ]
    headers = ["Параметр", "Значение", "Условие", "Назначение"]
    for index, value in enumerate(headers, 1):
        ws.cell(4, index, value)
    style_header(ws, 4, 1, len(headers))
    for row_index, values in enumerate(rows, 5):
        for column, value in enumerate(values, 1):
            cell = ws.cell(row_index, column, value)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            cell.border = Border(bottom=THIN)
        ws.row_dimensions[row_index].height = 34
    auto_width(ws, {1: 31, 2: 72, 3: 42, 4: 34})


def main() -> None:
    wb = Workbook()
    build_comparison(wb)
    build_representative(wb)
    build_parameters(wb)
    build_protocol(wb)
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.oddFooter.center.text = "Модельный эксперимент · NeuroStep · 2026"
        ws.oddFooter.center.size = 8
        ws.oddFooter.center.color = GRAY
    path = OUT / "Сравнение_без_NN_и_с_NN.xlsx"
    wb.save(path)
    check = load_workbook(path, data_only=False)
    assert check.sheetnames == ["Главное сравнение", "Эпизоды и отказы", "Параметры объекта", "Протокол"]
    assert check["Главное сравнение"]["D6"].value is not None
    print(path)


if __name__ == "__main__":
    main()
