const history = [];
const canvas = document.querySelector("#trend");
const context = canvas.getContext("2d");

function drawTrend() {
  const bounds = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, Math.floor(bounds.width * ratio));
  canvas.height = Math.max(1, Math.floor(bounds.height * ratio));
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  const width = bounds.width;
  const height = bounds.height;
  const padding = { top: 8, right: 4, bottom: 20, left: 2 };
  const plotWidth = width - padding.left - padding.right;
  const plotHeight = height - padding.top - padding.bottom;
  const y = value => padding.top + plotHeight * (1 - value / 100);

  context.clearRect(0, 0, width, height);
  context.font = "8px Cascadia Code, Consolas, monospace";
  for (let mark = 0; mark <= 100; mark += 25) {
    context.strokeStyle = "rgba(145, 162, 154, .18)";
    context.beginPath();
    context.moveTo(padding.left, y(mark));
    context.lineTo(width - padding.right, y(mark));
    context.stroke();
  }

  const series = [
    { key: "target", color: "#ffb84d", dash: [4, 4] },
    { key: "setpoint", color: "#ff695e", dash: [] },
    { key: "level", color: "#49c9b0", dash: [] },
  ];
  for (const line of series) {
    context.strokeStyle = line.color;
    context.lineWidth = line.key === "level" ? 2 : 1.5;
    context.setLineDash(line.dash);
    context.beginPath();
    history.forEach((point, index) => {
      const x = padding.left + (history.length < 2 ? plotWidth : plotWidth * index / (history.length - 1));
      if (index === 0) context.moveTo(x, y(point[line.key]));
      else context.lineTo(x, y(point[line.key]));
    });
    context.stroke();
  }
  context.setLineDash([]);
}

function renderEvents(events) {
  const list = document.querySelector("#event-list");
  document.querySelector("#event-count").textContent = `${events.length} EVENTOS`;
  if (!events.length) {
    list.innerHTML = '<div class="empty-state">Aún no hay escrituras registradas.</div>';
    return;
  }
  list.replaceChildren(...events.map(event => {
    const row = document.createElement("div");
    row.className = "event-row";
    const time = document.createElement("time");
    time.textContent = event.time;
    const actor = document.createElement("strong");
    actor.textContent = event.actor;
    const value = document.createElement("em");
    value.textContent = `${Number(event.value).toFixed(0)}%`;
    row.append(time, actor, value);
    return row;
  }));
}

function renderTank(level) {
  const clamped = Math.max(0, Math.min(100, level));
  const top = 316 - clamped * 2.68;
  const height = 316 - top;
  document.querySelector("#water").setAttribute("y", top.toFixed(1));
  document.querySelector("#water").setAttribute("height", height.toFixed(1));
  document.querySelector("#waterline").setAttribute("transform", `translate(0 ${top - 166})`);
  document.querySelector("#level-marker").style.top = `${(top / 340) * 100}%`;
  document.querySelector("#level-value").textContent = clamped.toFixed(1);
}

async function update() {
  try {
    const response = await fetch("/api/state", { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const state = await response.json();
    document.querySelector("#connection-state").textContent = "API: conectada";
    document.querySelector("#setpoint-value").textContent = state.setpoint.toFixed(0);
    document.querySelector("#target-value").textContent = state.operator_target.toFixed(0);
    document.querySelector("#deviation-value").textContent = Math.abs(state.setpoint - state.operator_target).toFixed(0);
    document.querySelector("#last-actor").textContent = state.last_actor;
    renderTank(state.level);

    if (state.public_read_only) {
      document.querySelector(".mission-panel h2").textContent = "Demostración pública de solo lectura";
      document.querySelector(".mission-panel p").textContent = "El operador y el bot simulan el conflicto dentro del servidor. Las escrituras HTTP externas están bloqueadas; el reto vulnerable se ejecuta en local.";
      document.querySelector(".mission-status").lastChild.textContent = " SIMULACIÓN INTERNA";
    }

    const strip = document.querySelector("#status-strip");
    strip.classList.toggle("compromised", state.compromised);
    document.querySelector("#status-icon").textContent = state.compromised ? "!" : "OK";
    document.querySelector("#status-title").textContent = state.compromised ? "SISTEMA COMPROMETIDO" : "Proceso bajo control";
    document.querySelector("#status-detail").textContent = state.compromised
      ? `El PLC sigue ${state.setpoint.toFixed(0)}%, pero el operador solicita ${state.operator_target.toFixed(0)}%.`
      : "La referencia del PLC coincide con el objetivo del operador.";

    history.push({ level: state.level, setpoint: state.setpoint, target: state.operator_target });
    if (history.length > 60) history.shift();
    drawTrend();
    renderEvents(state.events);
  } catch {
    document.querySelector("#connection-state").textContent = "API: sin conexión";
    document.querySelector("#status-title").textContent = "Simulador no disponible";
    document.querySelector("#status-detail").textContent = "Inicia la API local para recibir telemetría.";
  }
}

window.addEventListener("resize", drawTrend);
update();
window.setInterval(update, 1000);