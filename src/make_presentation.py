from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FIG = ASSETS / "figures"
OUT = ROOT / "presentation"
OUT.mkdir(parents=True, exist_ok=True)
METRICS = json.loads((ASSETS / "metrics.json").read_text(encoding="utf-8"))
METADATA = json.loads((ASSETS / "metadata.json").read_text(encoding="utf-8"))

NAVY = "082B54"
DARK_NAVY = "061F3D"
BLUE = "0868AC"
BRIGHT_BLUE = "154DC4"
CYAN = "00A9CE"
LIGHT = "EAF3F8"
PALE = "F5F8FB"
GRAY = "607284"
DARK = "172B3A"
GREEN = "118A72"
RED = "C94747"
ORANGE = "E88735"
WHITE = "FFFFFF"
FONT = "Arial"
SW, SH = 13.333333, 7.5


def rgb(value: str) -> RGBColor:
    return RGBColor.from_string(value)


def rect(slide, x, y, w, h, fill, line=None, radius=True):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                   Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(line or fill)
    if radius:
        shape.adjustments[0] = 0.08
    return shape


def text(slide, value, x, y, w, h, size=18, color=DARK, bold=False, align=PP_ALIGN.LEFT,
         valign=MSO_ANCHOR.TOP, font=FONT, margin=0.03, line_spacing=1.05):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(margin)
    frame.margin_right = Inches(margin)
    frame.margin_top = Inches(margin)
    frame.margin_bottom = Inches(margin)
    frame.vertical_anchor = valign
    lines = value.split("\n")
    for index, line in enumerate(lines):
        p = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        p.text = line
        p.alignment = align
        p.space_after = Pt(0)
        p.space_before = Pt(0)
        p.line_spacing = line_spacing
        for run in p.runs:
            run.font.name = font
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = rgb(color)
    return shape


def bullets(slide, items, x, y, w, h, size=17, color=DARK, bullet_color=CYAN, gap=9):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = Inches(0.02)
    frame.margin_top = frame.margin_bottom = Inches(0.02)
    for index, item in enumerate(items):
        p = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        p.text = f"●  {item}"
        p.space_after = Pt(gap)
        p.line_spacing = 1.05
        for run in p.runs:
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.color.rgb = rgb(color)
        if p.runs:
            p.runs[0].font.color.rgb = rgb(color)
    return shape


def picture_fit(slide, path, x, y, w, h):
    with Image.open(path) as image:
        iw, ih = image.size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    return slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2),
                                    width=Inches(pw), height=Inches(ph))


def base_slide(prs, title_value, number, subtitle=None, dark=False):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    background = slide.background.fill
    background.solid()
    background.fore_color.rgb = rgb(DARK_NAVY if dark else WHITE)
    if not dark:
        slide.shapes.add_picture(str(ASSETS / "misis_logo.png"), Inches(0.38), Inches(0.19), width=Inches(1.20))
        text(slide, "misis.ru", 12.15, 0.24, 0.75, 0.22, size=7, color=BLUE, align=PP_ALIGN.RIGHT)
        text(slide, title_value, 0.48, 0.82, 12.1, 0.58 if not subtitle else 0.46,
             size=25, color=BRIGHT_BLUE, bold=True)
        if subtitle:
            text(slide, subtitle, 0.50, 1.34, 12.0, 0.33, size=10, color=GRAY)
        text(slide, str(number), 12.45, 7.12, 0.42, 0.20, size=8, color=GRAY, align=PP_ALIGN.RIGHT)
        rect(slide, 0.48, 7.14, 0.36, 0.025, CYAN, radius=False)
    return slide


def section_slide(prs, title_value, subtitle, number):
    slide = base_slide(prs, title_value, number, dark=True)
    slide.shapes.add_picture(str(ASSETS / "misis_logo.png"), Inches(0.45), Inches(0.24), width=Inches(1.35))
    slide.shapes.add_picture(str(ASSETS / "arcs.png"), Inches(-1.25), Inches(-1.40), width=Inches(5.0))
    slide.shapes.add_picture(str(ASSETS / "arcs.png"), Inches(9.65), Inches(4.10), width=Inches(4.9))
    text(slide, title_value, 2.05, 2.65, 9.2, 1.10, size=34, color=WHITE, bold=True,
         align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    text(slide, subtitle, 2.30, 3.85, 8.7, 0.65, size=14, color="A9C5D9", align=PP_ALIGN.CENTER)
    text(slide, str(number), 12.40, 7.08, 0.40, 0.20, size=8, color="8AA5BA", align=PP_ALIGN.RIGHT)
    return slide


def card(slide, x, y, w, h, heading, body, accent=BLUE, fill=PALE, heading_size=14, body_size=11):
    rect(slide, x, y, w, h, fill, line="DDE7EE")
    rect(slide, x, y, 0.055, h, accent, radius=False)
    text(slide, heading, x + 0.18, y + 0.14, w - 0.30, 0.34, size=heading_size, color=accent, bold=True)
    text(slide, body, x + 0.18, y + 0.55, w - 0.32, h - 0.64, size=body_size, color=DARK, line_spacing=1.0)


def table(slide, data, x, y, w, h, widths=None, font_size=11, header_size=10):
    rows, cols = len(data), len(data[0])
    shape = slide.shapes.add_table(rows, cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    if widths:
        for index, width in enumerate(widths):
            tbl.columns[index].width = Inches(width)
    for r in range(rows):
        for c in range(cols):
            cell = tbl.cell(r, c)
            cell.text = str(data[r][c])
            cell.margin_left = cell.margin_right = Inches(0.07)
            cell.margin_top = cell.margin_bottom = Inches(0.05)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(NAVY if r == 0 else (LIGHT if r % 2 else WHITE))
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.LEFT if c in [0, cols - 1] else PP_ALIGN.CENTER
                for run in p.runs:
                    run.font.name = FONT
                    run.font.size = Pt(header_size if r == 0 else font_size)
                    run.font.bold = r == 0
                    run.font.color.rgb = rgb(WHITE if r == 0 else DARK)
    return tbl


def make_arcs():
    path = ASSETS / "arcs.png"
    if path.exists():
        return
    size = 1000
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.arc((40, 40, 960, 960), start=28, end=318, fill=(21, 77, 196, 255), width=125)
    draw.arc((170, 170, 830, 830), start=28, end=318, fill=(8, 104, 172, 255), width=100)
    draw.arc((295, 295, 705, 705), start=28, end=318, fill=(0, 169, 206, 255), width=75)
    image.save(path)


def build():
    make_arcs()
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)
    prs.core_properties.title = "Архитектура системы данных нейросетевого контроллера протеза"
    prs.core_properties.subject = "НИТУ МИСИС · курсовой проект"
    prs.core_properties.author = "Студент НИТУ МИСИС"

    # 1
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    slide.shapes.add_picture(str(ASSETS / "misis_logo.png"), Inches(0.50), Inches(0.28), width=Inches(1.65))
    slide.shapes.add_picture(str(ASSETS / "arcs.png"), Inches(7.65), Inches(-0.55), width=Inches(6.7))
    text(slide, "КУРСОВОЙ ПРОЕКТ · 2026", 0.68, 1.53, 4.5, 0.30, size=11, color=CYAN, bold=True)
    text(slide, "Архитектура системы\nхранения и обработки данных", 0.66, 2.02, 7.15, 1.42,
         size=30, color=NAVY, bold=True, line_spacing=0.95)
    text(slide, "для обучения и мониторинга\nнейросетевого контроллера протеза", 0.69, 3.56, 6.7, 0.88,
         size=21, color=BRIGHT_BLUE, bold=True)
    rect(slide, 0.70, 4.78, 5.75, 0.80, LIGHT, line=LIGHT)
    text(slide, "Учебный сценарий: NN-компенсация демпфирования стопы", 0.94, 4.97, 5.28, 0.40,
         size=13, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    text(slide, "Выполнил: ____________________\nГруппа: __________  ·  Проверил: ____________________", 0.70, 6.22, 7.4, 0.58,
         size=11, color=GRAY)

    # 2
    slide = base_slide(prs, "Если кратко", 2, "Не новый протез, а воспроизводимый контур адаптации и его система данных")
    card(slide, 0.55, 1.83, 4.0, 2.15, "ОБЪЕКТ", "Обобщённая микропроцессорная стопа\nс управляемым гидравлическим демпфером.\n\nВоздействие: целевое c*, а не активный момент.", heading_size=16, body_size=14)
    card(slide, 4.70, 1.83, 4.0, 2.15, "РЕШЕНИЕ", "MLP 32–32–16–1 по окну 200 мс\nоценивает добавку Δĉ к базовому c₀(φ).\n\nPID и защита остаются общими.", heading_size=16, body_size=14)
    card(slide, 8.85, 1.83, 4.0, 2.15, "ДОКАЗАТЕЛЬСТВО", "96 эпизодов · 23 040 окна\n20 независимых тестов на режим\n\nСравнение по RMSE, пику и времени возврата.", heading_size=16, body_size=14)
    rect(slide, 0.55, 4.35, 12.30, 1.52, NAVY)
    text(slide, "Главный результат", 0.84, 4.64, 2.30, 0.35, size=15, color=CYAN, bold=True)
    text(slide, "−78,6%", 3.22, 4.55, 2.0, 0.55, size=30, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(slide, "RMSE после скачка нагрузки", 3.13, 5.17, 2.25, 0.28, size=10, color="BCD2E3", align=PP_ALIGN.CENTER)
    text(slide, "−77,4%", 6.03, 4.55, 2.0, 0.55, size=30, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(slide, "RMSE после смены опоры", 5.90, 5.17, 2.30, 0.28, size=10, color="BCD2E3", align=PP_ALIGN.CENTER)
    text(slide, "0,38 с", 8.94, 4.55, 1.75, 0.55, size=30, color=WHITE, bold=True, align=PP_ALIGN.CENTER)
    text(slide, "обнаружение дрейфа", 8.77, 5.17, 2.10, 0.28, size=10, color="BCD2E3", align=PP_ALIGN.CENTER)
    text(slide, "модельные результаты · n=20", 11.05, 4.77, 1.48, 0.52, size=10, color="BCD2E3", align=PP_ALIGN.CENTER)
    text(slide, "Важно: в точной номинальной настройке NN не обязательна — этот случай также показан.", 0.65, 6.25, 12.0, 0.38, size=14, color=GREEN, bold=True, align=PP_ALIGN.CENTER)

    # 3
    slide = base_slide(prs, "Характеристики протеза", 3, "Параметры учебной модели, не паспорт коммерческого изделия")
    cards = [
        ("МЕХАНИКА", "J = 0,055 кг·м²\nk = 35 Н·м/рад\n1 вращательная степень свободы"),
        ("ГИДРАВЛИКА", "c = 0,4…8,0 Н·м·с/рад\nτv = 0,04 с\nкоманда ≠ фактическое c"),
        ("ДАТЧИКИ", "угол · IMU · нагрузка\nшум и дрейф\nединая шкала времени"),
        ("ЦИКЛ PID", "100 Гц · 10 мс\nanti-windup\nнасыщение и watchdog"),
        ("ЦИКЛ NN", "50 Гц · 20 мс\nокно 200 мс\n|Δĉ| ≤ 2,5"),
        ("ТЕЛЕМЕТРИЯ", "7,2 КБ/с · 25,92 МБ/ч\nбуфер 15 мин = 6,48 МБ\nRAW append-only"),
    ]
    for index, (heading, body) in enumerate(cards):
        col, row = index % 3, index // 3
        card(slide, 0.55 + col * 4.15, 1.85 + row * 2.05, 3.85, 1.73, heading, body, heading_size=14, body_size=13)
    text(slide, "Влияние на контур: cᵣ = 2√(Jk) + cphase(φ) → изменение J или k требует нового демпфирования.", 0.62, 6.15, 12.0, 0.45, size=15, color=NAVY, bold=True, align=PP_ALIGN.CENTER)

    # 4
    slide = base_slide(prs, "Общий вид системы", 4, "Онлайн-управление локально · обучение офлайн · клиент без доступа к приводу")
    picture_fit(slide, FIG / "system_architecture.png", 0.45, 1.55, 12.45, 5.40)

    # 5
    section_slide(prs, "Контур и состояние", "Математика · три нотации · вектор состояния · бихевиорограмма", 5)

    # 6
    slide = base_slide(prs, "Математическая постановка", 6, "Эталон — критически демпфированный отклик той же модели на тот же момент")
    card(slide, 0.55, 1.78, 5.85, 2.02, "ОБЪЕКТ", "θ̇ = ω\nJω̇ = τ(t) − kθ − cω\nτv · ċ = uc − c\n\nxm = [θ, ω, c]ᵀ", heading_size=15, body_size=18)
    card(slide, 6.58, 1.78, 6.25, 2.02, "ЭТАЛОН И БАЗА", "cᵣ = 2ζ√(Jk) + cphase(φ),  ζ = 1\nc₀(φ) = 2√(J₀k₀) + cphase(φ)\n\neθ = θᵣ − θ", heading_size=15, body_size=18)
    card(slide, 0.55, 4.05, 5.85, 1.70, "NN-ПОПРАВКА", "c* = clip(c₀ + Δĉ)\n|Δĉ| ≤ 2,5 Н·м·с/рад\nВыход не является моментом.", heading_size=15, body_size=18)
    card(slide, 6.58, 4.05, 6.25, 1.70, "КРИТЕРИЙ", "L = w₁RMSE(eθ)² + w₂RMSE(c−cᵣ)²\n           + w₃Trec + w₄Nviol  → min\n\nВозврат: допуск ±0,75° · 100/250 мс", heading_size=15, body_size=16)
    text(slide, "PID клапана: uc = clip(c + 0,85ec + 3I − 0,002ċ) · anti-windup · 100 Гц", 0.65, 6.20, 12.0, 0.42, size=15, color=GREEN, bold=True, align=PP_ALIGN.CENTER)

    # 7
    slide = base_slide(prs, "Контур · нотация 1", 7, "Структурная схема: ограниченная NN-поправка внутри базового регулятора")
    picture_fit(slide, FIG / "control_block.png", 0.40, 1.58, 12.55, 5.38)

    # 8
    slide = base_slide(prs, "Контур · нотация 2", 8, "Фазовый автомат: режимы шага и приоритет безопасного состояния")
    picture_fit(slide, FIG / "control_fsm.png", 0.45, 1.60, 12.40, 5.20)

    # 9
    slide = base_slide(prs, "Контур · нотация 3", 9, "DFD: происхождение данных, артефакты и контролируемая публикация модели")
    picture_fit(slide, FIG / "dataflow_dfd.png", 0.42, 1.58, 12.50, 5.37)

    # 10
    slide = base_slide(prs, "Вектор состояния", 10, "Механического состояния недостаточно для диагностики решения и инфраструктуры")
    text(slide, "sₖ = [θ, ω, c, φ, τ, F*z, a, c₀, Δĉ, c*, uc, q, apkt, rgyro, fsafe]ᵀₖ", 0.75, 1.78, 11.9, 0.60, size=21, color=NAVY, bold=True, align=PP_ALIGN.CENTER)
    card(slide, 0.55, 2.60, 3.90, 2.85, "МЕХАНИКА", "θ, ω, c\nφ, τ, F*z, a\n\nЧто физически произошло\nи в какой фазе.", heading_size=17, body_size=16)
    card(slide, 4.70, 2.60, 3.90, 2.85, "РЕШЕНИЕ", "c₀, Δĉ, c*, uc\n\nЧто запросила база,\nчто добавила NN,\nчто реализовал клапан.", heading_size=17, body_size=16)
    card(slide, 8.85, 2.60, 3.90, 2.85, "КАЧЕСТВО И ЗАЩИТА", "q, apkt, rgyro, fsafe\n\nМожно ли доверять входу\nи когда включился резерв.", heading_size=17, body_size=16)
    rect(slide, 1.50, 5.85, 10.30, 0.68, LIGHT, line=LIGHT)
    text(slide, "Идентичность: episode + session + RAW hash + pipeline version + model hash", 1.68, 6.03, 9.95, 0.32, size=14, color=GREEN, bold=True, align=PP_ALIGN.CENTER)

    # 11
    slide = base_slide(prs, "Бихевиорограмма полного эпизода", 11, "12 синхронных рядов · 100 Гц · собственные шкалы Y · событие в t = 2 с")
    picture_fit(slide, FIG / "behaviorgram.png", 0.72, 1.78, 11.90, 5.18)

    # 12
    section_slide(prs, "Нейросеть, данные\nи результат", "Где именно возникает выигрыш · ошибки · обучение · демонстрация", 12)

    # 13
    slide = base_slide(prs, "Ошибки управления и последствия", 13, "Не только точность: важны наблюдаемость отказа и предписанная реакция")
    data = [
        ["Ошибка", "Наблюдение", "Последствие", "Реакция"],
        ["Дрейф гироскопа", "rgyro ↑", "Ложная Δĉ", "Δc = 0 · тревога"],
        ["Потеря пакетов", "age > 45 мс", "Решение по прошлому", "Watchdog · резерв"],
        ["Насыщение", "c* ≠ uc", "Windup · неверная модель", "Anti-windup · журнал"],
        ["Рассинхронизация", "Нарушение сетки", "Смешение фаз", "Флаг · карантин"],
        ["Утечка split", "Эпизод в train/test", "Завышенная метрика", "Групповые границы"],
        ["Ложная коррекция", "Ошибка в номинале ↑", "Лишние колебания", "Deadband · фильтр"],
    ]
    table(slide, data, 0.55, 1.82, 12.25, 4.40, widths=[2.65, 2.45, 3.25, 3.90], font_size=13, header_size=13)
    text(slide, "Уверенность модели ≠ физическая допустимость действия. Защита локальна и не зависит от сервера.", 0.65, 6.47, 12.0, 0.38, size=15, color=RED, bold=True, align=PP_ALIGN.CENTER)

    # 14
    slide = base_slide(prs, "Оптимизация · архитектура нейросети", 14, "Оконный MLP-компенсатор с агрегацией данных на замкнутом контуре")
    picture_fit(slide, FIG / "nn_architecture.png", 0.45, 1.58, 8.20, 4.75)
    card(slide, 8.82, 1.78, 4.02, 1.55, "ОБУЧЕНИЕ", "96 эпизодов · 23 040 окон\n2 раунда агрегации\nR² residual train = 0,976", heading_size=14, body_size=13)
    card(slide, 8.82, 3.52, 4.02, 1.55, "БЕЗ УТЕЧКИ", "Разбиение по эпизодам\nНормализация только на train\nТест: новые seed · n = 20", heading_size=14, body_size=13)
    card(slide, 8.82, 5.26, 4.02, 1.20, "ЗАЧЕМ АГРЕГАЦИЯ", "Устраняет distribution shift\nсобственных решений NN", heading_size=14, body_size=12)
    text(slide, "Методы Chen et al. (KDD’19): синхронизация · informative missingness · групповой split · datasheets / model cards", 0.55, 6.58, 12.2, 0.28, size=11, color=GRAY, align=PP_ALIGN.CENTER)

    # 15
    slide = base_slide(prs, "Где именно выигрывает нейросеть", 15, "Среднее и 95% ДИ · 20 независимых модельных эпизодов на сценарий")
    picture_fit(slide, FIG / "comparison.png", 0.40, 1.55, 8.25, 4.95)
    card(slide, 8.82, 1.78, 4.02, 1.32, "ЧТО МЕНЯЕТСЯ", "Целевое демпфирование c*\nпри неизменном PID", heading_size=14, body_size=14)
    card(slide, 8.82, 3.30, 4.02, 1.32, "КОГДА", "После изменения J или k,\nне ради самого факта NN", heading_size=14, body_size=14)
    card(slide, 8.82, 4.82, 4.02, 1.32, "ЗА СЧЁТ ЧЕГО", "Оценка c ≈ 2√(Jk)\nпо причинному окну 200 мс", heading_size=14, body_size=14)
    text(slide, "Модельные результаты · не клинические и не стендовые испытания изделия", 0.60, 6.70, 12.0, 0.26, size=10, color=RED, align=PP_ALIGN.CENTER)

    # 16
    slide = base_slide(prs, "Сравнительная таблица", 16, "Абсолютные значения и доверительные интервалы важнее одного процента улучшения")
    data = [
        ["Сценарий / метрика", "Без NN", "С NN", "Δ"],
        ["Нагрузка · RMSE после, °", "1,537 ± 0,152", "0,328 ± 0,027", "−78,6%"],
        ["Нагрузка · возврат, с", "0,609 ± 0,072", "0,211 ± 0,012", "−65,4%"],
        ["Опора · RMSE после, °", "0,842 ± 0,064", "0,190 ± 0,022", "−77,4%"],
        ["Опора · возврат, с", "0,473 ± 0,060", "0,095 ± 0,036", "−80,0%"],
        ["Номинал · RMSE, °", "0,350 ± 0,076", "0,226 ± 0,021", "−35,4%"],
        ["Номинал · пик, °", "0,819 ± 0,155", "0,891 ± 0,163", "+8,8%"],
    ]
    table(slide, data, 0.65, 1.83, 12.0, 4.45, widths=[4.6, 3.1, 3.1, 1.2], font_size=15, header_size=14)
    text(slide, "Точный номинальный эпизод: RMSE 0,110° без NN против 0,133° с NN → базовый закон предпочтительнее.", 0.68, 6.48, 11.95, 0.35, size=14, color=GREEN, bold=True, align=PP_ALIGN.CENTER)

    # 17
    slide = base_slide(prs, "Демо · успешные и отказные сценарии", 17, "Replay результатов одного конвейера, а не рисованные графики в браузере")
    picture_fit(slide, ASSETS / "ui_preview.png", 0.45, 1.62, 8.65, 4.98)
    card(slide, 9.30, 1.75, 3.55, 0.82, "01 · ШТАТНЫЙ", "Нужна ли адаптация?", heading_size=12, body_size=11)
    card(slide, 9.30, 2.68, 3.55, 0.82, "02–03 · ВОЗМУЩЕНИЯ", "+50% J · +65% k", heading_size=12, body_size=11)
    card(slide, 9.30, 3.61, 3.55, 0.82, "04 · ДРЕЙФ", "Fallback через 0,38 с", accent=RED, heading_size=12, body_size=11)
    card(slide, 9.30, 4.54, 3.55, 0.82, "05 · ПОТЕРЯ ПАКЕТОВ", "Watchdog · восстановление", accent=ORANGE, heading_size=12, body_size=11)
    text(slide, "Запуск: ./run_demo.sh", 9.35, 5.75, 3.45, 0.40, size=15, color=GREEN, bold=True, align=PP_ALIGN.CENTER)

    # 18
    slide = base_slide(prs, "Выводы и источники", 18, "Что доказано и что ещё требует стендовой проверки")
    card(slide, 0.55, 1.78, 5.90, 4.80, "ВЫВОДЫ", "1. Место NN определено явно: ограниченная компенсация c*.\n\n2. Выигрыш возникает после изменения объекта, а не всегда.\n\n3. Бихевиорограмма и журнал позволяют отличить модель, датчик, связь и привод.\n\n4. Следующий этап: HIL, целевой микроконтроллер, контактная модель и стенд.", heading_size=17, body_size=14)
    rect(slide, 6.65, 1.78, 6.18, 4.80, PALE, line="DDE7EE")
    text(slide, "КЛЮЧЕВЫЕ ИСТОЧНИКИ", 6.90, 1.96, 5.65, 0.35, size=16, color=BLUE, bold=True)
    text(slide, "[1] Учебно-методическое пособие курса, 2026.\n\n[2] Chen R. et al. Developing Measures of Cognitive Impairment… KDD’19. DOI: 10.1145/3292500.3330690.\n\n[3] Åström K.J., Murray R.M. Feedback Systems, 2008.\n\n[4] Sculley D. et al. Hidden Technical Debt in ML Systems, 2015.\n\n[5] IEC 62304 · FDA / Health Canada / MHRA GMLP.", 6.90, 2.43, 5.62, 3.90, size=12, color=DARK)
    text(slide, f"Model SHA-256: {METADATA['model_sha256'][:16]}… · Seed: {METADATA['seed']} · Полные данные: XLSX + assets/model.json", 0.60, 6.73, 12.1, 0.25, size=10, color=GRAY, align=PP_ALIGN.CENTER)

    # 19
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(WHITE)
    slide.shapes.add_picture(str(ASSETS / "misis_logo.png"), Inches(0.52), Inches(0.30), width=Inches(1.70))
    slide.shapes.add_picture(str(ASSETS / "arcs.png"), Inches(8.60), Inches(3.20), width=Inches(5.6))
    text(slide, "Спасибо\nза внимание!", 0.78, 2.22, 5.4, 1.35, size=36, color=BRIGHT_BLUE, bold=True)
    text(slide, "Вопросы и обсуждение", 0.82, 3.85, 4.8, 0.45, size=18, color=GRAY)
    text(slide, "НИТУ МИСИС · Москва, 2026\nmisis.ru", 0.82, 5.85, 4.0, 0.65, size=12, color=GRAY)
    text(slide, "19", 12.45, 7.12, 0.42, 0.20, size=8, color=GRAY, align=PP_ALIGN.RIGHT)

    path = OUT / "NeuroStep_MISIS.pptx"
    prs.save(path)
    check = Presentation(path)
    assert len(check.slides) == 19
    assert check.slide_width == Inches(SW)
    print(path)


if __name__ == "__main__":
    build()
