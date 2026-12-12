from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "posters"
OUT.mkdir(parents=True, exist_ok=True)
METADATA = json.loads((ROOT / "assets" / "metadata.json").read_text(encoding="utf-8"))

BASE = r"""
*{box-sizing:border-box} html,body{margin:0;width:420mm;height:297mm;overflow:hidden;background:#e8eef2}
body{font-family:Arial,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#172b3a;font-size:12px;line-height:1.28}
.poster{width:420mm;height:297mm;background:#fff;overflow:hidden;position:relative}
.header{display:flex;align-items:center;justify-content:space-between;gap:8mm;flex:none}
.header img.logo{width:34mm;max-height:13mm;object-fit:contain;object-position:left center}
.header h1{margin:0;color:#082b54;font-size:34px;line-height:1.04;letter-spacing:-.6px}
.header .subtitle{margin-top:2mm;color:#607284;font-size:12px}
.badge{display:inline-block;padding:1.4mm 2.2mm;border-radius:4px;background:#e6f7fb;color:#0868ac;font-size:9px;font-weight:700;letter-spacing:.5px}
.badge.model{background:#fff3d9;color:#805414;border:1px solid #f0ddb3}
.card{border:1px solid #dce6ed;border-radius:10px;background:#fff;padding:3mm 3.2mm;min-width:0;min-height:0;overflow:hidden;display:flex;flex-direction:column}
.card h2{font-size:14px;line-height:1.1;color:#0868ac;margin:0 0 2mm;font-weight:700;letter-spacing:.15px}
.card h2 .num{color:#00a9ce;margin-right:1.5mm}
.card h3{font-size:11px;color:#082b54;margin:1mm 0}
.card p{margin:0 0 1.5mm}
.figure{flex:1;min-height:0;display:flex;align-items:center;justify-content:center;overflow:hidden}
.figure img{display:block;max-width:100%;max-height:100%;width:auto;height:auto;object-fit:contain}
.small{font-size:10px}.tiny{font-size:8px}.muted{color:#607284}.navy{color:#082b54}.green{color:#118a72}.red{color:#c94747}.orange{color:#b56320}
.formula{font-family:"DejaVu Sans",Arial,sans-serif;background:#eaf3f8;color:#082b54;border-radius:6px;padding:2mm 2.4mm;margin:1mm 0 2mm;font-size:12px;text-align:center}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:2mm}.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:2mm}
.fact{background:#f5f8fb;border-radius:5px;padding:1.8mm}.fact b{display:block;color:#082b54;font-size:11px}.fact span{color:#607284;font-size:9px}
.metrics{width:100%;border-collapse:collapse;font-size:9px}.metrics th{background:#082b54;color:#fff;padding:1.2mm;text-align:left}.metrics td{padding:1.1mm;border-bottom:1px solid #e3ebf0}.metrics td:nth-child(n+2){text-align:center}.metrics th:nth-child(n+2){text-align:center}
.clean-list{margin:0;padding-left:4mm}.clean-list li{margin:0 0 1.2mm;padding-left:.5mm}
.tri{display:grid;grid-template-columns:repeat(3,1fr);gap:2mm;flex:1;min-height:0}.tri>div{display:flex;flex-direction:column;min-height:0}.tri h3{text-align:center;flex:none;margin:0 0 1mm}
.footer{display:flex;justify-content:space-between;align-items:center;gap:5mm;color:#607284;font-size:8px;flex:none;padding-top:2mm}
.result-big{font-size:34px;font-weight:800;color:#00a9ce;line-height:1}.result-label{font-size:9px;color:#607284;margin-top:1mm}
@page{size:A3 landscape;margin:0}
@media print{html,body,.poster{background:#fff}.card{break-inside:avoid}}
"""

CSS1 = r"""
.poster{padding:6mm 8mm 4mm;display:flex;flex-direction:column;gap:2.5mm}
.header{height:23mm}.header .title-block{flex:1}.header .result{text-align:right;min-width:50mm}
.layout{flex:1;min-height:0;display:grid;grid-template-columns:.93fr 1.30fr 1.05fr;grid-template-rows:.82fr 1.10fr 1.27fr .76fr;gap:3mm}
.object{grid-column:1}.system{grid-column:2/4}.notations{grid-column:1/3}.state-nn{grid-column:3}.behavior{grid-column:1/3}.results{grid-column:3}
.demo{grid-column:1}.errors{grid-column:2}.conclusion{grid-column:3}
.object .grid2{margin-top:.5mm;gap:1.2mm}.object .fact{padding:1.1mm}.object .fact b{font-size:10px}.object .fact span{font-size:8px}.object .formula{font-size:10px;padding:1.2mm;margin:.5mm 0 1mm}.state-nn .formula{font-size:10px;padding:1.5mm}.state-nn .figure{min-height:28mm}
.results .figure{min-height:36mm}.results .metrics{margin-top:1mm}.demo .figure img{width:100%;height:100%;object-fit:contain;object-position:top left;border:1px solid #dce6ed;border-radius:5px}
.conclusion{background:#082b54;color:#fff;border-color:#082b54}.conclusion h2{color:#00a9ce}.conclusion .big{font-size:18px;font-weight:700;line-height:1.2;margin:1mm 0 2mm}.conclusion p{font-size:10px}
"""

CSS2 = r"""
.poster{display:grid;grid-template-columns:79mm 1fr;background:#f5f8fb}
.rail{background:#082b54;color:#fff;padding:7mm 6mm;display:flex;flex-direction:column;gap:3mm;overflow:hidden}
.rail .logo{background:#fff;border-radius:6px;padding:2.5mm;width:43mm;height:17mm;object-fit:contain}
.rail h1{font-size:27px;line-height:1.07;margin:0;color:#fff;letter-spacing:-.4px}.rail .lead{color:#a9c5d9;font-size:10px}
.rail-section{border-top:1px solid #28506f;padding-top:2.5mm}.rail-section h2{color:#00a9ce;font-size:10px;letter-spacing:1px;margin:0 0 1.5mm}.rail-section p{font-size:10px;margin:0 0 1mm}.rail-section .formula{background:#0e4774;color:#fff;font-size:10px}
.rail .result-big{font-size:40px}.rail .result-label{color:#a9c5d9}.rail-nn{height:25mm;background:#fff;border-radius:6px;padding:1.5mm;display:flex;align-items:center;justify-content:center}.rail-nn img{max-width:100%;max-height:100%;object-fit:contain}.rail-foot{margin-top:auto;color:#7f9db6;font-size:8px}
.main{padding:5mm 6mm 3mm;display:flex;flex-direction:column;gap:3mm;min-width:0;min-height:0}
.main-head{height:12mm;display:flex;justify-content:space-between;align-items:center;flex:none}.main-head h2{margin:0;color:#082b54;font-size:20px}
.top-system{height:43mm;flex:none}.notation-row{height:56mm;display:grid;grid-template-columns:repeat(3,1fr);gap:3mm;flex:none}
.center{flex:1;min-height:0;display:grid;grid-template-columns:1.48fr 1fr;gap:3mm}.bottom{height:46mm;display:grid;grid-template-columns:1.2fr 1fr .85fr;gap:3mm;flex:none}
.bottom .demo .figure img{width:100%;height:100%;object-fit:contain;object-position:top left;border-radius:4px;border:1px solid #dce6ed}
.main-footer{font-size:7px;color:#607284;text-align:center;flex:none}
.card{background:#fff}.results .figure{min-height:30mm}.results .result-big{font-size:28px}
"""

CSS3 = r"""
.poster{padding:6mm 8mm 4mm;display:flex;flex-direction:column;gap:2.5mm;background:#fbfcfd}
.header{height:23mm;padding-bottom:2mm;border-bottom:2px solid #00a9ce}.header .result-cluster{display:flex;gap:6mm;text-align:right}.header .result-big{font-size:29px}
.layout{flex:1;min-height:0;display:grid;grid-template-columns:1.12fr .95fr 1fr;grid-template-rows:.83fr 1.33fr .95fr .54fr;gap:3mm}
.system{grid-column:1/3}.object{grid-column:3}.behavior{grid-column:1/3}.control-stack{grid-column:3;display:flex;flex-direction:column;gap:2mm;min-height:0}
.control-stack .card{flex:1;padding:2mm 2.5mm}.control-stack h2{font-size:10px;margin-bottom:1mm}.control-stack .figure img{max-height:100%}
.nn{grid-column:1}.results{grid-column:2}.demo{grid-column:3}.errors{grid-column:1/3}.conclusion{grid-column:3}
.object .formula{font-size:9px;padding:1mm;margin:.5mm 0}.object .grid2{gap:1mm}.object .fact{padding:1mm}.object .fact b{font-size:9px}.object .fact span{font-size:8px}
.results .figure{min-height:28mm}.results .result-big{font-size:27px}.demo .figure img{width:100%;height:100%;object-fit:contain;object-position:top left;border:1px solid #dce6ed;border-radius:5px}
.errors .clean-list{columns:2;column-gap:6mm}.conclusion{background:#eaf3f8}.conclusion .big{font-size:14px;font-weight:700;color:#082b54;margin-bottom:1mm}
"""


def panel(title: str, body: str, cls: str = "") -> str:
    return f'<section class="card {cls}"><h2>{title}</h2>{body}</section>'


def figure(name: str) -> str:
    return f'<div class="figure"><img src="../assets/figures/{name}" alt=""></div>'


def header(title: str, subtitle: str, right: str = "") -> str:
    return f'''<header class="header"><img class="logo" src="../assets/misis_logo.png" alt="МИСИС"><div class="title-block"><h1>{title}</h1><div class="subtitle">{subtitle}</div></div>{right}</header>'''


def footer() -> str:
    return f'''<footer class="footer"><span>Методы: Chen et al., KDD’19 · DOI 10.1145/3292500.3330690 · Åström & Murray, 2008 · GMLP / IEC 62304</span><span>Seed 20261212 · SHA {METADATA["model_sha256"][:12]}… · модельный эксперимент</span></footer>'''


OBJECT = '''<div class="formula">Jθ̈ + cθ̇ + kθ = τ &nbsp; · &nbsp; cᵣ = 2√(Jk) + cphase(φ)</div>
<div class="grid2"><div class="fact"><b>0,055 кг·м²</b><span>инерция J</span></div><div class="fact"><b>35 Н·м/рад</b><span>жёсткость k</span></div>
<div class="fact"><b>100 / 50 Гц</b><span>PID / NN</span></div><div class="fact"><b>200 мс</b><span>причинное окно</span></div>
<div class="fact"><b>0,4…8,0</b><span>c, Н·м·с/рад</span></div><div class="fact"><b>6,48 МБ</b><span>буфер 15 мин</span></div></div>'''

STATE_NN = '''<div class="formula">sₖ = [θ, ω, c, φ, τ, F*z, a, c₀, Δĉ, c*, uc, q, age, r, fsafe]ᵀ</div>
<div class="small"><b>32 признака → Dense 32 ReLU → Dense 16 ReLU → Δĉ</b><br>
c* = clip(c₀ + Δĉ; 0,4…8,0) · |Δĉ| ≤ 2,5 · deadband 0,10<br>
96 эпизодов · 23 040 окна · 2 агрегации · split по эпизодам</div>'''

RESULT_TABLE = '''<table class="metrics"><tr><th>После события</th><th>Без NN</th><th>С NN</th><th>Δ</th></tr>
<tr><td>Нагрузка · RMSE, °</td><td>1,537±0,152</td><td>0,328±0,027</td><td class="green"><b>−78,6%</b></td></tr>
<tr><td>Нагрузка · возврат, с</td><td>0,609</td><td>0,211</td><td class="green"><b>−65,4%</b></td></tr>
<tr><td>Опора · RMSE, °</td><td>0,842±0,064</td><td>0,190±0,022</td><td class="green"><b>−77,4%</b></td></tr>
<tr><td>Опора · возврат, с</td><td>0,473</td><td>0,095</td><td class="green"><b>−80,0%</b></td></tr></table>'''

ERRORS = '''<ul class="clean-list small"><li><b>Дрейф гироскопа:</b> невязка → Δc = 0 · 0,38 с.</li>
<li><b>Потеря пакетов:</b> age &gt; 45 мс → watchdog → восстановление.</li>
<li><b>Насыщение:</b> c* ≠ uc → anti-windup и журнал реализации.</li>
<li><b>Утечка split:</b> групповые границы эпизодов.</li>
<li><b>Точный номинал · один эпизод:</b> RMSE 0,110° без NN и 0,133° с NN; это не вывод по всей серии.</li></ul>'''

CONCLUSION = '''<div class="big">NN помогает при изменении J и k,<br>а не «всегда и везде».</div>
<p>Она корректирует c* в сторону cᵣ = 2√(Jk) + cphase(φ) по последним 200 мс. PID и локальная защита не заменяются.</p>
<p><b>Следующий этап:</b> HIL, целевой микроконтроллер, контактная модель и стенд.</p>'''

NOTATIONS = '''<div class="tri"><div><h3>1 · Структурная</h3>''' + figure("control_mini.png") + '''</div><div><h3>2 · Фазовый автомат</h3>''' + figure("fsm_mini.png") + '''</div><div><h3>3 · DFD данных</h3>''' + figure("dfd_mini.png") + '''</div></div>'''

DEMO = '''<div class="figure"><img src="../assets/ui_preview.png" alt="Демо NeuroStep"></div><p class="tiny muted" style="margin-top:1mm">5 сценариев · representative-эпизоды · playback · read-only API · график выше: n=20</p>'''


def html_page(css: str, body: str) -> str:
    return f'<!doctype html><html lang="ru"><head><meta charset="utf-8"><title>NeuroStep · A3</title><style>{BASE}{css}</style></head><body>{body}</body></html>'


def build_one() -> None:
    right = '<div class="result"><div class="result-big">−78,6%</div><div class="result-label">RMSE после скачка нагрузки</div><span class="badge model">МОДЕЛЬНЫЙ СТЕНД</span></div>'
    body = '<main class="poster">' + header("Архитектура данных нейросетевого контроллера протеза", "Обучение · мониторинг · NN-компенсация демпфирования микропроцессорной стопы", right)
    body += '<div class="layout">'
    body += panel('<span class="num">01</span>Объект и параметры', OBJECT, 'object')
    body += panel('<span class="num">02</span>Общий вид системы', figure("system_architecture_wide.png"), 'system')
    body += panel('<span class="num">03</span>Контур в трёх нотациях', NOTATIONS, 'notations')
    body += panel('<span class="num">04</span>Вектор состояния и NN', STATE_NN + figure("nn_mini.png"), 'state-nn')
    body += panel('<span class="num">05</span>Бихевиорограмма · 100 Гц', figure("behaviorgram_wide.png"), 'behavior')
    body += panel('<span class="num">06</span>Где NN выигрывает', figure("comparison.png") + RESULT_TABLE, 'results')
    body += panel('<span class="num">07</span>Демо', DEMO, 'demo')
    body += panel('<span class="num">08</span>Ошибки и последствия', ERRORS, 'errors')
    body += panel('<span class="num">09</span>Вывод', CONCLUSION, 'conclusion')
    body += '</div>' + footer() + '</main>'
    (OUT / "poster_01.html").write_text(html_page(CSS1, body), encoding="utf-8")


def build_two() -> None:
    rail = '''<aside class="rail"><img class="logo" src="../assets/misis_logo.png" alt="МИСИС"><div><h1>NeuroStep<br>Data & Control</h1><p class="lead">Система хранения и обработки данных нейросетевого контроллера протеза</p></div>
    <div class="rail-section"><h2>РЕЗУЛЬТАТ</h2><div class="result-big">−78,6%</div><div class="result-label">RMSE после +50% J · n=20</div><p class="tiny green" style="color:#65dbc4">1,537° → 0,328°</p></div>
    <div class="rail-section"><h2>ОБЪЕКТ</h2><p>J = 0,055 кг·м² · k = 35 Н·м/рад</p><p>c = 0,4…8,0 Н·м·с/рад · τv = 0,04 с</p><div class="formula">cᵣ = 2√(Jk) + cphase(φ)</div></div>
    <div class="rail-section"><h2>СОСТОЯНИЕ</h2><p>θ · ω · c · φ · τ · F*z · a</p><p>c₀ · Δĉ · c* · uc · q · age · r · fsafe</p></div>
    <div class="rail-section"><h2>MLP-КОМПЕНСАТОР</h2><p>32 → 32 ReLU → 16 ReLU → 1</p><p>Окно 200 мс · 50 Гц · |Δĉ| ≤ 2,5</p><p>96 эпизодов · 2 агрегации · без утечки</p><div class="rail-nn"><img src="../assets/figures/nn_mini.png" alt="Архитектура NN"></div></div>
    <div class="rail-section"><h2>ВЫВОД</h2><p>NN адаптирует демпфирование после изменения объекта. В точном номинале база остаётся предпочтительной.</p></div>
    <div class="rail-foot">УЧЕБНАЯ МОДЕЛЬ · НЕ ИСПЫТАНИЕ ИЗДЕЛИЯ<br>Seed 20261212 · ''' + METADATA["model_sha256"][:12] + '''…</div></aside>'''
    main = '''<div class="main"><div class="main-head"><h2>От контура управления к доказательству качества</h2><span class="badge model">МОДЕЛЬНЫЕ ДАННЫЕ</span></div>'''
    main += panel('01 · Общий вид системы', figure("system_architecture_wide.png"), 'top-system')
    main += '<div class="notation-row">' + panel('02 · Структура', figure("control_mini.png")) + panel('03 · Автомат', figure("fsm_mini.png")) + panel('04 · DFD', figure("dfd_mini.png")) + '</div>'
    main += '<div class="center">' + panel('05 · Бихевиорограмма · 10 каналов · 100 Гц', figure("behaviorgram_wide.png")) + panel('06 · Сравнение после возмущения', figure("comparison.png") + RESULT_TABLE, 'results') + '</div>'
    main += '<div class="bottom">' + panel('07 · Демо-интерфейс', DEMO, 'demo') + panel('08 · Ошибки и реакция', ERRORS) + panel('09 · Вывод', CONCLUSION) + '</div>'
    main += '<div class="main-footer">Chen et al., KDD’19: синхронизация · пропуски · групповой split · воспроизводимость · UI не участвует в управлении приводом</div></div>'
    (OUT / "poster_02.html").write_text(html_page(CSS2, '<main class="poster">' + rail + main + '</main>'), encoding="utf-8")


def build_three() -> None:
    right = '<div class="result-cluster"><div><div class="result-big">1,537° → 0,328°</div><div class="result-label">нагрузка · RMSE после события</div></div><div><div class="result-big">0,842° → 0,190°</div><div class="result-label">смена опоры · RMSE</div></div><span class="badge model">МОДЕЛЬНЫЙ СТЕНД</span></div>'
    body = '<main class="poster">' + header("Нейросетевой контроллер протеза: контур, данные, доказательство", "A3 · система хранения и обработки данных для обучения и мониторинга", right)
    body += '<div class="layout">'
    body += panel('01 · Общий вид системы', figure("system_architecture_wide.png"), 'system')
    body += panel('02 · Объект и состояние', OBJECT + '<p class="tiny navy" style="margin-top:1mm"><b>Состояние:</b> механика · решение · качество · защита</p>', 'object')
    body += panel('03 · Бихевиорограмма эпизода · 100 Гц', figure("behaviorgram_wide.png"), 'behavior')
    body += '<div class="control-stack">' + panel('04 · Структурная схема', figure("control_mini.png")) + panel('05 · Фазовый автомат', figure("fsm_mini.png")) + panel('06 · DFD данных', figure("dfd_mini.png")) + '</div>'
    body += panel('07 · Архитектура NN', STATE_NN + figure("nn_mini.png"), 'nn')
    body += panel('08 · Сравнение качества', figure("comparison.png") + RESULT_TABLE, 'results')
    body += panel('09 · Демо', DEMO, 'demo')
    body += panel('10 · Ошибки и последствия', ERRORS, 'errors')
    body += panel('11 · Вывод', CONCLUSION, 'conclusion')
    body += '</div>' + footer() + '</main>'
    (OUT / "poster_03.html").write_text(html_page(CSS3, body), encoding="utf-8")


if __name__ == "__main__":
    build_one()
    build_two()
    build_three()
    print(f"Created 3 HTML posters in {OUT}")
