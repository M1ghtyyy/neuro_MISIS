from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FIG = ASSETS / "figures"
OUT = ROOT / "posters" / "poster_concept.png"
METRICS = json.loads((ASSETS / "metrics.json").read_text(encoding="utf-8"))
METADATA = json.loads((ASSETS / "metadata.json").read_text(encoding="utf-8"))
W, H = 4961, 3508
NAVY = "#082B54"
BLUE = "#0868AC"
CYAN = "#00A9CE"
LIGHT = "#EAF3F8"
PALE = "#F5F8FB"
GRAY = "#607284"
DARK = "#172B3A"
GREEN = "#118A72"
WHITE = "#FFFFFF"
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def font(size: int, bold: bool = False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, face, width: int) -> str:
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        if not words:
            lines.append("")
            continue
        line = words[0]
        for word in words[1:]:
            candidate = line + " " + word
            if draw.textbbox((0, 0), candidate, font=face)[2] <= width:
                line = candidate
            else:
                lines.append(line)
                line = word
        lines.append(line)
    return "\n".join(lines)


def paste_fit(canvas: Image.Image, path: Path, rect, padding=0):
    x, y, w, h = rect
    image = Image.open(path).convert("RGB")
    scale = min((w - 2 * padding) / image.width, (h - 2 * padding) / image.height)
    size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
    image = image.resize(size, Image.Resampling.LANCZOS)
    canvas.paste(image, (int(x + (w - size[0]) / 2), int(y + (h - size[1]) / 2)))


def card(canvas, draw, rect, title, fill=WHITE, title_color=BLUE):
    x, y, w, h = rect
    draw.rounded_rectangle((x, y, x + w, y + h), radius=24, fill=fill, outline="#DCE6ED", width=3)
    draw.text((x + 34, y + 27), title, font=font(36, True), fill=title_color)
    return x + 34, y + 92, w - 68, h - 120


def main():
    load = METRICS["repeated"]["load_step"]
    terrain = METRICS["repeated"]["terrain_change"]
    load_delta = 100 * (1 - load["neural"]["post_event_rmse_deg"]["mean"] / load["baseline"]["post_event_rmse_deg"]["mean"])
    terrain_delta = 100 * (1 - terrain["neural"]["post_event_rmse_deg"]["mean"] / terrain["baseline"]["post_event_rmse_deg"]["mean"])
    canvas = Image.new("RGB", (W, H), "#F3F6F8")
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((0, 0, W, 390), fill=NAVY)
    draw.rounded_rectangle((120, 78, 650, 304), radius=24, fill=WHITE)
    paste_fit(canvas, ASSETS / "misis_logo.png", (150, 100, 470, 180))
    draw.text((760, 88), "Нейросетевой контроллер протеза", font=font(88, True), fill=WHITE)
    draw.text((765, 214), "Контур управления · система данных · доказательство качества", font=font(36), fill="#B9D2E4")
    draw.rounded_rectangle((3930, 108, 4770, 250), radius=18, fill="#0E4774")
    draw.text((4000, 143), "A3 · МОДЕЛЬНЫЙ СТЕНД", font=font(30, True), fill=CYAN)

    x, y, w, h = card(canvas, draw, (120, 455, 2800, 570), "01 · Общий вид системы")
    paste_fit(canvas, FIG / "system_architecture_wide.png", (x, y, w, h))
    x, y, w, h = card(canvas, draw, (2980, 455, 1861, 570), "02 · Где выигрывает NN")
    draw.text((x + 20, y + 8), f"−{load_delta:.1f}%".replace(".", ","), font=font(88, True), fill=CYAN)
    draw.text((x + 520, y + 37), "RMSE после +50% J", font=font(34, True), fill=NAVY)
    load_values = f"без NN {load['baseline']['post_event_rmse_deg']['mean']:.3f}° → с NN {load['neural']['post_event_rmse_deg']['mean']:.3f}° · n=20".replace(".", ",")
    draw.text((x + 520, y + 92), load_values, font=font(25), fill=GRAY)
    draw.text((x + 20, y + 152), f"−{terrain_delta:.1f}%".replace(".", ","), font=font(64, True), fill=GREEN)
    terrain_values = f"после +65% k · без NN {terrain['baseline']['post_event_rmse_deg']['mean']:.3f}° → с NN {terrain['neural']['post_event_rmse_deg']['mean']:.3f}° · n=20".replace(".", ",")
    draw.text((x + 480, y + 170), terrain_values, font=font(24), fill=DARK)
    draw.text((x + 20, y + 270), "Интерпретация: c* корректируется в сторону cᵣ,", font=font(28), fill=DARK)
    draw.text((x + 20, y + 315), "cᵣ = 2√(Jk) + c_phase(φ) · окно 200 мс · общий PID.", font=font(28), fill=DARK)
    draw.text((x + 20, y + 370), "Модельные серии, не клинические и не стендовые испытания.", font=font(24), fill=GRAY)

    x, y, w, h = card(canvas, draw, (120, 1085, 2800, 1370), "03 · Бихевиорограмма эпизода · 100 Гц")
    paste_fit(canvas, FIG / "behaviorgram_wide.png", (x, y, w, h))
    x, y, w, h = card(canvas, draw, (2980, 1085, 1861, 500), "04 · Контур в трёх нотациях")
    notation_width = (w - 40) // 3
    for index, (label, filename) in enumerate([("Структура", "control_mini.png"), ("Автомат", "fsm_mini.png"), ("DFD", "dfd_mini.png")]):
        nx = x + index * (notation_width + 20)
        draw.text((nx, y), label, font=font(25, True), fill=NAVY)
        paste_fit(canvas, FIG / filename, (nx, y + 45, notation_width, h - 45))
    x, y, w, h = card(canvas, draw, (2980, 1655, 1861, 800), "05 · MLP 32–32–16–1")
    paste_fit(canvas, FIG / "nn_mini.png", (x, y, w, h))

    x, y, w, h = card(canvas, draw, (120, 2515, 1350, 775), "06 · Состояние и отказы")
    state = "s = [θ, ω, c, φ, τ, Fz, a, c0, Δĉ, c*, uc, q, age, r, fsafe]"
    draw.multiline_text((x, y), wrap(draw, state, font(25, True), w), font=font(25, True), fill=NAVY, spacing=10)
    parameters = "J = 0,055 кг·м² · k = 35 Н·м/рад\nc = 0,4…8,0 Н·м·с/рад · буфер 6,48 МБ\nc* = clip(c0 + Δc; 0,4; 8,0)"
    draw.multiline_text((x, y + 105), wrap(draw, parameters, font(24), w), font=font(24), fill=BLUE, spacing=12)
    bullets = "Дрейф → Δc = 0 · 0,38 с\nage > 45 мс → watchdog\nНасыщение → anti-windup\nSplit → границы эпизодов\nТочный номинал · один эпизод:\n0,110° без NN · 0,133° с NN"
    draw.multiline_text((x, y + 320), wrap(draw, bullets, font(23), w), font=font(23), fill=DARK, spacing=12)

    x, y, w, h = card(canvas, draw, (1530, 2515, 1700, 775), "07 · Демо-интерфейс")
    paste_fit(canvas, ASSETS / "ui_preview.png", (x, y, w, h - 40))
    draw.text((x, y + h - 38), "5 сценариев · representative-режим · playback · read-only", font=font(23), fill=GRAY)

    x, y, w, h = card(canvas, draw, (3290, 2515, 1551, 775), "08 · Вывод", fill=NAVY, title_color=CYAN)
    conclusion = "NN нужна после изменения J и k, а не всегда.\n\nОна корректирует c* в сторону cᵣ = 2√(Jk) + c_phase(φ). PID и защита остаются общими.\n\nСледующий этап: HIL и стенд."
    draw.multiline_text((x, y), wrap(draw, conclusion, font(30), w), font=font(30), fill=WHITE, spacing=18)

    draw.text((140, 3370), "Методы Chen et al., KDD’19 · синхронизация, пропуски, групповой split, воспроизводимость", font=font(24), fill=GRAY)
    draw.text((3530, 3370), f"Seed {METADATA['seed']} · model {METADATA['model_sha256'][:8]}…", font=font(24), fill=GRAY)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(OUT, dpi=(300, 300))
    print(OUT)


if __name__ == "__main__":
    main()
