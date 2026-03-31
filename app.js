const EVENT_META = {
  death: { key: "death", label: "死亡", short: "D", color: "#c44536" },
  ci: { key: "ci", label: "重疾", short: "C", color: "#ef8f00" },
  lapse: { key: "lapse", label: "退保", short: "L", color: "#2c7a3f" },
  survive: { key: "survive", label: "存续", short: "S", color: "#456173" },
};

const PRESETS = [
  {
    id: "none",
    label: "情景一：无事故",
    eventType: null,
    eventMonth: null,
    description: "期间不发生死亡、重疾、退保，适合观察“不发生退保”如何形成负 DOE。",
  },
  {
    id: "lapse10",
    label: "情景二：10月退保",
    eventType: "lapse",
    eventMonth: 10,
    description: "第 10 月退保，观察退保 DOE 在发生月锁定，12 月与 14 月累计结果一致。",
  },
  {
    id: "death10",
    label: "情景三：10月死亡",
    eventType: "death",
    eventMonth: 10,
    description: "第 10 月死亡，利润主要落到死亡 driver，其余 driver 只保留未发生的预期偏差。",
  },
  {
    id: "ci10",
    label: "情景四：10月重疾",
    eventType: "ci",
    eventMonth: 10,
    description: "第 10 月重疾，和死亡情景一样，事件在发生月锁定，后续月份保持平。",
  },
  {
    id: "lapse13",
    label: "补充：13月退保",
    eventType: "lapse",
    eventMonth: 13,
    description: "跨过第二保单年度后退保，适合观察月初保费与年金跳点如何进入当月利润。",
  },
];

const MODEL = {
  annualMortality: 0.0005,
  annualCI: 0.0002,
  annualLapse: 0.1,
  annualPremium: 1000,
  annualAnnuity: 100,
  payTerm: 20,
  coverYears: 60,
  annualInterest: 0,
  displayMonths: 24,
};

const state = {
  eventType: null,
  eventMonth: null,
  activePreset: "none",
};

const timelineEl = document.getElementById("timeline");
const ledgerBodyEl = document.getElementById("ledger-body");
const checkpointCardsEl = document.getElementById("checkpoint-cards");
const examplesGridEl = document.getElementById("examples-grid");
const presetBarEl = document.getElementById("preset-bar");
const scenarioTitleEl = document.getElementById("scenario-title");
const scenarioPathEl = document.getElementById("scenario-path");
const cumulativeChartEl = document.getElementById("cumulative-chart");
const reserveChartEl = document.getElementById("reserve-chart");
const clearScenarioEl = document.getElementById("clear-scenario");

function monthRateFromAnnual(rate) {
  return 1 - Math.pow(1 - rate, 1 / 12);
}

function monthlyState(monthIndex, params = MODEL) {
  const policyYear = Math.floor((monthIndex - 1) / 12) + 1;
  const monthInYear = ((monthIndex - 1) % 12) + 1;
  const mortBase = policyYear <= params.coverYears ? monthRateFromAnnual(params.annualMortality) : 0;
  const ciBase = policyYear <= params.coverYears ? monthRateFromAnnual(params.annualCI) : 0;
  const lapseBase = policyYear <= params.coverYears ? monthRateFromAnnual(params.annualLapse) : 0;

  const qDeath = mortBase * (1 - 0.5 * (ciBase + lapseBase) + (ciBase * lapseBase) / 3);
  const qCI = ciBase * (1 - 0.5 * (mortBase + lapseBase) + (mortBase * lapseBase) / 3);
  const qLapse = lapseBase * (1 - 0.5 * (mortBase + ciBase) + (mortBase * ciBase) / 3);
  const qMaturity = monthInYear === 1 && policyYear > params.coverYears ? 1 : 0;
  const qSurvive = 1 - qDeath - qCI - qLapse - qMaturity;

  const refundBenefit = Math.min(policyYear, params.payTerm) * params.annualPremium;
  const premiumAtStart =
    monthInYear === 1 && policyYear <= params.payTerm ? params.annualPremium : 0;
  const annuityAtStart = monthInYear === 1 && policyYear > 1 ? params.annualAnnuity : 0;
  const monthInterest = Math.pow(1 + params.annualInterest, 1 / 12) - 1;

  return {
    monthIndex,
    policyYear,
    monthInYear,
    qDeath,
    qCI,
    qLapse,
    qMaturity,
    qSurvive,
    premiumAtStart,
    annuityAtStart,
    deathBenefit: refundBenefit,
    ciBenefit: refundBenefit,
    lapseBenefit: refundBenefit,
    monthInterest,
  };
}

function buildModel(params = MODEL) {
  const horizon = params.coverYears * 12 + 1;
  const unitReserve = new Array(horizon + 1).fill(0);

  for (let elapsed = horizon - 1; elapsed >= 0; elapsed -= 1) {
    const month = elapsed + 1;
    const m = monthlyState(month, params);
    const nextReserve = unitReserve[elapsed + 1];
    const expectedNext =
      m.qSurvive * nextReserve +
      m.qDeath * m.deathBenefit +
      m.qCI * m.ciBenefit +
      m.qLapse * m.lapseBenefit;

    unitReserve[elapsed] =
      expectedNext / (1 + m.monthInterest) - m.premiumAtStart + m.annuityAtStart;
  }

  const expectedInForce = new Array(horizon + 1).fill(0);
  const aggregateReserve = new Array(horizon + 1).fill(0);
  expectedInForce[0] = 1;
  aggregateReserve[0] = unitReserve[0];

  for (let elapsed = 0; elapsed < horizon; elapsed += 1) {
    const month = elapsed + 1;
    const m = monthlyState(month, params);
    expectedInForce[elapsed + 1] = expectedInForce[elapsed] * m.qSurvive;
    aggregateReserve[elapsed + 1] = expectedInForce[elapsed + 1] * unitReserve[elapsed + 1];
  }

  return { horizon, unitReserve, expectedInForce, aggregateReserve };
}

const modelCache = buildModel();

function profitForState(elapsedBeforeMonth, actualState, params = MODEL) {
  const month = elapsedBeforeMonth + 1;
  const m = monthlyState(month, params);
  const startReserve = modelCache.unitReserve[elapsedBeforeMonth];
  const endReserve = actualState === "survive" ? modelCache.unitReserve[elapsedBeforeMonth + 1] : 0;
  const monthEndBenefit =
    actualState === "death"
      ? m.deathBenefit
      : actualState === "ci"
        ? m.ciBenefit
        : actualState === "lapse"
          ? m.lapseBenefit
          : 0;

  return (
    startReserve +
    m.premiumAtStart -
    m.annuityAtStart -
    monthEndBenefit -
    endReserve
  );
}

function driverContribution(elapsedBeforeMonth, actualStateKey) {
  const month = elapsedBeforeMonth + 1;
  const m = monthlyState(month, MODEL);
  const profitSurvive = profitForState(elapsedBeforeMonth, "survive");
  const profitDeath = profitForState(elapsedBeforeMonth, "death");
  const profitCI = profitForState(elapsedBeforeMonth, "ci");
  const profitLapse = profitForState(elapsedBeforeMonth, "lapse");

  const contributions = {
    death:
      ((actualStateKey === "death" ? 1 : 0) - m.qDeath) * (profitDeath - profitSurvive),
    ci: ((actualStateKey === "ci" ? 1 : 0) - m.qCI) * (profitCI - profitSurvive),
    lapse:
      ((actualStateKey === "lapse" ? 1 : 0) - m.qLapse) * (profitLapse - profitSurvive),
  };

  const actualProfit =
    actualStateKey === "death"
      ? profitDeath
      : actualStateKey === "ci"
        ? profitCI
        : actualStateKey === "lapse"
          ? profitLapse
          : profitSurvive;

  const expectedProfit =
    m.qSurvive * profitSurvive +
    m.qDeath * profitDeath +
    m.qCI * profitCI +
    m.qLapse * profitLapse;

  return {
    month,
    profitSurvive,
    profitDeath,
    profitCI,
    profitLapse,
    contributions,
    total:
      contributions.death + contributions.ci + contributions.lapse,
    actualProfit,
    expectedProfit,
    startReserve: modelCache.unitReserve[elapsedBeforeMonth],
    premiumAtStart: m.premiumAtStart,
    annuityAtStart: m.annuityAtStart,
    qDeath: m.qDeath,
    qCI: m.qCI,
    qLapse: m.qLapse,
  };
}

function actualStateForMonth(month) {
  if (!state.eventType || !state.eventMonth) {
    return "survive";
  }

  if (month < state.eventMonth) {
    return "survive";
  }

  if (month === state.eventMonth) {
    return state.eventType;
  }

  return "inactive";
}

function runScenario() {
  const monthly = [];
  let cumulative = { death: 0, ci: 0, lapse: 0, total: 0 };
  let eventLocked = false;

  for (let month = 1; month <= MODEL.displayMonths; month += 1) {
    const actualState = actualStateForMonth(month);

    if (eventLocked || actualState === "inactive") {
      monthly.push({
        month,
        actualState: "inactive",
        startReserve: 0,
        mtd: { death: 0, ci: 0, lapse: 0, total: 0 },
        ytd: { ...cumulative },
      });
      continue;
    }

    const row = driverContribution(month - 1, actualState);
    cumulative = {
      death: cumulative.death + row.contributions.death,
      ci: cumulative.ci + row.contributions.ci,
      lapse: cumulative.lapse + row.contributions.lapse,
      total: cumulative.total + row.total,
    };

    monthly.push({
      month,
      actualState,
      startReserve: row.startReserve,
      mtd: {
        death: row.contributions.death,
        ci: row.contributions.ci,
        lapse: row.contributions.lapse,
        total: row.total,
      },
      ytd: { ...cumulative },
      detail: row,
    });

    if (actualState !== "survive") {
      eventLocked = true;
    }
  }

  return monthly;
}

function formatSigned(value) {
  const sign = value >= 0 ? "+" : "";
  return `${sign}${value.toFixed(2)}`;
}

function formatNumber(value) {
  return value.toFixed(2);
}

function scenarioName() {
  if (!state.eventType || !state.eventMonth) {
    return "情景一：期间无事故";
  }
  const label = EVENT_META[state.eventType].label;
  return `自定义情景：第 ${state.eventMonth} 月发生${label}`;
}

function scenarioPathLabel() {
  if (!state.eventType || !state.eventMonth) {
    return `1-${MODEL.displayMonths}月持续存续`;
  }
  return `第 ${state.eventMonth} 月发生${EVENT_META[state.eventType].label}，之后退出 DOE`;
}

function mountPresets() {
  presetBarEl.innerHTML = "";
  PRESETS.forEach((preset) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "preset-button";
    button.textContent = preset.label;
    button.addEventListener("click", () => {
      state.eventType = preset.eventType;
      state.eventMonth = preset.eventMonth;
      state.activePreset = preset.id;
      render();
    });
    presetBarEl.appendChild(button);
  });
}

function mountExamples() {
  examplesGridEl.innerHTML = "";
  PRESETS.slice(0, 4).forEach((preset) => {
    const card = document.createElement("article");
    card.className = "example-card";
    card.innerHTML = `
      <h3>${preset.label}</h3>
      <p>${preset.description}</p>
      <button type="button">载入此示例</button>
    `;
    card.querySelector("button").addEventListener("click", () => {
      state.eventType = preset.eventType;
      state.eventMonth = preset.eventMonth;
      state.activePreset = preset.id;
      render();
    });
    examplesGridEl.appendChild(card);
  });
}

function renderTimeline() {
  timelineEl.innerHTML = "";
  for (let month = 1; month <= MODEL.displayMonths; month += 1) {
    const cell = document.createElement("div");
    cell.className = "month-cell";
    cell.dataset.month = String(month);
    cell.innerHTML = `<div class="month-label">第 ${month} 月</div>`;

    const isEventMonth = state.eventMonth === month && state.eventType;
    const pill = document.createElement("div");

    if (isEventMonth) {
      pill.className = `month-pill pill-${state.eventType}`;
      pill.textContent = EVENT_META[state.eventType].label;
    } else {
      pill.className = "pill-empty";
      pill.textContent = "拖拽事件";
    }

    cell.appendChild(pill);

    cell.addEventListener("dragover", (event) => {
      event.preventDefault();
      cell.classList.add("is-drop-target");
    });
    cell.addEventListener("dragleave", () => {
      cell.classList.remove("is-drop-target");
    });
    cell.addEventListener("drop", (event) => {
      event.preventDefault();
      cell.classList.remove("is-drop-target");
      const eventType = event.dataTransfer.getData("text/plain");
      if (!eventType) {
        return;
      }
      state.eventType = eventType;
      state.eventMonth = month;
      state.activePreset = "custom";
      render();
    });

    timelineEl.appendChild(cell);
  }
}

function renderCheckpointCards(monthly) {
  const checkpoints = [12, 14];
  checkpointCardsEl.innerHTML = "";

  checkpoints.forEach((checkpoint) => {
    const row = monthly[checkpoint - 1];
    const card = document.createElement("article");
    card.className = "checkpoint-card";
    card.innerHTML = `
      <h3>第 ${checkpoint} 月</h3>
      <div class="checkpoint-total">${formatSigned(row.ytd.total)}</div>
      <div class="driver-grid">
        <div class="driver-cell driver-death">
          <strong>死亡</strong>
          <div class="driver-value">${formatSigned(row.ytd.death)}</div>
        </div>
        <div class="driver-cell driver-ci">
          <strong>重疾</strong>
          <div class="driver-value">${formatSigned(row.ytd.ci)}</div>
        </div>
        <div class="driver-cell driver-lapse">
          <strong>退保</strong>
          <div class="driver-value">${formatSigned(row.ytd.lapse)}</div>
        </div>
      </div>
      <div class="legend-row">
        <span class="legend-chip"><span class="legend-dot" style="background:${EVENT_META.death.color}"></span>死亡 driver</span>
        <span class="legend-chip"><span class="legend-dot" style="background:${EVENT_META.ci.color}"></span>重疾 driver</span>
        <span class="legend-chip"><span class="legend-dot" style="background:${EVENT_META.lapse.color}"></span>退保 driver</span>
      </div>
    `;
    checkpointCardsEl.appendChild(card);
  });
}

function renderLedger(monthly) {
  ledgerBodyEl.innerHTML = "";
  monthly.forEach((row) => {
    const tr = document.createElement("tr");
    const actualLabel =
      row.actualState === "inactive"
        ? "已退出"
        : EVENT_META[row.actualState].label;
    tr.innerHTML = `
      <td>第 ${row.month} 月</td>
      <td>${actualLabel}</td>
      <td>${formatNumber(row.startReserve)}</td>
      <td>${formatSigned(row.mtd.death)}</td>
      <td>${formatSigned(row.mtd.ci)}</td>
      <td>${formatSigned(row.mtd.lapse)}</td>
      <td>${formatSigned(row.mtd.total)}</td>
      <td>${formatSigned(row.ytd.death)}</td>
      <td>${formatSigned(row.ytd.ci)}</td>
      <td>${formatSigned(row.ytd.lapse)}</td>
      <td>${formatSigned(row.ytd.total)}</td>
    `;
    ledgerBodyEl.appendChild(tr);
  });
}

function svgEl(name, attrs = {}) {
  const el = document.createElementNS("http://www.w3.org/2000/svg", name);
  Object.entries(attrs).forEach(([key, value]) => el.setAttribute(key, String(value)));
  return el;
}

function buildLinePath(points, xScale, yScale) {
  return points
    .map((point, index) => {
      const x = xScale(point.x);
      const y = yScale(point.y);
      return `${index === 0 ? "M" : "L"}${x.toFixed(2)},${y.toFixed(2)}`;
    })
    .join(" ");
}

function drawAxes(svg, yScale, yTicks) {
  svg.appendChild(
    svgEl("line", { x1: 64, y1: 280, x2: 680, y2: 280, stroke: "rgba(24,33,38,0.18)" })
  );
  svg.appendChild(
    svgEl("line", { x1: 64, y1: 28, x2: 64, y2: 280, stroke: "rgba(24,33,38,0.18)" })
  );

  yTicks.forEach((tick) => {
    const y = yScale(tick);
    svg.appendChild(
      svgEl("line", {
        x1: 64,
        y1: y,
        x2: 680,
        y2: y,
        stroke: "rgba(24,33,38,0.08)",
      })
    );
    const text = svgEl("text", {
      x: 56,
      y: y + 4,
      "text-anchor": "end",
      fill: "#5d676f",
      "font-size": 12,
    });
    text.textContent = tick.toFixed(0);
    svg.appendChild(text);
  });
}

function renderCumulativeChart(monthly) {
  cumulativeChartEl.innerHTML = "";
  const data = {
    death: monthly.map((row) => ({ x: row.month, y: row.ytd.death })),
    ci: monthly.map((row) => ({ x: row.month, y: row.ytd.ci })),
    lapse: monthly.map((row) => ({ x: row.month, y: row.ytd.lapse })),
    total: monthly.map((row) => ({ x: row.month, y: row.ytd.total })),
  };

  const values = Object.values(data).flat().map((p) => p.y);
  const minValue = Math.min(...values, 0);
  const maxValue = Math.max(...values, 0);
  const yPadding = Math.max(40, (maxValue - minValue) * 0.12 || 40);
  const yMin = minValue - yPadding;
  const yMax = maxValue + yPadding;
  const xScale = (x) => 64 + ((x - 1) / (MODEL.displayMonths - 1)) * (680 - 64);
  const yScale = (y) => 280 - ((y - yMin) / (yMax - yMin)) * (280 - 32);
  const yTicks = [yMin, (yMin + yMax) / 2, yMax];

  drawAxes(cumulativeChartEl, yScale, yTicks);

  [6, 12, 18, 24].forEach((month) => {
    const x = xScale(month);
    cumulativeChartEl.appendChild(
      svgEl("line", {
        x1: x,
        y1: 32,
        x2: x,
        y2: 280,
        stroke: "rgba(24,33,38,0.06)",
      })
    );
    const label = svgEl("text", {
      x,
      y: 300,
      "text-anchor": "middle",
      fill: "#5d676f",
      "font-size": 12,
    });
    label.textContent = `M${month}`;
    cumulativeChartEl.appendChild(label);
  });

  const lines = [
    { key: "death", color: EVENT_META.death.color, width: 3 },
    { key: "ci", color: EVENT_META.ci.color, width: 3 },
    { key: "lapse", color: EVENT_META.lapse.color, width: 3 },
    { key: "total", color: "#182126", width: 4 },
  ];

  lines.forEach((line) => {
    cumulativeChartEl.appendChild(
      svgEl("path", {
        d: buildLinePath(data[line.key], xScale, yScale),
        fill: "none",
        stroke: line.color,
        "stroke-width": line.width,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
      })
    );
  });

  if (state.eventMonth) {
    const x = xScale(state.eventMonth);
    cumulativeChartEl.appendChild(
      svgEl("line", {
        x1: x,
        y1: 32,
        x2: x,
        y2: 280,
        stroke: "rgba(24,33,38,0.25)",
        "stroke-dasharray": "6 6",
      })
    );
    const marker = svgEl("text", {
      x,
      y: 24,
      "text-anchor": "middle",
      fill: "#182126",
      "font-size": 12,
      "font-weight": 700,
    });
    marker.textContent = `事件月 M${state.eventMonth}`;
    cumulativeChartEl.appendChild(marker);
  }
}

function renderReserveChart() {
  reserveChartEl.innerHTML = "";
  const unitReservePoints = [];
  const actualReservePoints = [];

  let eventPassed = false;
  for (let month = 1; month <= MODEL.displayMonths; month += 1) {
    const reserveBefore = modelCache.unitReserve[month - 1];
    unitReservePoints.push({ x: month, y: reserveBefore });

    if (eventPassed) {
      actualReservePoints.push({ x: month, y: 0 });
    } else {
      actualReservePoints.push({ x: month, y: reserveBefore });
      if (state.eventMonth === month && state.eventType) {
        eventPassed = true;
      }
    }
  }

  const values = unitReservePoints.map((p) => p.y);
  const yMax = Math.max(...values) + 120;
  const xScale = (x) => 64 + ((x - 1) / (MODEL.displayMonths - 1)) * (680 - 64);
  const yScale = (y) => 280 - (y / yMax) * (280 - 32);
  const yTicks = [0, yMax / 2, yMax];

  drawAxes(reserveChartEl, yScale, yTicks);

  reserveChartEl.appendChild(
    svgEl("path", {
      d: buildLinePath(unitReservePoints, xScale, yScale),
      fill: "none",
      stroke: "#182126",
      "stroke-width": 4,
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
    })
  );
  reserveChartEl.appendChild(
    svgEl("path", {
      d: buildLinePath(actualReservePoints, xScale, yScale),
      fill: "none",
      stroke: "#135d66",
      "stroke-width": 4,
      "stroke-dasharray": "10 8",
      "stroke-linecap": "round",
      "stroke-linejoin": "round",
    })
  );

  [12, 14].forEach((month) => {
    const x = xScale(month);
    reserveChartEl.appendChild(
      svgEl("line", {
        x1: x,
        y1: 32,
        x2: x,
        y2: 280,
        stroke: "rgba(24,33,38,0.06)",
      })
    );
  });

  if (state.eventMonth) {
    const x = xScale(state.eventMonth);
    reserveChartEl.appendChild(
      svgEl("line", {
        x1: x,
        y1: 32,
        x2: x,
        y2: 280,
        stroke: "rgba(196,69,54,0.4)",
        "stroke-dasharray": "6 6",
      })
    );
  }

  [
    { x: 84, y: 52, text: "黑实线：若持续存续的单位准备金" },
    { x: 84, y: 72, text: "蓝虚线：实际状态下的单位准备金路径" },
  ].forEach((item) => {
    const text = svgEl("text", {
      x: item.x,
      y: item.y,
      fill: "#5d676f",
      "font-size": 12,
    });
    text.textContent = item.text;
    reserveChartEl.appendChild(text);
  });
}

function syncPresetState() {
  document.querySelectorAll(".preset-button").forEach((button, index) => {
    button.classList.toggle("is-active", PRESETS[index].id === state.activePreset);
  });
}

function activateTokenDrag() {
  document.querySelectorAll(".token").forEach((token) => {
    token.addEventListener("dragstart", (event) => {
      event.dataTransfer.setData("text/plain", token.dataset.eventType);
      event.dataTransfer.effectAllowed = "move";
    });
  });
}

function render() {
  syncPresetState();
  renderTimeline();

  const monthly = runScenario();
  scenarioTitleEl.textContent = scenarioName();
  scenarioPathEl.textContent = scenarioPathLabel();
  renderCheckpointCards(monthly);
  renderLedger(monthly);
  renderCumulativeChart(monthly);
  renderReserveChart();
}

clearScenarioEl.addEventListener("click", () => {
  state.eventType = null;
  state.eventMonth = null;
  state.activePreset = "none";
  render();
});

mountPresets();
mountExamples();
activateTokenDrag();
render();
