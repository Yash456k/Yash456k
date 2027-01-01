import model from "./model.js";
const { blocks, size, colors, mark, stops, reveals, fade = 0.15 } = model;
const canvas = document.querySelector("canvas");
const ctx = canvas.getContext("2d");
const toggle = document.querySelector("#play");
const buttons = [...document.querySelectorAll("button[data-view]")];
const reduce = matchMedia("(prefers-reduced-motion: reduce)");
const duration = stops.at(-1)[0];
const center = (size - 1) / 2;
const cells = blocks.map((value) => [
  (value % size) - center,
  (Math.floor(value / size) % size) - center,
  Math.floor(value / (size * size)) - center,
  value === mark,
]);

// The diagrams are orthographic shadows of the exact same cells.
const shadows = colors.map((_, i) =>
  cells.map(([x, y, z, m]) => [i === 1 ? z : x, i === 2 ? -z : y, m]),
);
const views = [[0, 0], [90, 0], [0, 90], stops[reveals[0][0]].slice(1)];
const clamp = (v, limit = 1) => Math.max(0, Math.min(limit, v));
const ease = (t) => t * t * (3 - 2 * t);
const rad = Math.PI / 180;
let yaw = 0,
  pitch = 0,
  playing = false,
  frame,
  drag,
  phase = 0,
  last;
let guideState = null;

function face(x, y, h, v, n, dir, color) {
  const left = x + (dir * n[0] - h[0] - v[0]) / 2,
    top = y + (dir * n[1] - h[1] - v[1]) / 2;
  ctx.beginPath();
  ctx.moveTo(left, top);
  ctx.lineTo(left + h[0], top + h[1]);
  ctx.lineTo(left + h[0] + v[0], top + h[1] + v[1]);
  ctx.lineTo(left + v[0], top + v[1]);
  ctx.closePath();
  ctx.lineWidth = 0.48;
  ctx.fillStyle = ctx.strokeStyle = color;
  ctx.fill();
  ctx.stroke();
}

function guide(index, hx, hy, cx, cy, unit, zoom) {
  let mx, my;
  ctx.fillStyle = colors[index];
  for (const [x, y, m] of shadows[index]) {
    const a = cx + x * unit,
      b = cy + y * unit;
    ctx.fillRect(a - unit / 2, b - unit / 2, unit + 0.25, unit + 0.25);
    if (m) {
      mx = a;
      my = b;
    }
  }
  const gap = Math.max(4, unit * 1.2);
  ctx.fillStyle = "#020305";
  ctx.fillRect(mx - gap, my - gap, gap * 2, gap * 2);
  const dist = Math.hypot(hx - mx, hy - my),
    dx = (hx - mx) / dist,
    dy = (hy - my) / dist;
  ctx.beginPath();
  ctx.moveTo(mx, my);
  ctx.lineTo(hx - 11 * zoom * dx, hy - 11 * zoom * dy);
  ctx.strokeStyle = "#020305";
  ctx.lineWidth = 3;
  ctx.stroke();
  ctx.setLineDash([2, 3]);
  ctx.lineWidth = 1.2;
  ctx.strokeStyle = "#fff";
  ctx.stroke();
  ctx.setLineDash([]);
  ctx.fillStyle = "#fff";
  ctx.fillRect(mx - gap * 0.6, my - gap * 0.6, gap * 1.2, gap * 1.2);
}

function draw(a, b, guides = null) {
  yaw = clamp(a, 90);
  pitch = clamp(b, 90);
  guideState = guides;
  buttons.forEach((button, i) => {
    const on = views[i][0] === yaw && views[i][1] === pitch;
    if (button.getAttribute("aria-pressed") !== String(on))
      button.setAttribute("aria-pressed", String(on));
  });
  const w = canvas.clientWidth,
    h = canvas.clientHeight,
    r = Math.min(devicePixelRatio || 1, 2);
  if (!w || !h) return;
  if (
    canvas.width !== Math.round(w * r) ||
    canvas.height !== Math.round(h * r)
  ) {
    canvas.width = Math.round(w * r);
    canvas.height = Math.round(h * r);
  }
  ctx.setTransform(r, 0, 0, r, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const narrow = w <= 620,
    room = narrow ? Math.min(h * 0.71, w - 16) : Math.min(h - 8, w * 0.5);
  // Reserve space below the sculpture for projections on small screens.
  // Move the center continuously with the angle instead of jumping on reveal.
  const space = narrow ? manualGuides()[2] : 0;
  const halfHeight = h / 2 - space * ((h - room) / 2 - 6);
  const zoom = room / 306;
  ctx.translate(w / 2, halfHeight);
  const s = Math.sin(yaw * rad),
    c = Math.cos(yaw * rad),
    u = Math.sin(pitch * rad),
    v = Math.cos(pitch * rad);
  const k = zoom * 10 * Math.min(1, 1.04 / Math.max(c + s, v + u * (s + c)));
  const X = [c * k, u * s * k],
    Y = [0, v * k],
    Z = [s * k, -u * c * k];
  let hx, hy;
  // Yaw and pitch stay in one octant, so the model's back-to-front order
  // and the three visible faces of each block stay valid for the whole turn.
  for (const [x, y, z, m] of cells) {
    const dx = x * X[0] + z * Z[0],
      dy = x * X[1] + y * Y[1] + z * Z[1];
    if (m) {
      hx = dx;
      hy = dy;
      ctx.shadowColor = "white";
      ctx.shadowBlur = 8 * zoom * r;
    }
    if (c * v > 0.001) face(dx, dy, X, Y, Z, -1, m ? "#fff" : colors[0]);
    if (s * v > 0.001) face(dx, dy, Z, Y, X, 1, m ? "#edf1ff" : colors[1]);
    if (u > 0.001) face(dx, dy, X, Z, Y, -1, m ? "#fff" : colors[2]);
    if (m) ctx.shadowBlur = 0;
  }
  const [left, right, alpha] = guides ?? manualGuides();
  if (alpha <= 0) return;
  ctx.globalAlpha = alpha;
  const unit = narrow ? Math.min(3.2, (h - room - 34) / size) : 3.75 * zoom;
  const gap = narrow
    ? w * 0.24
    : Math.min(w / 2 - (size * unit) / 2 - 12, zoom * 226);
  const y = narrow ? h - halfHeight - (h - room) / 2 - 2 : 0;
  guide(left, hx, hy, -gap, y, unit, zoom);
  guide(right, hx, hy, gap, y, unit, zoom);
  ctx.beginPath();
  ctx.arc(hx, hy, 11 * zoom, 0, 2 * Math.PI);
  ctx.strokeStyle = "#fff";
  ctx.stroke();
  ctx.globalAlpha = 1;
}

function manualGuides() {
  const nearest = views
    .slice(0, 3)
    .map(([a, b], i) => ({ i, d: Math.hypot(yaw - a, pitch - b) }))
    .sort((a, b) => a.d - b.d);
  const [left, right] = nearest
    .slice(0, 2)
    .map((p) => p.i)
    .sort((a, b) => a - b);
  return [left, right, clamp((nearest[0].d - 10) / 20)];
}

function pause() {
  cancelAnimationFrame(frame);
  playing = false;
  toggle.textContent = "Play";
}

function moveTo(a, b, done) {
  pause();
  phase = null;
  const x = yaw,
    y = pitch,
    start = performance.now();
  if (reduce.matches) {
    draw(a, b);
    done?.();
    return;
  }
  function tick(now) {
    const t = ease(clamp((now - start) / 820));
    draw(x + (a - x) * t, y + (b - y) * t);
    if (t < 1) frame = requestAnimationFrame(tick);
    else done?.();
  }
  frame = requestAnimationFrame(tick);
}

function play() {
  playing = true;
  toggle.textContent = "Pause";
  last = performance.now() - phase * 1000;
  let previous = -1;
  function tick(now) {
    phase = (Math.max(0, now - last) / 1000) % duration;
    const i = stops.findIndex(([time]) => time > phase);
    const [t0, a0, b0] = stops[i - 1],
      [t1, a1, b1] = stops[i];
    const t = ease((phase - t0) / (t1 - t0));
    const pair = reveals.find(([stop]) => stop === i - 1);
    const alpha = pair ? clamp(Math.min(phase - t0, t1 - phase) / fade) : 0;
    // Skip re-drawing the static holds.
    if (
      i !== previous ||
      a0 !== a1 ||
      b0 !== b1 ||
      (pair && alpha !== guideState?.[2])
    ) {
      draw(a0 + (a1 - a0) * t, b0 + (b1 - b0) * t, [
        pair?.[1] ?? 0,
        pair?.[2] ?? 1,
        alpha,
      ]);
    }
    previous = i;
    frame = requestAnimationFrame(tick);
  }
  frame = requestAnimationFrame(tick);
}

toggle.onclick = () => {
  if (playing) pause();
  else if (phase === null)
    moveTo(0, 0, () => {
      phase = 0;
      play();
    });
  else play();
};
buttons.forEach((button, i) => (button.onclick = () => moveTo(...views[i])));
canvas.onpointerdown = (e) => {
  if (drag || e.button !== 0) return;
  pause();
  phase = null;
  canvas.setPointerCapture(e.pointerId);
  drag = [e.clientX, e.clientY, yaw, pitch, e.pointerId];
};
canvas.onpointermove = (e) => {
  if (!drag || drag[4] !== e.pointerId) return;
  const d = 150 / Math.min(520, canvas.clientWidth);
  draw(
    drag[2] - (e.clientX - drag[0]) * d,
    drag[3] + (e.clientY - drag[1]) * d,
  );
};
canvas.onlostpointercapture = (e) => {
  if (!drag || drag[4] !== e.pointerId) return;
  drag = null;
  const snap = (v) => (v < 7 ? 0 : v > 83 ? 90 : v);
  if (pitch > 82) moveTo(0, 90);
  else if (snap(yaw) !== yaw || snap(pitch) !== pitch)
    moveTo(snap(yaw), snap(pitch));
};
canvas.onkeydown = (e) => {
  if (!e.key.startsWith("Arrow")) return;
  e.preventDefault();
  pause();
  phase = null;
  draw(
    yaw + (e.key === "ArrowRight" ? 10 : e.key === "ArrowLeft" ? -10 : 0),
    pitch + (e.key === "ArrowUp" ? 10 : e.key === "ArrowDown" ? -10 : 0),
  );
};
reduce.addEventListener("change", () => {
  if (reduce.matches) pause();
});
new ResizeObserver(() => draw(yaw, pitch, guideState)).observe(canvas);
canvas.hidden = false;
document.querySelector("nav").hidden = false;
draw(0, 0);
if (!reduce.matches) play();
