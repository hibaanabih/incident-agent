// Shows the recorded incidents from demo-data.js. No server and no AI calls.

const CAUSES = {
  bad_deploy: {
    name: "A bad deploy",
    why: "Errors start right after the deploy, and the same exception repeats. Database connections and memory stay normal.",
  },
  db_pool_exhausted: {
    name: "Too many database connections",
    why: "Database connections climb to the limit of 20 and stay there. Requests wait for a free one, so they become slow and time out.",
  },
  memory_leak: {
    name: "A memory leak",
    why: "Memory climbs to nearly 100 percent, then drops when the process is killed (code 137) and restarts. The pattern repeats.",
  },
};

const METRICS = [
  { key: "error_rate_percent", name: "Failed requests", unit: "%", max: 80 },
  { key: "latency_ms", name: "Response time", unit: " ms", max: 5500 },
  { key: "db_connections", name: "Database connections", unit: "", max: 22, limit: 20, note: " of 20" },
  { key: "memory_percent", name: "Memory used", unit: "%", max: 105, limit: 100 },
];

const LAST_MINUTE = 59;
const $ = id => document.getElementById(id);
const clock = minute => `09:${String(minute).padStart(2, "0")}`;
const toMinute = time => Number(time.split(":")[1]);
const percent = minute => (minute / LAST_MINUTE) * 100;

let current = 0;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function showIncident(index) {
  current = index;
  const incident = DEMO.incidents[index];

  [...$("picker").children].forEach((button, i) => button.setAttribute("aria-pressed", String(i === index)));
  $("alert").textContent = incident.alert.replace("bookstore-api: customers", "Customers");
  drawCharts(incident);
  drawTable(incident);
  drawLog(incident);
  drawChoices(incident);
}

// ----- Charts -----

function drawCharts(incident) {
  const charts = $("charts");
  charts.replaceChildren();

  const start = toMinute(incident.alert.match(/09:\d\d/)[0]);
  const deploy = incident.logs.find(entry => entry.message.startsWith("Deploy finished"));
  const markers = element("div", "markers");
  charts.append(markers);
  if (deploy) addMarker(charts, markers, "deploy", toMinute(deploy.time), `Deploy ${deploy.time}`);
  addMarker(charts, markers, "start", start, `Errors start ${clock(start)}`);

  const readouts = METRICS.map(metric => {
    const strip = element("div", "strip");
    const head = element("div", "strip-head");
    const readout = element("span");
    head.append(element("span", "", metric.name), readout);
    strip.append(head);
    strip.insertAdjacentHTML("beforeend", drawLine(metric, incident.metrics[metric.key]));
    charts.append(strip);
    return readout;
  });

  const axis = element("div", "axis");
  axis.append(...[0, 20, 40, 59].map(minute => element("span", "", clock(minute))));
  charts.append(axis);

  const cursor = element("div", "rule cursor");
  charts.append(cursor);

  let selected = LAST_MINUTE;
  function readValues(minute) {
    selected = Math.max(0, Math.min(LAST_MINUTE, minute));
    cursor.style.left = `${percent(selected)}%`;
    METRICS.forEach((metric, i) => {
      const value = incident.metrics[metric.key][selected];
      readouts[i].textContent = `${value}${metric.note || metric.unit} at ${clock(selected)}`;
    });
  }
  readValues(LAST_MINUTE);

  charts.onpointermove = event => {
    const box = charts.getBoundingClientRect();
    readValues(Math.round(((event.clientX - box.left) / box.width) * LAST_MINUTE));
  };
  charts.onkeydown = event => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
    event.preventDefault();
    readValues(selected + (event.key === "ArrowRight" ? 1 : -1));
  };
}

function addMarker(charts, markers, type, minute, text) {
  const label = element("span", type + (minute > 35 ? " flip" : ""), text);
  label.style.left = `${percent(minute)}%`;
  markers.append(label);
  const rule = element("div", `rule ${type}`);
  rule.style.left = `${percent(minute)}%`;
  charts.append(rule);
}

function drawLine(metric, values) {
  const y = value => 100 - (value / metric.max) * 100;
  const path = values.map((value, minute) => `${minute ? "L" : "M"}${minute} ${y(value).toFixed(1)}`).join("");
  const limit = metric.limit ? `<line class="limit" x1="0" x2="${LAST_MINUTE}" y1="${y(metric.limit)}" y2="${y(metric.limit)}" stroke-dasharray="4 4"/>` : "";
  return `<svg viewBox="0 0 ${LAST_MINUTE} 100" preserveAspectRatio="none" aria-hidden="true">
    <line x1="20" x2="20" y1="0" y2="100"/><line x1="40" x2="40" y1="0" y2="100"/>${limit}<path d="${path}"/></svg>`;
}

function drawTable(incident) {
  const table = element("table");
  const head = table.createTHead().insertRow();
  ["Time", ...METRICS.map(metric => metric.name)].forEach(name => {
    const cell = element("th", "", name);
    cell.scope = "col";
    head.append(cell);
  });
  const body = table.createTBody();
  for (let minute = 0; minute <= LAST_MINUTE; minute += 3) {
    const row = body.insertRow();
    row.insertCell().textContent = clock(minute);
    METRICS.forEach(metric => {
      row.insertCell().textContent = incident.metrics[metric.key][minute] + metric.unit;
    });
  }
  $("table").replaceChildren(table);
}

// ----- Log -----

function drawLog(incident) {
  const showAll = $("showAll").checked;
  const lines = incident.logs
    .filter(entry => showAll || !entry.message.startsWith("GET /books/"))
    .map(entry => {
      const line = element("li", entry.level);
      line.append(element("span", "", entry.time), element("span", "", entry.level), element("span", "", entry.message));
      return line;
    });
  $("log").replaceChildren(...lines);
  $("log").scrollTop = 0;
}

// ----- Decision -----

function drawChoices(incident) {
  $("result").replaceChildren();
  const buttons = Object.entries(CAUSES).map(([id, cause]) => {
    const button = element("button", "", cause.name);
    button.type = "button";
    button.dataset.cause = id;
    button.onclick = () => showResult(incident, id);
    return button;
  });
  $("choices").replaceChildren(...buttons);
}

function showResult(incident, answer) {
  const correct = answer === incident.cause;
  [...$("choices").children].forEach(button => {
    button.disabled = true;
    if (button.dataset.cause === incident.cause) button.classList.add("actual");
    else if (button.dataset.cause === answer) button.classList.add("wrong");
  });

  const cause = CAUSES[incident.cause];
  const rules = incident.baseline;
  const rulesCorrect = rules.cause === incident.cause;
  const next = element("button", "next", "Next incident");
  next.type = "button";
  next.onclick = () => {
    showIncident((current + 1) % DEMO.incidents.length);
    $("picker").children[current].focus({ preventScroll: true });
    $("picker").scrollIntoView();
  };

  $("result").replaceChildren(
    element("p", "verdict", correct ? "Correct." : `Not this time. It was ${cause.name[0].toLowerCase()}${cause.name.slice(1)}.`),
    element("p", "", cause.why),
    element("p", "", `The simple rules answered “${CAUSES[rules.cause].name}”, which is ${rulesCorrect ? "right" : "wrong"}. Their reason: ${rules.evidence[0]}.`),
    next,
  );
}

// ----- Score -----

function drawScore() {
  const { correct, count, perCause } = DEMO.evaluation;
  $("scoreText").textContent = `They found the right cause in ${correct} of ${count} test incidents. They blame the last deploy, so a harmless deploy fools them.`;
  $("scoreRows").replaceChildren(...Object.entries(perCause).map(([id, [right, total]]) => {
    const row = element("div", "score-row");
    const dots = element("span", "dots");
    dots.setAttribute("aria-hidden", "true");
    for (let i = 0; i < total; i++) dots.append(element("i", i < right ? "hit" : ""));
    row.append(element("span", "", CAUSES[id].name), dots, element("span", "", `${right} of ${total}`));
    return row;
  }));
}

DEMO.incidents.forEach((incident, index) => {
  const button = element("button", "", `Incident ${index + 1}`);
  button.type = "button";
  button.onclick = () => showIncident(index);
  $("picker").append(button);
});
$("showAll").onchange = () => drawLog(DEMO.incidents[current]);
drawScore();
showIncident(0);
