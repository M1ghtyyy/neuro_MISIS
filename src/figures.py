from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
DATA = json.loads((ROOT / "demo" / "data" / "scenarios.json").read_text(encoding="utf-8"))
METRICS = json.loads((ROOT / "assets" / "metrics.json").read_text(encoding="utf-8"))
TRAINING = json.loads((ROOT / "assets" / "training.json").read_text(encoding="utf-8"))
METADATA = json.loads((ROOT / "assets" / "metadata.json").read_text(encoding="utf-8"))

NAVY = "#082B54"
BLUE = "#0868AC"
CYAN = "#00A9CE"
LIGHT = "#EAF3F8"
PALE = "#F5F8FB"
GREEN = "#118A72"
ORANGE = "#E88735"
RED = "#C94747"
GRAY = "#607284"
DARK = "#172B3A"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10,
    "axes.titlesize": 15,
    "axes.titleweight": "bold",
    "axes.labelcolor": DARK,
    "text.color": DARK,
    "axes.edgecolor": "#B8C6D1",
    "xtick.color": GRAY,
    "ytick.color": GRAY,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def save(fig, name: str, dpi: int = 220) -> None:
    fig.savefig(OUT / name, dpi=dpi, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


def box(ax, xy, width, height, title, body="", color=BLUE, fill="white", title_size=10, body_size=8):
    x, y = xy
    patch = FancyBboxPatch((x, y), width, height, boxstyle="round,pad=0.012,rounding_size=0.025",
                           linewidth=1.5, edgecolor=color, facecolor=fill)
    ax.add_patch(patch)
    ax.text(x + width / 2, y + height * 0.67, title, ha="center", va="center", color=color,
            fontsize=title_size, fontweight="bold")
    if body:
        ax.text(x + width / 2, y + height * 0.32, body, ha="center", va="center", color=DARK,
                fontsize=body_size, linespacing=1.3)
    return patch


def arrow(ax, start, end, color=BLUE, style="-|>", connectionstyle="arc3", lw=1.5, linestyle="-"):
    patch = FancyArrowPatch(start, end, arrowstyle=style, mutation_scale=13, linewidth=lw,
                            color=color, connectionstyle=connectionstyle, linestyle=linestyle)
    ax.add_patch(patch)
    return patch


def diagram_canvas(title: str, figsize=(13, 6)):
    fig, ax = plt.subplots(figsize=figsize)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    ax.text(0.01, 0.97, title, fontsize=18, fontweight="bold", color=NAVY, va="top")
    return fig, ax


def system_architecture():
    fig, ax = diagram_canvas("Общая архитектура: контур управления отделён от контура данных", (14, 7))
    columns = [
        (0.02, "ПЕРИФЕРИЯ · 100 Гц", [
            ("Датчики", "угол · IMU · нагрузка"),
            ("PID + NN-компенсатор", "демпфирование · 50 Гц"),
            ("Локальная защита", "watchdog · резервный контур"),
            ("Кольцевой буфер", "15 мин · 6,48 МБ"),
        ]),
        (0.27, "ШЛЮЗ", [
            ("Приём пакетов", "метки времени · CRC"),
            ("Кэш и доставка", "после восстановления связи"),
            ("Контроль качества", "пропуски · джиттер · age"),
        ]),
        (0.52, "ОБРАБОТКА И ОБУЧЕНИЕ", [
            ("Хранилище", "raw → processed → features"),
            ("Конвейер", "синхронизация · окна · метки"),
            ("Эксперименты", "96 эпизодов · 2 агрегации"),
            ("Реестр и мониторинг", "версии · метрики · тревоги"),
        ]),
        (0.77, "КЛИЕНТ", [
            ("Dashboard", "состояние и тревоги"),
            ("Анализ эпизода", "синхронные графики"),
            ("Сценарии", "успех · отказ · fallback"),
            ("Read-only API", "без доступа к приводу"),
        ]),
    ]
    for x, heading, items in columns:
        ax.text(x + 0.10, 0.86, heading, ha="center", color=NAVY, fontsize=11, fontweight="bold")
        for index, (title, body) in enumerate(items):
            y = 0.67 - index * 0.17
            box(ax, (x, y), 0.20, 0.12, title, body, color=BLUE if x < 0.7 else CYAN,
                fill=LIGHT if index % 2 == 0 else "white")
    for start in [0.22, 0.47, 0.72]:
        arrow(ax, (start, 0.50), (start + 0.045, 0.50), color=CYAN, lw=2.2)
    ax.text(0.245, 0.535, "телеметрия", fontsize=8, color=GRAY, ha="center")
    ax.text(0.495, 0.535, "пакеты", fontsize=8, color=GRAY, ha="center")
    ax.text(0.745, 0.535, "API", fontsize=8, color=GRAY, ha="center")
    arrow(ax, (0.62, 0.13), (0.13, 0.13), color=GREEN, connectionstyle="arc3,rad=-0.15")
    ax.text(0.38, 0.035, "Публикация модели только после испытаний · хэш данных и конфигурации",
            fontsize=9, color=GREEN, ha="center")
    save(fig, "system_architecture.png")


def system_architecture_wide():
    fig, ax = diagram_canvas("Система данных нейросетевого контроллера · управление локально, обучение офлайн", (16, 4.2))
    columns = [
        (0.02, "01 · ПЕРИФЕРИЯ", [("Датчики + PID/NN", "100 / 50 Гц"), ("Защита + буфер", "watchdog · 15 мин")]),
        (0.27, "02 · ШЛЮЗ", [("Приём и кэш", "время · CRC · доставка"), ("Качество", "пропуски · джиттер · age")]),
        (0.52, "03 · ДАННЫЕ И ОБУЧЕНИЕ", [("raw → processed → features", "причинные окна · split"), ("Реестр + мониторинг", "модель · метрики · тревоги")]),
        (0.77, "04 · КЛИЕНТ", [("Dashboard + replay", "эпизоды · бихевиорограмма"), ("Read-only API", "без доступа к приводу")]),
    ]
    for x, heading, items in columns:
        ax.text(x + 0.10, 0.75, heading, ha="center", color=NAVY, fontsize=12, fontweight="bold")
        for index, (title, body) in enumerate(items):
            y = 0.47 - index * 0.25
            box(ax, (x, y), 0.20, 0.18, title, body, color=BLUE if x < 0.7 else CYAN,
                fill=LIGHT if index == 0 else "white", title_size=11, body_size=9)
    for start in [0.22, 0.47, 0.72]:
        arrow(ax, (start, 0.43), (start + 0.045, 0.43), color=CYAN, lw=2.4)
    arrow(ax, (0.62, 0.20), (0.12, 0.20), color=GREEN, connectionstyle="arc3,rad=-0.16", lw=1.8)
    ax.text(0.50, 0.025, "Контролируемая публикация: реестр → периферия · телеметрия движется слева направо · UI только читает",
            ha="center", color=GREEN, fontsize=10)
    save(fig, "system_architecture_wide.png", dpi=240)


def control_block():
    fig, ax = diagram_canvas("Нотация 1 · структурная схема замкнутого контура", (14, 6.5))
    y, h, w = 0.48, 0.17, 0.125
    items = [
        (0.02, "Датчики", "θ · ω · Fz · a"),
        (0.18, "Окно 200 мс", "6 каналов × 5 статистик\n+ sin φ, cos φ"),
        (0.34, "MLP", "32 → 32 → 16 → 1\nΔĉ"),
        (0.50, "Ограничение", "|Δc| ≤ 2,5\n50 Гц"),
        (0.66, "PID клапана", "100 Гц\nanti-windup"),
        (0.82, "Стопа", "Jθ̈ + cθ̇ + kθ = τ"),
    ]
    for x, title, body in items:
        box(ax, (x, y), w, h, title, body, color=BLUE if x < 0.5 else NAVY,
            fill=LIGHT if title == "MLP" else "white", title_size=10, body_size=8)
        if x > 0.02:
            arrow(ax, (x - 0.035, y + h / 2), (x, y + h / 2), color=CYAN)
    box(ax, (0.34, 0.76), 0.125, 0.11, "Базовый закон", "c₀(φ) по фазе", color=GREEN, fill="#EDF8F4")
    arrow(ax, (0.40, 0.76), (0.52, 0.65), color=GREEN)
    ax.text(0.55, 0.70, "c* = clip(c₀ + Δĉ)", color=NAVY, fontsize=11, fontweight="bold")
    box(ax, (0.18, 0.19), 0.20, 0.13, "Монитор безопасности", "инновация гироскопа · packet age\nсброс Δc → базовый контур", color=RED, fill="#FDF0F0")
    arrow(ax, (0.38, 0.255), (0.55, 0.46), color=RED, linestyle="--")
    arrow(ax, (0.885, 0.46), (0.885, 0.36), color=GRAY)
    arrow(ax, (0.885, 0.36), (0.08, 0.36), color=GRAY)
    arrow(ax, (0.08, 0.36), (0.08, 0.48), color=GRAY)
    ax.text(0.50, 0.385, "фактические θ, ω, c и реализованная команда", color=GRAY, fontsize=9, ha="center")
    ax.text(0.02, 0.06, "Нейросеть меняет только ограниченную добавку к целевому демпфированию; локальный PID и защита общие для обоих вариантов.",
            fontsize=9, color=GRAY)
    save(fig, "control_block.png")


def control_fsm():
    fig, ax = diagram_canvas("Нотация 2 · фазовый автомат и безопасное переключение", (13, 6))
    phases = [
        (0.03, "S1", "Ранняя опора", "0–10%\nпринятие нагрузки"),
        (0.27, "S2", "Поздняя опора", "10–60%\nперекат"),
        (0.51, "S3", "Ранний перенос", "60–75%\nклиренс"),
        (0.75, "S4", "Поздний перенос", "75–100%\nподготовка контакта"),
    ]
    for x, code, title, body in phases:
        box(ax, (x, 0.52), 0.19, 0.23, f"{code} · {title}", body, color=BLUE, fill=LIGHT, title_size=11, body_size=10)
        if x > 0.03:
            arrow(ax, (x - 0.05, 0.635), (x, 0.635), color=CYAN, lw=2)
    arrow(ax, (0.845, 0.50), (0.125, 0.43), color=GRAY, connectionstyle="arc3,rad=-0.20")
    ax.text(0.50, 0.29, "φ = 1 → 0", color=GRAY, ha="center")
    box(ax, (0.31, 0.08), 0.38, 0.13, "Безопасное состояние", "Δc = 0 · базовое c₀(φ) · событие в журнале", color=RED, fill="#FDF0F0", title_size=11)
    arrow(ax, (0.50, 0.52), (0.50, 0.21), color=RED, linestyle="--")
    ax.text(0.52, 0.37, "fault / stale packet", color=RED, fontsize=9)
    arrow(ax, (0.31, 0.145), (0.125, 0.50), color=GREEN, connectionstyle="arc3,rad=-0.24")
    ax.text(0.11, 0.24, "valid data + reset", color=GREEN, fontsize=9, ha="center")
    ax.text(0.50, 0.90, "Границы фаз — учебная сегментация, а не заводские пороги коммерческого изделия",
            ha="center", fontsize=9, color=GRAY)
    save(fig, "control_fsm.png")


def dataflow_dfd():
    fig, ax = diagram_canvas("Нотация 3 · DFD потоков данных и артефактов", (14, 7))
    nodes = [
        (0.02, 0.58, "P1", "Сбор", "100 Гц"),
        (0.18, 0.58, "P2", "Валидация", "схема · время"),
        (0.34, 0.58, "P3", "Синхронизация", "окно 200 мс"),
        (0.50, 0.58, "P4", "Признаки", "32 значения"),
        (0.66, 0.58, "P5", "Обучение", "групповой split"),
        (0.82, 0.58, "P6", "Публикация", "после тестов"),
    ]
    for x, y, code, title, body in nodes:
        box(ax, (x, y), 0.13, 0.17, f"{code} · {title}", body, color=BLUE, fill="white")
        if x > 0.02:
            arrow(ax, (x - 0.03, y + 0.085), (x, y + 0.085), color=CYAN)
    stores = [
        (0.13, "D1 · RAW", "неизменяемые пакеты"),
        (0.35, "D2 · PROCESSED", "синхронные эпизоды"),
        (0.53, "D3 · FEATURES", "окна · split · метки"),
    ]
    for x, title, body in stores:
        box(ax, (x, 0.27), 0.18, 0.13, title, body, color=NAVY, fill=LIGHT)
    arrow(ax, (0.245, 0.58), (0.22, 0.40), color=NAVY)
    arrow(ax, (0.405, 0.58), (0.44, 0.40), color=NAVY)
    arrow(ax, (0.565, 0.58), (0.62, 0.40), color=NAVY)
    arrow(ax, (0.62, 0.40), (0.725, 0.58), color=GREEN)
    box(ax, (0.80, 0.27), 0.17, 0.13, "D4 · РЕЕСТР", "модель · хэш · метрики", color=GREEN, fill="#EDF8F4")
    arrow(ax, (0.725, 0.58), (0.84, 0.40), color=GREEN)
    arrow(ax, (0.885, 0.58), (0.885, 0.40), color=GREEN)
    box(ax, (0.00, 0.27), 0.11, 0.13, "UI + API", "processed · metrics", color=CYAN, fill="#EDFAFC")
    arrow(ax, (0.44, 0.27), (0.055, 0.27), color=CYAN, connectionstyle="arc3,rad=0.22")
    arrow(ax, (0.885, 0.27), (0.10, 0.13), color=GREEN, connectionstyle="arc3,rad=-0.18", linestyle="--")
    arrow(ax, (0.885, 0.75), (0.085, 0.75), color=GREEN, connectionstyle="arc3,rad=0.16")
    ax.text(0.50, 0.88, "контролируемая публикация модели на периферию", color=GREEN, fontsize=9, ha="center")
    ax.text(0.50, 0.04, "Воспроизводимость = версия сырых данных + версия конвейера + версия модели", ha="center", color=GREEN, fontsize=10)
    save(fig, "dataflow_dfd.png")


def nn_architecture():
    fig, ax = diagram_canvas("Архитектура нейросетевой компенсации", (13, 6.2))
    box(ax, (0.03, 0.42), 0.22, 0.27, "Вход · 32 признака", "6 каналов × {last, mean, std, min, max}\n+ sin φ и cos φ\nокно: 20 отсчётов = 200 мс", color=BLUE, fill=LIGHT, title_size=12, body_size=9)
    layers = [(0.34, "Dense 32", "ReLU"), (0.52, "Dense 16", "ReLU"), (0.70, "Dense 1", "Δĉ")]
    for x, title, body in layers:
        box(ax, (x, 0.46), 0.13, 0.19, title, body, color=NAVY if title != "Dense 1" else GREEN,
            fill="white" if title != "Dense 1" else "#EDF8F4", title_size=12, body_size=11)
        arrow(ax, (x - 0.09, 0.555), (x, 0.555), color=CYAN, lw=2)
    arrow(ax, (0.25, 0.555), (0.34, 0.555), color=CYAN, lw=2)
    box(ax, (0.72, 0.16), 0.24, 0.16, "Ограничитель и фильтр", "deadband 0,10 · сглаживание 0,4/0,6\n|Δc| ≤ 2,5 Н·м·с/рад", color=ORANGE, fill="#FEF6ED")
    arrow(ax, (0.83, 0.46), (0.83, 0.32), color=ORANGE)
    box(ax, (0.32, 0.13), 0.25, 0.17, "Обучение всей сети", "96 эпизодов · 23 040 окон\n2 раунда агрегации замкнутого контура\nнормализация только на train", color=BLUE, fill="white")
    group = FancyBboxPatch((0.305, 0.415), 0.555, 0.285, boxstyle="round,pad=0.008,rounding_size=0.02",
                           linewidth=1.1, edgecolor=GRAY, facecolor="none", linestyle="--")
    ax.add_patch(group)
    arrow(ax, (0.50, 0.30), (0.50, 0.415), color=GRAY, linestyle="--")
    ax.text(0.03, 0.83, "Выход — не момент и не команда клапану, а ограниченная поправка к целевому демпфированию",
            fontsize=11, color=NAVY, fontweight="bold")
    save(fig, "nn_architecture.png")


def poster_mini_diagrams():
    fig, ax = plt.subplots(figsize=(12, 3.0))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    items = [(0.01, "Датчики", "θ · ω · Fz"), (0.175, "Окно", "200 мс"), (0.34, "MLP", "Δĉ"),
             (0.505, "Ограничение", "c₀ + Δĉ"), (0.67, "PID", "100 Гц"), (0.835, "Стопа", "J · k · c")]
    for x, title, body in items:
        box(ax, (x, 0.47), 0.145, 0.30, title, body, color=BLUE if x < 0.5 else NAVY,
            fill=LIGHT if title == "MLP" else "white", title_size=12, body_size=10)
        if x > 0.01:
            arrow(ax, (x - 0.02, 0.62), (x, 0.62), color=CYAN, lw=1.8)
    box(ax, (0.39, 0.82), 0.20, 0.14, "Базовый c₀(φ)", "", color=GREEN, fill="#EDF8F4", title_size=11)
    arrow(ax, (0.49, 0.82), (0.575, 0.77), color=GREEN)
    box(ax, (0.22, 0.08), 0.28, 0.19, "Монитор: age + rgyro", "fault / stale → Δc = 0", color=RED, fill="#FDF0F0", title_size=11, body_size=9)
    arrow(ax, (0.50, 0.175), (0.575, 0.47), color=RED, linestyle="--")
    arrow(ax, (0.90, 0.47), (0.90, 0.35), color=GRAY)
    arrow(ax, (0.90, 0.35), (0.08, 0.35), color=GRAY)
    arrow(ax, (0.08, 0.35), (0.08, 0.47), color=GRAY)
    save(fig, "control_mini.png", dpi=240)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 3.0))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    phases = [(0.02, "S1", "0–10%"), (0.27, "S2", "10–60%"), (0.52, "S3", "60–75%"), (0.77, "S4", "75–100%")]
    for x, title, body in phases:
        box(ax, (x, 0.55), 0.20, 0.28, title, body, color=BLUE, fill=LIGHT, title_size=15, body_size=12)
        if x > 0.02:
            arrow(ax, (x - 0.05, 0.69), (x, 0.69), color=CYAN, lw=2)
    arrow(ax, (0.87, 0.88), (0.12, 0.88), color=GRAY)
    ax.text(0.50, 0.95, "φ = 1 → 0 · следующий цикл", color=GRAY, fontsize=10, ha="center")
    box(ax, (0.30, 0.08), 0.40, 0.23, "SAFE · c₀(φ)", "Δc = 0 · событие в журнале", color=RED, fill="#FDF0F0", title_size=14, body_size=10)
    arrow(ax, (0.50, 0.55), (0.50, 0.31), color=RED, linestyle="--")
    ax.text(0.52, 0.43, "fault / stale", color=RED, fontsize=10)
    arrow(ax, (0.30, 0.19), (0.12, 0.55), color=GREEN, connectionstyle="arc3,rad=-0.25")
    ax.text(0.06, 0.27, "valid + reset", color=GREEN, fontsize=10)
    save(fig, "fsm_mini.png", dpi=240)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 3.5))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    processes = [(0.03, "P1 · Приём"), (0.23, "P2 · Синхр."), (0.43, "P3 · Признаки"),
                 (0.63, "P4 · Обучение"), (0.83, "P5 · Публикация")]
    for x, title in processes:
        box(ax, (x, 0.68), 0.14, 0.20, title, "", color=BLUE, fill="white", title_size=11)
        if x > 0.03:
            arrow(ax, (x - 0.06, 0.78), (x, 0.78), color=CYAN, lw=1.8)
    stores = [(0.10, "RAW"), (0.30, "PROCESSED"), (0.50, "FEATURES"), (0.77, "REGISTRY")]
    for x, title in stores:
        width = 0.20 if title == "PROCESSED" else 0.16
        box(ax, (x, 0.30), width, 0.18, title, "", color=NAVY if title != "REGISTRY" else GREEN,
            fill=LIGHT, title_size=11)
    arrow(ax, (0.10, 0.68), (0.18, 0.48), color=NAVY)
    arrow(ax, (0.30, 0.68), (0.40, 0.48), color=NAVY)
    arrow(ax, (0.50, 0.68), (0.58, 0.48), color=NAVY)
    arrow(ax, (0.58, 0.48), (0.70, 0.68), color=GREEN)
    arrow(ax, (0.70, 0.68), (0.82, 0.48), color=GREEN)
    arrow(ax, (0.90, 0.68), (0.85, 0.48), color=GREEN)
    box(ax, (0.03, 0.04), 0.17, 0.14, "UI · read-only", "", color=CYAN, fill="#EDFAFC", title_size=10)
    arrow(ax, (0.30, 0.39), (0.20, 0.11), color=CYAN)
    arrow(ax, (0.90, 0.92), (0.10, 0.92), color=GREEN)
    ax.text(0.50, 0.96, "модель → периферия", color=GREEN, fontsize=10, ha="center")
    save(fig, "dfd_mini.png", dpi=240)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11, 3.0))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
    nodes = [(0.03, "Вход 32", "6×5 + sinφ + cosφ"), (0.29, "Dense 32", "ReLU"), (0.52, "Dense 16", "ReLU"), (0.75, "Выход", "Δĉ")]
    for x, title, body in nodes:
        box(ax, (x, 0.52), 0.19, 0.27, title, body, color=NAVY if title != "Выход" else GREEN,
            fill=LIGHT if title == "Вход 32" else "white", title_size=13, body_size=11)
        if x > 0.03:
            arrow(ax, (x - 0.07, 0.655), (x, 0.655), color=CYAN, lw=2)
    group = FancyBboxPatch((0.265, 0.49), 0.70, 0.33, boxstyle="round,pad=0.008,rounding_size=0.02",
                           linewidth=1.1, edgecolor=GRAY, facecolor="none", linestyle="--")
    ax.add_patch(group)
    box(ax, (0.20, 0.09), 0.35, 0.20, "Обучение всей сети", "96 эпизодов · 2 агрегации · split", color=BLUE, fill="white", title_size=11, body_size=9)
    box(ax, (0.66, 0.09), 0.29, 0.20, "Ограничение", "c* = clip(c₀ + Δĉ)", color=ORANGE, fill="#FEF6ED", title_size=11, body_size=10)
    arrow(ax, (0.50, 0.29), (0.50, 0.49), color=GRAY, linestyle="--")
    arrow(ax, (0.84, 0.52), (0.81, 0.29), color=ORANGE)
    save(fig, "nn_mini.png", dpi=240)
    plt.close(fig)


def comparison_chart():
    repeated = METRICS["repeated"]
    scenarios = [("load_step", "Скачок нагрузки\n+50% J"), ("terrain_change", "Смена опоры\n+65% k")]
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    x = np.arange(len(scenarios))
    width = 0.32
    baseline = [repeated[key]["baseline"]["post_event_rmse_deg"]["mean"] for key, _ in scenarios]
    neural = [repeated[key]["neural"]["post_event_rmse_deg"]["mean"] for key, _ in scenarios]
    baseline_err = [repeated[key]["baseline"]["post_event_rmse_deg"]["ci95"] for key, _ in scenarios]
    neural_err = [repeated[key]["neural"]["post_event_rmse_deg"]["ci95"] for key, _ in scenarios]
    bars1 = ax.bar(x - width / 2, baseline, width, yerr=baseline_err, capsize=5, label="Без NN · c₀(φ)", color="#92A7B8")
    bars2 = ax.bar(x + width / 2, neural, width, yerr=neural_err, capsize=5, label="С NN · c₀(φ) + Δĉ", color=CYAN)
    ax.bar_label(bars1, fmt="%.2f°", padding=4, fontsize=10, color=DARK)
    ax.bar_label(bars2, fmt="%.2f°", padding=4, fontsize=10, color=NAVY, fontweight="bold")
    for index, (key, _) in enumerate(scenarios):
        reduction = 100 * (1 - neural[index] / baseline[index])
        ax.text(index, max(baseline[index], neural[index]) * 0.62, f"−{reduction:.1f}%", ha="center",
                color=GREEN, fontsize=15, fontweight="bold")
    ax.set_xticks(x, [label for _, label in scenarios])
    ax.set_ylabel("RMSE отклонения от эталонного отклика, °")
    ax.set_title("После возмущения · среднее и 95% ДИ · n = 20 эпизодов")
    ax.set_ylim(0, max(baseline) * 1.25)
    ax.grid(axis="y", alpha=0.18)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
    fig.text(0.01, 0.01, "Модельные результаты; не клинические и не стендовые испытания коммерческого протеза.", fontsize=8, color=GRAY)
    save(fig, "comparison.png")


def response_chart():
    scenario = DATA["scenarios"]["load_step"]
    baseline = scenario["baseline"]
    neural = scenario["neural"]
    t = np.array(neural["time"])
    ref = np.array(neural["theta_ref"])
    fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True, gridspec_kw={"height_ratios": [1.25, 1, 0.8]})
    axes[0].plot(t, ref, color=DARK, lw=2, label="Эталонный критически демпфированный отклик")
    axes[0].plot(t, baseline["theta"], color="#8A9BA9", lw=1.6, label="Без NN")
    axes[0].plot(t, neural["theta"], color=CYAN, lw=1.8, label="С NN")
    axes[0].set_ylabel("θ, °")
    axes[0].legend(frameon=False, ncol=3, fontsize=8, loc="upper right")
    axes[0].set_title("Скачок эффективной инерции +50% в t = 2 с")
    error_base = ref - np.array(baseline["theta"])
    error_nn = ref - np.array(neural["theta"])
    axes[1].plot(t, error_base, color="#8A9BA9", label="Ошибка без NN")
    axes[1].plot(t, error_nn, color=CYAN, label="Ошибка с NN")
    axes[1].axhline(0.75, color=GREEN, ls="--", lw=1)
    axes[1].axhline(-0.75, color=GREEN, ls="--", lw=1, label="Допуск ±0,75°")
    axes[1].set_ylabel("eθ, °")
    axes[1].legend(frameon=False, ncol=3, fontsize=8)
    axes[2].plot(t, baseline["damping"], color="#8A9BA9", label="c без NN")
    axes[2].plot(t, neural["damping"], color=CYAN, label="c с NN")
    axes[2].plot(t, neural["torque"], color=ORANGE, alpha=0.65, label="Внешний момент τ, Н·м")
    axes[2].set_ylabel("c / τ")
    axes[2].set_xlabel("Время, с")
    axes[2].legend(frameon=False, ncol=3, fontsize=8)
    for ax in axes:
        ax.axvline(2.0, color=RED, ls="--", lw=1.2)
        ax.grid(alpha=0.16)
        ax.spines[["top", "right"]].set_visible(False)
    save(fig, "response_load.png")


def behaviorgram():
    scenario = DATA["scenarios"]["load_step"]
    base = scenario["baseline"]
    nn = scenario["neural"]
    t = np.array(nn["time"])
    rows = [
        ("Фаза φ", nn["phase"], NAVY, "0…1"),
        ("Момент τ", nn["torque"], ORANGE, "Н·м"),
        ("Нагрузка Fz*", nn["load"], BLUE, "норм."),
        ("Угол θ · эталон", nn["theta_ref"], DARK, "°"),
        ("θ · без NN", base["theta"], "#92A7B8", "°"),
        ("θ · с NN", nn["theta"], CYAN, "°"),
        ("Скорость ω", nn["omega"], BLUE, "рад/с"),
        ("c · без NN", base["damping"], "#92A7B8", "Н·м·с/рад"),
        ("c · с NN", nn["damping"], GREEN, "Н·м·с/рад"),
        ("Ускорение a", nn["acceleration"], ORANGE, "рад/с²"),
        ("Целевая c*", nn["c_target"], NAVY, "Н·м·с/рад"),
        ("Качество данных", np.ones_like(t), GREEN, "0/1"),
    ]
    fig, axes = plt.subplots(len(rows), 1, figsize=(13, 10), sharex=True)
    for ax, (label, values, color, unit) in zip(axes, rows):
        ax.plot(t, values, color=color, lw=1.05)
        ax.set_ylabel(label, rotation=0, ha="right", va="center", fontsize=8)
        ax.set_yticks([])
        ax.grid(axis="x", alpha=0.13)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.axvline(2.0, color=RED, ls="--", lw=0.9)
        ax.text(1.002, 0.5, unit, transform=ax.transAxes, fontsize=7, color=GRAY, va="center")
    axes[-1].set_xlabel("Время, с")
    fig.suptitle("Бихевиорограмма эпизода · 100 Гц · вертикальная линия — изменение нагрузки", x=0.06, y=0.997,
                 ha="left", fontsize=16, fontweight="bold", color=NAVY)
    fig.text(0.06, 0.005, "Каналы синхронизированы по исходным меткам времени; собственные шкалы Y. Fz* — нормированный оценочный канал модели.", fontsize=8, color=GRAY)
    fig.subplots_adjust(left=0.19, right=0.93, top=0.97, bottom=0.05, hspace=0.22)
    save(fig, "behaviorgram.png")


def behaviorgram_wide():
    scenario = DATA["scenarios"]["load_step"]
    base = scenario["baseline"]
    nn = scenario["neural"]
    t = np.array(nn["time"])
    rows = [
        ("Фаза φ", nn["phase"], NAVY, "0…1"),
        ("Момент τ", nn["torque"], ORANGE, "Н·м"),
        ("Нагрузка Fz*", nn["load"], BLUE, "норм."),
        ("Угол θ · эталон", nn["theta_ref"], DARK, "°"),
        ("θ · без NN", base["theta"], "#92A7B8", "°"),
        ("θ · с NN", nn["theta"], CYAN, "°"),
        ("Скорость ω", nn["omega"], BLUE, "рад/с"),
        ("c · без NN", base["damping"], "#92A7B8", "Н·м·с/рад"),
        ("c · с NN", nn["damping"], GREEN, "Н·м·с/рад"),
        ("Целевая c*", nn["c_target"], NAVY, "Н·м·с/рад"),
    ]
    fig, axes = plt.subplots(len(rows), 1, figsize=(15, 7.2), sharex=True)
    for ax, (label, values, color, unit) in zip(axes, rows):
        ax.plot(t, values, color=color, lw=1.25)
        ax.set_ylabel(label, rotation=0, ha="right", va="center", fontsize=9)
        ax.set_yticks([])
        ax.grid(axis="x", alpha=0.13)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.axvline(2.0, color=RED, ls="--", lw=1.0)
        ax.text(1.002, 0.5, unit, transform=ax.transAxes, fontsize=8, color=GRAY, va="center")
    axes[-1].set_xlabel("Время, с")
    fig.suptitle("Бихевиорограмма эпизода · 100 Гц · скачок эффективной инерции в t = 2 с",
                 x=0.07, y=0.995, ha="left", fontsize=17, fontweight="bold", color=NAVY)
    fig.text(0.07, 0.008, "Синхронные каналы · собственные шкалы Y · модельные данные", fontsize=9, color=GRAY)
    fig.subplots_adjust(left=0.16, right=0.94, top=0.92, bottom=0.09, hspace=0.25)
    save(fig, "behaviorgram_wide.png", dpi=240)


def training_chart():
    loss = np.array(TRAINING["loss_curve"])
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    ax.plot(np.arange(1, len(loss) + 1), loss, color=BLUE, lw=2)
    ax.set_title(f"Обучение MLP · {len(loss)} итераций")
    ax.set_xlabel("Итерация")
    ax.set_ylabel("Loss")
    ax.set_yscale("log")
    ax.grid(alpha=0.18)
    ax.spines[["top", "right"]].set_visible(False)
    ax.text(0.98, 0.92, f"R² residual = {TRAINING['train_r2_residual']:.3f}\n23 040 окон · 96 эпизодов",
            transform=ax.transAxes, ha="right", va="top", color=NAVY,
            bbox=dict(boxstyle="round,pad=0.5", facecolor=LIGHT, edgecolor="none"))
    save(fig, "training.png")


def latency_chart():
    inference = METADATA["inference"]
    values = [inference["p50_ms"], inference["p95_ms"], inference["p99_ms"]]
    fig, ax = plt.subplots(figsize=(8, 4.3))
    bars = ax.bar(["p50", "p95", "p99"], values, color=["#92A7B8", BLUE, CYAN], width=0.55)
    ax.bar_label(bars, fmt="%.4f мс", padding=4)
    ax.set_ylabel("Время одного инференса, мс")
    ax.set_title("Профилирование на компьютере разработки")
    ax.set_ylim(0, max(values) * 1.35)
    ax.grid(axis="y", alpha=0.15)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "NumPy · не измерение на бортовом микроконтроллере", fontsize=8, color=GRAY)
    save(fig, "latency.png")


def main():
    system_architecture()
    system_architecture_wide()
    control_block()
    control_fsm()
    dataflow_dfd()
    nn_architecture()
    poster_mini_diagrams()
    comparison_chart()
    response_chart()
    behaviorgram()
    behaviorgram_wide()
    training_chart()
    latency_chart()
    print(f"Generated figures in {OUT}")


if __name__ == "__main__":
    main()
