const metricLabels = {
  soil_moisture_mean: "Soil moisture",
  t2m_max: "Max temperature",
  wind_max: "Max wind",
  precipitation_total: "Precipitation",
  humidity_mean: "Humidity",
  fire_detected: "Fire label",
};

const metricUnits = {
  soil_moisture_mean: "m3/m3",
  t2m_max: "deg C",
  wind_max: "m/s",
  precipitation_total: "mm/day",
  humidity_mean: "%",
  fire_detected: "rows",
};

const state = {
  data: null,
  metric: "soil_moisture_mean",
  period: null,
  fireOnly: false,
};

const els = {
  coverageMessage: document.querySelector("#coverage-message"),
  coveragePill: document.querySelector("#coverage-pill"),
  metricGrid: document.querySelector("#metric-grid"),
  periodSelect: document.querySelector("#period-select"),
  metricSelect: document.querySelector("#metric-select"),
  fireOnly: document.querySelector("#fire-only"),
  resetView: document.querySelector("#reset-view"),
  trendChart: document.querySelector("#trend-chart"),
  mapChart: document.querySelector("#map-chart"),
  labelChart: document.querySelector("#label-chart"),
  rowTable: document.querySelector("#row-table"),
  tableCount: document.querySelector("#table-count"),
  trendLabel: document.querySelector("#trend-label"),
  mapLabel: document.querySelector("#map-label"),
};

fetch("./public/data/dashboard_data.json")
  .then((response) => {
    if (!response.ok) {
      throw new Error("Dashboard data not found. Run scripts/export_dashboard_data.py");
    }
    return response.json();
  })
  .then((data) => {
    state.data = data;
    state.period = latestPeriod(data);
    initControls(data);
    render();
  })
  .catch((error) => {
    els.coverageMessage.textContent = error.message;
    els.coveragePill.textContent = "No data";
    els.coveragePill.classList.add("warn");
  });

function initControls(data) {
  const periods = [...new Set(data.grid_rows.map((row) => row.period_start))].sort();
  els.periodSelect.innerHTML = periods
    .map((period) => `<option value="${period}">${period}</option>`)
    .join("");
  els.periodSelect.value = state.period;

  els.periodSelect.addEventListener("change", () => {
    state.period = els.periodSelect.value;
    render();
  });

  els.metricSelect.addEventListener("change", () => {
    state.metric = els.metricSelect.value;
    render();
  });

  els.fireOnly.addEventListener("change", () => {
    state.fireOnly = els.fireOnly.checked;
    render();
  });

  els.resetView.addEventListener("click", () => {
    state.metric = "soil_moisture_mean";
    state.period = latestPeriod(state.data);
    state.fireOnly = false;
    els.metricSelect.value = state.metric;
    els.periodSelect.value = state.period;
    els.fireOnly.checked = false;
    render();
  });
}

function render() {
  const data = state.data;
  const meta = data.metadata;
  const coverageOk = meta.has_2015_onward_data;

  els.coverageMessage.textContent = coverageOk
    ? `Loaded ${meta.rows.toLocaleString()} rows from ${meta.first_period} to ${meta.last_period}.`
    : `Loaded ${meta.rows.toLocaleString()} rows from ${meta.first_period} to ${meta.last_period}; historical 2015-onward data is not present yet.`;
  els.coveragePill.textContent = coverageOk ? "2015 onward ready" : "Historical gap";
  els.coveragePill.className = `status-pill ${coverageOk ? "ok" : "warn"}`;

  renderMetricCards(data);
  renderTrend(data.period_summary, state.metric);
  renderMap(filteredRows(), state.metric);
  renderLabelChart(data);
  renderTable(filteredRows());
}

function renderMetricCards(data) {
  const meta = data.metadata;
  const splitRows = Object.fromEntries(data.split_counts.map((row) => [row.split, row.rows]));
  const cards = [
    ["Rows", meta.rows.toLocaleString()],
    ["Grid cells", meta.grid_cells.toLocaleString()],
    ["First period", meta.first_period],
    ["Last period", meta.last_period],
    ["Train rows", (splitRows.train || 0).toLocaleString()],
    ["Test rows", (splitRows.test || 0).toLocaleString()],
  ];

  els.metricGrid.innerHTML = cards
    .map(([label, value]) => `<article class="metric-card"><span>${label}</span><strong>${value}</strong></article>`)
    .join("");
}

function renderTrend(rows, metric) {
  els.trendLabel.textContent = `${metricLabels[metric]} (${metricUnits[metric]})`;
  const width = 880;
  const height = 330;
  const pad = { top: 22, right: 24, bottom: 42, left: 54 };
  const values = rows.map((row) => Number(row[metric] || 0));
  const x = scaleBand(rows.map((row) => row.period_start), pad.left, width - pad.right);
  const y = scaleLinear(values, height - pad.bottom, pad.top);
  const points = rows.map((row) => `${x(row.period_start)},${y(Number(row[metric] || 0))}`).join(" ");

  els.trendChart.setAttribute("viewBox", `0 0 ${width} ${height}`);
  els.trendChart.innerHTML = `
    <line x1="${pad.left}" y1="${height - pad.bottom}" x2="${width - pad.right}" y2="${height - pad.bottom}" stroke="#d8dee6" />
    <line x1="${pad.left}" y1="${pad.top}" x2="${pad.left}" y2="${height - pad.bottom}" stroke="#d8dee6" />
    <polyline fill="none" stroke="#167c7a" stroke-width="3" points="${points}" />
    ${rows.map((row) => `<circle cx="${x(row.period_start)}" cy="${y(Number(row[metric] || 0))}" r="4" fill="#167c7a"><title>${row.period_start}: ${fmt(row[metric])}</title></circle>`).join("")}
    ${axisLabels(rows, x, height - pad.bottom)}
    <text class="axis-label" x="${pad.left}" y="${pad.top - 8}">${metricLabels[metric]}</text>
  `;
}

function renderMap(rows, metric) {
  els.mapLabel.textContent = `${state.period} · ${metricLabels[metric]}`;
  const width = 560;
  const height = 330;
  const pad = 24;

  if (!rows.length) {
    els.mapChart.setAttribute("viewBox", `0 0 ${width} ${height}`);
    els.mapChart.innerHTML = `<text class="empty-note" x="24" y="48">No rows for this selection.</text>`;
    return;
  }

  const lons = rows.map((row) => Number(row.lon));
  const lats = rows.map((row) => Number(row.lat));
  const values = rows.map((row) => Number(row[metric] || 0));
  const x = scaleLinear(lons, pad, width - pad);
  const y = scaleLinear(lats, height - pad, pad);
  const color = colorScale(values, metric);

  els.mapChart.setAttribute("viewBox", `0 0 ${width} ${height}`);
  els.mapChart.innerHTML = `
    <rect x="${pad}" y="${pad}" width="${width - pad * 2}" height="${height - pad * 2}" fill="#f5f7fa" stroke="#d8dee6" />
    ${rows.map((row) => `<circle cx="${x(Number(row.lon))}" cy="${y(Number(row.lat))}" r="3.5" fill="${color(Number(row[metric] || 0))}" opacity="0.82"><title>cell ${row.cell_id}: ${fmt(row[metric])}</title></circle>`).join("")}
    <text class="axis-label" x="${pad}" y="${height - 6}">Longitude</text>
    <text class="axis-label" x="${pad}" y="16">Latitude</text>
  `;
}

function renderLabelChart(data) {
  const total = data.metadata.rows;
  const positives = data.metadata.fire_positive_rows;
  const negatives = total - positives;
  const width = 420;
  const height = 330;
  const max = Math.max(negatives, positives, 1);
  const barWidth = 96;
  const base = 275;
  const negHeight = (negatives / max) * 210;
  const posHeight = (positives / max) * 210;

  els.labelChart.setAttribute("viewBox", `0 0 ${width} ${height}`);
  els.labelChart.innerHTML = `
    <line x1="60" y1="${base}" x2="360" y2="${base}" stroke="#d8dee6" />
    <rect x="90" y="${base - negHeight}" width="${barWidth}" height="${negHeight}" fill="#3366a8" />
    <rect x="230" y="${base - posHeight}" width="${barWidth}" height="${posHeight}" fill="#bc4237" />
    <text class="axis-label" x="108" y="302">No fire</text>
    <text class="axis-label" x="258" y="302">Fire</text>
    <text class="axis-label" x="102" y="${base - negHeight - 8}">${negatives.toLocaleString()}</text>
    <text class="axis-label" x="250" y="${base - posHeight - 8}">${positives.toLocaleString()}</text>
  `;
}

function renderTable(rows) {
  const shown = rows.slice(0, 80);
  els.tableCount.textContent = `${rows.length.toLocaleString()} rows selected`;
  els.rowTable.innerHTML = shown
    .map(
      (row) => `
        <tr>
          <td>${row.period_start}</td>
          <td>${row.cell_id}</td>
          <td>${fmt(row.lat)}</td>
          <td>${fmt(row.lon)}</td>
          <td>${fmt(row.soil_moisture_mean)}</td>
          <td>${fmt(row.t2m_max)}</td>
          <td>${fmt(row.wind_max)}</td>
          <td>${fmt(row.precipitation_total)}</td>
          <td>${fmt(row.humidity_mean)}</td>
          <td>${row.fire_detected}</td>
        </tr>
      `
    )
    .join("");
}

function filteredRows() {
  return state.data.grid_rows.filter((row) => {
    const periodMatch = row.period_start === state.period;
    const fireMatch = !state.fireOnly || Number(row.fire_detected) === 1;
    return periodMatch && fireMatch;
  });
}

function latestPeriod(data) {
  return [...new Set(data.grid_rows.map((row) => row.period_start))].sort().at(-1);
}

function scaleLinear(values, outMin, outMax) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  return (value) => outMin + ((value - min) / span) * (outMax - outMin);
}

function scaleBand(values, outMin, outMax) {
  const unique = [...new Set(values)];
  const step = unique.length > 1 ? (outMax - outMin) / (unique.length - 1) : 0;
  const lookup = Object.fromEntries(unique.map((value, index) => [value, outMin + index * step]));
  return (value) => lookup[value] ?? outMin;
}

function colorScale(values, metric) {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const palette =
    metric === "fire_detected"
      ? ["#d7dee8", "#bc4237"]
      : ["#3366a8", "#167c7a", "#c88724", "#bc4237"];
  return (value) => {
    if (metric === "fire_detected") {
      return Number(value) > 0 ? palette[1] : palette[0];
    }
    const t = (value - min) / span;
    return palette[Math.min(palette.length - 1, Math.floor(t * palette.length))];
  };
}

function axisLabels(rows, x, y) {
  return rows
    .map((row, index) => {
      if (index % Math.ceil(rows.length / 6) !== 0) return "";
      return `<text class="axis-label" x="${x(row.period_start) - 28}" y="${y + 24}">${row.period_start}</text>`;
    })
    .join("");
}

function fmt(value) {
  const number = Number(value);
  if (!Number.isFinite(number)) return "n/a";
  return Math.abs(number) >= 10 ? number.toFixed(1) : number.toFixed(3);
}
