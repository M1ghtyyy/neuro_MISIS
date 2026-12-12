const SCENARIOS = {
  nominal: {
    title: "Штатный цикл",
    description: "Номинальные J и k · без возмущения",
    short: "Проверка без выгоды от адаптации",
    eventTime: null,
    events: [
      { time: 0, level: "ok", title: "Эпизод начат", detail: "Схема каналов и временная сетка прошли проверку" },
      { time: 0.2, level: "ok", title: "Первое окно сформировано", detail: "20 отсчётов · 200 мс · причинная обработка" },
      { time: 6, level: "ok", title: "Эпизод завершён", detail: "Пропусков и переходов на резерв нет" },
    ],
  },
  load_step: {
    title: "Скачок нагрузки",
    description: "+50% эффективной инерции в t = 2 с",
    short: "Успешная NN-компенсация",
    eventTime: 2,
    events: [
      { time: 0, level: "ok", title: "Эпизод начат", detail: "Базовый и нейросетевой контур получают один вход" },
      { time: 2, level: "warn", title: "Изменение нагрузки", detail: "Эффективная инерция увеличена на 50%" },
      { time: 2.22, level: "ok", title: "Ошибка возвращена в допуск", detail: "С NN: скользящий RMSE не превышает 0,75°" },
      { time: 6, level: "ok", title: "Метрики записаны", detail: "Версия модели и конфигурация привязаны к эпизоду" },
    ],
  },
  terrain_change: {
    title: "Смена типа опоры",
    description: "+65% жёсткости в t = 2 с",
    short: "Адаптация демпфирования",
    eventTime: 2,
    events: [
      { time: 0, level: "ok", title: "Эпизод начат", detail: "Исходные параметры соответствуют обучающей области" },
      { time: 2, level: "warn", title: "Изменение жёсткости опоры", detail: "k увеличена на 65% без изменения внешнего протокола" },
      { time: 2.15, level: "ok", title: "Новый режим компенсирован", detail: "Поправка Δĉ ограничена и прошла фильтр" },
      { time: 6, level: "ok", title: "Эпизод завершён", detail: "Результат сохранён для сравнения с базовым законом" },
    ],
  },
  sensor_drift: {
    title: "Дрейф гироскопа",
    description: "Нарастающее смещение после t = 2 с",
    short: "Отказ канала · резервный контур",
    eventTime: 2,
    events: [
      { time: 0, level: "ok", title: "Эпизод начат", detail: "Контроль невязки гироскопа и производной энкодера активен" },
      { time: 2, level: "warn", title: "Начало дрейфа", detail: "В измерение ω добавлено нарастающее смещение" },
      { time: 2.38, level: "error", title: "Канал признан неисправным", detail: "Невязка превысила порог 5 отсчётов подряд · Δc = 0" },
      { time: 6, level: "warn", title: "Работа на резервном контуре", detail: "Базовое c₀(φ) сохраняется, неисправность остаётся в журнале" },
    ],
  },
  packet_loss: {
    title: "Потеря пакетов",
    description: "160 мс без новых данных с t = 2,5 с",
    short: "Watchdog · восстановление",
    eventTime: 2.5,
    events: [
      { time: 0, level: "ok", title: "Эпизод начат", detail: "Монотонные метки времени · потерь нет" },
      { time: 2.5, level: "warn", title: "Пакеты перестали поступать", detail: "Последнее валидное наблюдение сохранено в журнале" },
      { time: 2.54, level: "error", title: "Сработал детектор старых данных", detail: "packet age > 45 мс · переход на c₀(φ)" },
      { time: 2.66, level: "ok", title: "Поток восстановлен", detail: "Новые пакеты приняты, NN-компенсация возобновлена" },
      { time: 6, level: "ok", title: "Эпизод завершён", detail: "Пропуски и событие fallback сохранены отдельно" },
    ],
  },
};

const state = {
  data: null,
  scenario: "load_step",
  tab: "overview",
  behaviorController: "neural",
  index: 0,
  playing: false,
  speed: 2,
  timer: null,
  fraction: 0,
};

const $ = (id) => document.getElementById(id);
const fmt = (value, digits = 2) => Number.isFinite(Number(value))
  ? Number(value).toLocaleString("ru-RU", { minimumFractionDigits: digits, maximumFractionDigits: digits })
  : "—";
const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

function currentScenario() {
  return state.data.scenarios[state.scenario];
}

function currentSeries(controller = "neural") {
  return currentScenario()[controller];
}

function renderScenarioList() {
  $("scenario-list").innerHTML = Object.entries(SCENARIOS).map(([key, scenario]) => `
    <button class="scenario-button ${key === state.scenario ? "active" : ""} ${["sensor_drift", "packet_loss"].includes(key) ? "warning" : ""}" data-scenario="${key}">
      <span class="scenario-dot"></span>
      <span><strong>${scenario.title}</strong><small>${scenario.short}</small></span>
    </button>`).join("");
  document.querySelectorAll("[data-scenario]").forEach((button) => {
    button.addEventListener("click", () => selectScenario(button.dataset.scenario));
  });
}

function selectScenario(key) {
  state.scenario = key;
  state.index = 0;
  state.fraction = 0;
  if (state.timer) clearInterval(state.timer);
  state.timer = null;
  state.playing = false;
  const length = currentSeries().time.length;
  $("time-slider").max = length - 1;
  $("time-slider").value = 0;
  renderScenarioList();
  renderAll();
}

function selectTab(key) {
  state.tab = key;
  document.querySelectorAll(".tab").forEach((button) => button.classList.toggle("active", button.dataset.tab === key));
  document.querySelectorAll(".tab-content").forEach((section) => { section.hidden = section.id !== `tab-${key}`; });
  const titles = { overview: "Мониторинг управляющего цикла", behavior: "Бихевиорограмма эпизода", model: "Данные, модель и воспроизводимость" };
  $("page-title").textContent = titles[key];
  renderAll();
}

function metricFor(name, controller = "neural") {
  const metrics = currentScenario().metrics[controller];
  return metrics[name];
}

function renderMetrics() {
  const neural = currentScenario().metrics.neural;
  const baseline = currentScenario().metrics.baseline;
  const isNominal = state.scenario === "nominal";
  const nnRmse = isNominal ? neural.rmse_deg : neural.post_event_rmse_deg;
  const baseRmse = isNominal ? baseline.rmse_deg : baseline.post_event_rmse_deg;
  const delta = 100 * (1 - nnRmse / baseRmse);
  $("metric-rmse").textContent = fmt(nnRmse);
  $("metric-rmse-delta").textContent = isNominal
    ? `за весь эпизод · без NN: ${fmt(baseRmse)}°`
    : `${delta >= 0 ? "−" : "+"}${fmt(Math.abs(delta), 1)}% к базовому контуру`;
  $("metric-rmse-delta").classList.toggle("positive", delta > 0);
  $("metric-peak").textContent = fmt(neural.peak_error_deg);
  $("metric-peak-base").textContent = `без NN: ${fmt(baseline.peak_error_deg)}°`;
  $("metric-recovery").textContent = isNominal ? "—" : fmt(neural.recovery_s);
  $("metric-recovery-base").textContent = isNominal ? "событие отсутствует" : `без NN: ${fmt(baseline.recovery_s)} с`;
  $("metric-latency").textContent = fmt(state.data.metadata.inference.p99_ms, 4);
}

function chart(container, seriesList, options = {}) {
  const width = 820;
  const height = options.height || 250;
  const margin = { left: 52, right: 16, top: 15, bottom: 31 };
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;
  const time = currentSeries().time;
  const visible = seriesList.filter((series) => !series.hidden);
  const allValues = visible.flatMap((series) => series.values).filter(Number.isFinite);
  let min = allValues.length ? Math.min(...allValues) : -1;
  let max = allValues.length ? Math.max(...allValues) : 1;
  if (Math.abs(max - min) < 1e-8) { min -= 1; max += 1; }
  const padding = (max - min) * 0.12;
  min -= padding;
  max += padding;
  const x = (index) => margin.left + (index / (time.length - 1)) * plotW;
  const y = (value) => margin.top + ((max - value) / (max - min)) * plotH;
  const path = (values) => values.map((value, index) => `${index ? "L" : "M"}${x(index).toFixed(2)},${y(value).toFixed(2)}`).join(" ");
  const grid = Array.from({ length: 5 }, (_, index) => {
    const gy = margin.top + index * plotH / 4;
    const value = max - index * (max - min) / 4;
    return `<line x1="${margin.left}" y1="${gy}" x2="${width - margin.right}" y2="${gy}" stroke="#e5edf2" stroke-width="1"/><text x="${margin.left - 9}" y="${gy + 3}" text-anchor="end" fill="#7b8d9a" font-size="10">${fmt(value, Math.abs(max - min) < 3 ? 1 : 0)}</text>`;
  }).join("");
  const ticks = [0, 1, 2, 3, 4, 5, 6].map((second) => {
    const index = clamp(Math.round(second / 0.02), 0, time.length - 1);
    return `<text x="${x(index)}" y="${height - 8}" text-anchor="middle" fill="#7b8d9a" font-size="10">${second} с</text>`;
  }).join("");
  const eventTime = SCENARIOS[state.scenario].eventTime;
  const eventIndex = eventTime === null ? null : Math.round(eventTime / 0.02);
  const eventLine = eventIndex === null ? "" : `<line x1="${x(eventIndex)}" y1="${margin.top}" x2="${x(eventIndex)}" y2="${height - margin.bottom}" stroke="#c94747" stroke-width="1.2" stroke-dasharray="5 4"/>`;
  const lines = visible.map((series) => `<path d="${path(series.values)}" fill="none" stroke="${series.color}" stroke-width="${series.width || 2}" stroke-dasharray="${series.dash || "none"}" stroke-linejoin="round" stroke-linecap="round"/>`).join("");
  const cursorX = x(state.index);
  const cursor = `<line x1="${cursorX}" y1="${margin.top}" x2="${cursorX}" y2="${height - margin.bottom}" stroke="#082b54" stroke-opacity="0.45" stroke-width="1"/><circle cx="${cursorX}" cy="${margin.top + 3}" r="3" fill="#082b54"/>`;
  const labels = visible.map((series, index) => `<text x="${margin.left + 8}" y="${margin.top + 14 + index * 15}" fill="${series.color}" font-size="10" font-weight="600">${series.name}</text>`).join("");
  container.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${options.label || "График эпизода"}">${grid}${ticks}${eventLine}${lines}${cursor}${labels}</svg>`;
}

function renderCharts() {
  const baseline = currentSeries("baseline");
  const neural = currentSeries("neural");
  chart($("angle-chart"), [
    { name: "Эталон", values: neural.theta_ref, color: "#172b3a", width: 2.2, hidden: !$("show-reference").checked },
    { name: "Без NN", values: baseline.theta, color: "#92a7b8", width: 1.8, hidden: !$("show-baseline").checked },
    { name: "С NN", values: neural.theta, color: "#00a9ce", width: 2.1, hidden: !$("show-neural").checked },
  ], { label: "Угол протеза и эталонный отклик" });
  chart($("damping-chart"), [
    { name: "c без NN", values: baseline.damping, color: "#92a7b8" },
    { name: "c с NN", values: neural.damping, color: "#00a9ce" },
    { name: "τ", values: neural.torque, color: "#e88735", width: 1.5 },
  ], { height: 195, label: "Демпфирование и внешний момент" });
}

function renderState() {
  const series = currentSeries("neural");
  const index = state.index;
  const fallback = series.fallback[index] > 0.5;
  $("controller-state").textContent = fallback ? "Резервный контур" : "Нейросетевой контур";
  const badge = $("state-badge");
  badge.textContent = fallback ? "FALLBACK" : "НОРМА";
  badge.className = `state-badge ${fallback ? "error" : "ok"}`;
  $("state-theta").textContent = fmt(series.theta[index]);
  $("state-omega").textContent = fmt(series.omega[index]);
  $("state-damping").textContent = fmt(series.damping[index]);
  $("state-phase").textContent = fmt(series.phase[index]);
  $("state-age").textContent = `${fmt(series.packet_age[index] * 1000, 0)} мс`;
  $("state-age").classList.toggle("danger", series.packet_age[index] > 0.045);
  $("state-innovation").textContent = `${fmt(series.innovation[index], 3)} рад/с`;
  $("state-innovation").classList.toggle("danger", series.innovation[index] > 0.24);
  $("state-fallback").textContent = fallback ? "активен · Δc = 0" : "не активен";
  $("state-fallback").classList.toggle("danger", fallback);
  const stages = [
    ["Приём пакета", series.packet_age[index] > 0.045 ? "старое" : "валиден"],
    ["Синхронизация", "100 Гц"],
    ["Признаки", "32"],
    ["Инференс", fallback ? "обход" : "50 Гц"],
    ["Журнал", "записано"],
  ];
  $("pipeline").innerHTML = stages.map(([name, status]) => `<div class="pipeline-step"><i>✓</i><strong>${name}</strong><small>${status}</small></div>`).join("");
  $("play-time").textContent = `${fmt(series.time[index])} / ${fmt(series.time[series.time.length - 1])} с`;
  $("time-slider").value = index;
}

function renderEvents() {
  const events = SCENARIOS[state.scenario].events;
  const time = currentSeries().time[state.index];
  $("event-count").textContent = `${events.length} событий`;
  $("event-log").innerHTML = events.map((event) => `
    <div class="event-item ${event.level === "error" ? "error" : event.level === "warn" ? "warn" : ""} ${time >= event.time && (event === events[0] || events.filter((item) => item.time <= time).at(-1) === event) ? "current" : ""}">
      <time>${fmt(event.time)} с</time><i></i><div><strong>${event.title}</strong><small>${event.detail}</small></div>
    </div>`).join("");
}

function renderBehaviorgram() {
  const series = currentSeries(state.behaviorController);
  const rows = [
    ["Фаза φ", "phase", "0…1", "#082b54"],
    ["Внешний момент τ", "torque", "Н·м", "#e88735"],
    ["Нагрузка Fz*", "load", "норм.", "#0868ac"],
    ["Угол θ", "theta", "°", "#00a9ce"],
    ["Эталон θref", "theta_ref", "°", "#172b3a"],
    ["Скорость ω", "omega", "рад/с", "#0868ac"],
    ["Демпфирование c", "damping", "Н·м·с/рад", "#118a72"],
    ["Целевая c*", "c_target", "Н·м·с/рад", "#082b54"],
    ["Ускорение a", "acceleration", "рад/с²", "#e88735"],
    ["Невязка датчика", "innovation", "рад/с", "#c94747"],
  ];
  $("behaviorgram").innerHTML = rows.map(([label, key, unit, color], index) => `
    <div class="behavior-row"><label>${label}</label><div class="behavior-chart" id="behavior-${index}"></div><small>${unit}</small></div>`).join("");
  rows.forEach(([, key, , color], index) => {
    chart($(`behavior-${index}`), [{ name: "", values: series[key], color, width: 1.4 }], { height: 48, label: key });
  });
}

function renderModel() {
  const metadata = state.data.metadata;
  $("model-r2").textContent = fmt(metadata.training.train_r2_residual, 3);
  $("model-hash").textContent = metadata.model_sha256;
}

function renderAll() {
  if (!state.data) return;
  const scenario = SCENARIOS[state.scenario];
  $("current-scenario").textContent = scenario.title;
  $("current-description").textContent = scenario.description;
  $("play-button").textContent = state.playing ? "❚❚ Пауза" : "▶ Запустить";
  renderMetrics();
  renderState();
  if (state.tab === "overview") {
    renderCharts();
    renderEvents();
  } else if (state.tab === "behavior") {
    renderBehaviorgram();
  } else {
    renderModel();
  }
}

function setPlaying(playing) {
  if (state.timer) clearInterval(state.timer);
  state.timer = null;
  state.playing = playing;
  if (playing) {
    state.timer = setInterval(() => {
      state.fraction += 0.05 * state.speed / 0.02;
      const advance = Math.floor(state.fraction);
      if (advance > 0) {
        state.fraction -= advance;
        state.index = Math.min(currentSeries().time.length - 1, state.index + advance);
      }
      if (state.index >= currentSeries().time.length - 1) {
        setPlaying(false);
      } else {
        renderAll();
      }
    }, 50);
  }
  renderAll();
}

async function init() {
  try {
    const response = await fetch("./data/scenarios.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    state.data = await response.json();
    $("time-slider").max = currentSeries().time.length - 1;
    renderScenarioList();
    renderAll();
  } catch (error) {
    $("error-banner").hidden = false;
    $("error-banner").textContent = `Не удалось загрузить данные: ${error.message}. Запустите локальный сервер через ./run_demo.sh, а не открывайте HTML как file://.`;
  }
}

document.querySelectorAll(".tab").forEach((button) => button.addEventListener("click", () => selectTab(button.dataset.tab)));
["show-reference", "show-baseline", "show-neural"].forEach((id) => $(id).addEventListener("change", renderCharts));
$("play-button").addEventListener("click", () => {
  if (state.index >= currentSeries().time.length - 1) state.index = 0;
  setPlaying(!state.playing);
});
$("reset-button").addEventListener("click", () => { state.index = 0; state.fraction = 0; setPlaying(false); });
$("speed-select").addEventListener("change", (event) => { state.speed = Number(event.target.value); });
$("time-slider").addEventListener("input", (event) => { state.index = Number(event.target.value); setPlaying(false); });
document.querySelectorAll("#behavior-controller button").forEach((button) => button.addEventListener("click", () => {
  state.behaviorController = button.dataset.value;
  document.querySelectorAll("#behavior-controller button").forEach((item) => item.classList.toggle("active", item === button));
  renderBehaviorgram();
}));

init();
