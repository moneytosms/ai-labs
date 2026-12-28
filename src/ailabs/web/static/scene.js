// The scene player. Draws "Scenes" (see Spec.md) as hand-drawn SVG that plays step by step.
import rough from "./vendor/rough.esm.js";

const SVG = "http://www.w3.org/2000/svg";
const FONT = "17px Excalifont";
const LINE = 22;
const EDGE_LINE = 20;
const MARGIN = 8;
const DRAW_MS = 700;
const FLOW_MS = 1100;

addStylesheet();
const generator = rough.generator();
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
const fontReady = document.fonts.load(FONT).catch(() => {});
const measurer = document.createElement("canvas").getContext("2d");

// --- drawing -----------------------------------------------------------------

function addStylesheet() {
  const url = new URL("./scene.css", import.meta.url);
  const linked = [...document.querySelectorAll("link[rel=stylesheet]")].some(
    (l) => new URL(l.href).pathname === url.pathname,
  );
  if (linked) return;
  const link = document.createElement("link");
  link.rel = "stylesheet";
  link.href = url;
  document.head.append(link);
}

function el(tag, attrs = {}, parent) {
  const node = document.createElementNS(SVG, tag);
  for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
  parent?.append(node);
  return node;
}

function html(tag, attrs = {}, parent) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
  parent?.append(node);
  return node;
}

function hash(text) {
  let h = 0;
  for (const c of text) h = (h * 31 + c.charCodeAt(0)) | 0;
  return (Math.abs(h) % 100000) + 1; // rough.js treats seed 0 as "random"
}

// Adds one rough.js drawable to a group. Each pen stroke becomes its own path,
// so strokes can draw themselves one after another.
function ink(group, drawable, className = "sk-stroke") {
  for (const info of generator.toPaths(drawable)) {
    if (info.stroke === "none") {
      el("path", { d: info.d, class: "sk-fill" }, group);
    } else {
      for (const d of info.d.split(/(?=M)/)) {
        if (d.trim()) el("path", { d, class: className }, group);
      }
    }
  }
}

const pen = (seed, extra = {}) => ({
  seed,
  roughness: 1,
  bowing: 1,
  stroke: "#000", // real colors come from CSS
  preserveVertices: true,
  ...extra,
});

function ellipsePath(cx, cy, rx, ry) {
  return `M${cx - rx} ${cy}A${rx} ${ry} 0 0 1 ${cx + rx} ${cy}A${rx} ${ry} 0 0 1 ${cx - rx} ${cy}`;
}

const rim = (h) => Math.min(h * 0.12, 10);

/** Draws one hand-drawn shape into `svg` and returns its <g>. */
export function sketch(svg, { shape, x, y, w, h, color = "ink", seed = 1, fill = false }) {
  const g = el("g", { class: `sk sk-${color}` }, svg);
  if (shape === "text") return g;
  if (shape === "note") g.classList.add("sk-note");
  if (typeof fill === "string") g.classList.add(`sk-fill-${fill}`);
  else if (fill) g.classList.add("sk-tinted");

  // Every shape gets a solid backing so the grid and edges never show through.
  const solid = { fill: "#000", fillStyle: "solid", stroke: "none", roughness: 0.6 };
  const back = (draw) => ink(g, draw(pen(seed, solid)));
  const line = (draw) => ink(g, draw(pen(seed + 1)));
  const both = (draw) => {
    back(draw);
    line(draw);
  };

  if (shape === "box") {
    both((o) => generator.rectangle(x, y, w, h, o));
  } else if (shape === "ellipse") {
    both((o) => generator.ellipse(x + w / 2, y + h / 2, w, h, { ...o, preserveVertices: false }));
  } else if (shape === "diamond") {
    const points = [[x + w / 2, y], [x + w, y + h / 2], [x + w / 2, y + h], [x, y + h / 2]];
    both((o) => generator.polygon(points, o));
  } else if (shape === "cylinder") {
    const r = rim(h);
    const [rx, cx] = [w / 2, x + w / 2];
    const sides =
      `M${x} ${y + r}L${x} ${y + h - r}A${rx} ${r} 0 0 0 ${x + w} ${y + h - r}L${x + w} ${y + r}`;
    const body = `${sides}A${rx} ${r} 0 0 0 ${x} ${y + r}Z`;
    back((o) => generator.path(body, o));
    back((o) => generator.path(ellipsePath(cx, y + r, rx, r), o));
    line((o) => generator.path(ellipsePath(cx, y + r, rx, r), o));
    line((o) => generator.path(sides, o));
  } else if (shape === "note") {
    const fold = Math.min(w, h, 64) * 0.22;
    const paper = [[x, y], [x + w, y], [x + w, y + h - fold], [x + w - fold, y + h], [x, y + h]];
    both((o) => generator.polygon(paper, o));
    line((o) =>
      generator.linearPath(
        [[x + w, y + h - fold], [x + w - fold, y + h - fold], [x + w - fold, y + h]],
        o,
      ),
    );
  }
  return g;
}

// --- geometry ----------------------------------------------------------------

const centre = (n) => [n.x + n.w / 2, n.y + n.h / 2];
const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];

// The same quadratic curve as edge_points() in scenes.py.
function curveOf(edge, nodes) {
  const [x1, y1] = centre(nodes[edge.from]);
  const [x2, y2] = centre(nodes[edge.to]);
  const length = Math.hypot(x2 - x1, y2 - y1) || 1;
  const bend = edge.bend ?? 0;
  const control = [
    (x1 + x2) / 2 + (bend * (y2 - y1)) / length,
    (y1 + y2) / 2 - (bend * (x2 - x1)) / length,
  ];
  return [[x1, y1], control, [x2, y2]];
}

// Point at t; with a second argument, the control point of the piece from t to u.
function blossom([a, b, c], t, u = t) {
  return lerp(lerp(a, b, t), lerp(b, c, t), u);
}

const piece = (curve, t, u) => [blossom(curve, t), blossom(curve, t, u), blossom(curve, u)];
const quad = ([a, b, c]) => `M${a}Q${b} ${c}`;

function insideShape(n, [x, y], gap) {
  const [cx, cy] = centre(n);
  const dx = Math.abs(x - cx) / (n.w / 2 + gap);
  const dy = Math.abs(y - cy) / (n.h / 2 + gap);
  if (n.shape === "ellipse") return dx * dx + dy * dy < 1;
  if (n.shape === "diamond") return dx + dy < 1;
  return dx < 1 && dy < 1;
}

// First t, walking from `start` towards the other end, that is outside the node.
function leave(curve, node, start) {
  const at = (s) => Math.abs(start - s);
  for (let i = 1; i <= 200; i++) {
    if (insideShape(node, blossom(curve, at(i / 200)), 5)) continue;
    let [low, high] = [(i - 1) / 200, i / 200];
    for (let k = 0; k < 12; k++) {
      const mid = (low + high) / 2;
      if (insideShape(node, blossom(curve, at(mid)), 5)) low = mid;
      else high = mid;
    }
    return at(high);
  }
  return start;
}

function clip(edge, nodes) {
  const curve = curveOf(edge, nodes);
  const t = leave(curve, nodes[edge.from], 0);
  const u = leave(curve, nodes[edge.to], 1);
  return t < u ? piece(curve, t, u) : curve;
}

// --- labels ------------------------------------------------------------------

function textWidth(line) {
  measurer.font = FONT;
  return measurer.measureText(line).width;
}

function writeText(text, value, x, y, lineHeight, room = Infinity) {
  const lines = value.split("\n");
  text.replaceChildren();
  lines.forEach((line, i) => {
    const span = el("tspan", { x, y: y + (i - (lines.length - 1) / 2) * lineHeight }, text);
    span.textContent = line;
    if (textWidth(line) > room) {
      span.setAttribute("textLength", room);
      span.setAttribute("lengthAdjust", "spacingAndGlyphs");
    }
  });
}

const overlap = (a, b) =>
  Math.max(0, Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x)) *
  Math.max(0, Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y));

// Finds a spot near the middle of the edge that covers no node and no other label.
function placeLabel(label, curve, scene, placed, others) {
  const own = Array.from({ length: 41 }, (_, k) => blossom(curve, k / 40));
  const lines = label.split("\n");
  const w = Math.max(...lines.map(textWidth)) + 10;
  const h = lines.length * EDGE_LINE + 2;
  let best = null;
  for (let step = 0; step <= 14; step++) {
    const t = 0.5 + (step % 2 ? 1 : -1) * Math.ceil(step / 2) * 0.05;
    const [px, py] = blossom(curve, t);
    const [ax, ay] = blossom(curve, t - 0.01);
    const [bx, by] = blossom(curve, t + 0.01);
    const length = Math.hypot(bx - ax, by - ay) || 1;
    const [nx, ny] = [-(by - ay) / length, (bx - ax) / length];
    for (let offset = -320; offset <= 320; offset += 4) {
      const box = { x: px + nx * offset - w / 2, y: py + ny * offset - h / 2, w, h };
      const blocked = [...scene.nodes, ...placed].reduce((sum, other) => {
        const grown = { x: other.x - 2, y: other.y - 2, w: other.w + 4, h: other.h + 4 };
        return sum + overlap(box, grown);
      }, 0);
      const outside = w * h - overlap(box, { x: 0, y: 0, w: scene.width, h: scene.height });
      const inBox = ([x, y]) => x > box.x && x < box.x + w && y > box.y && y < box.y + h;
      const crossed = others.filter(inBox).length;
      // Sitting on its own edge is fine, hiding most of it is not.
      const hidden = Math.max(0, own.filter(inBox).length - 20);
      const cost =
        blocked * 1e6 +
        (outside > 1 ? 1e4 : 0) +
        crossed * 12 +
        hidden * 12 +
        Math.abs(offset) +
        Math.abs(t - 0.5) * 80;
      if (!best || cost < best.cost) best = { ...box, cost };
    }
  }
  return best;
}

// --- building one scene ------------------------------------------------------

// A zigzag of marker across the inside of a shape.
function scribble(parent, node, seed) {
  const [cx, cy] = centre(node);
  const points = [];
  const rows = Math.max(2, Math.round(node.h / 16));
  for (let i = 0; i <= rows; i++) {
    const y = node.y + 9 + ((node.h - 18) * i) / rows;
    const off = Math.abs(y - cy) / (node.h / 2);
    let reach = 1;
    if (node.shape === "ellipse") reach = Math.sqrt(1 - off * off);
    if (node.shape === "diamond") reach = 1 - off;
    const half = Math.max(4, (node.w / 2) * reach - 9);
    points.push([cx + (i % 2 ? half : -half), y]);
  }
  const g = el("g", { class: "sk-marker" }, parent);
  ink(g, generator.linearPath(points, pen(seed, { disableMultiStroke: true, roughness: 1.6 })));
  return g;
}

function buildNode(layer, node) {
  const color = node.color ?? "ink";
  const seed = hash(node.id);
  const g = sketch(layer, { ...node, color, seed });
  g.classList.add("sk-node");
  g.dataset.id = node.id;

  // The marker goes above the backing and below the outline and the words.
  const marker = scribble(g, node, seed + 2);
  g.insertBefore(marker, g.querySelector(":scope > .sk-stroke"));

  const underline = el("g", { class: "sk-changed" }, g);
  const text = el("text", { class: node.shape === "text" ? "sk-label sk-colored" : "sk-label" }, g);
  const [x, cy] = centre(node);
  const y = node.shape === "cylinder" ? cy + rim(node.h) / 2 : cy;
  const room = node.w * ({ diamond: 0.7, ellipse: 0.85 }[node.shape] ?? 1) - 8;

  return {
    g,
    marker,
    text,
    underline,
    setLabel(value) {
      writeText(text, value, x, y, LINE, room);
      const lines = value.split("\n");
      const half = Math.min(room, textWidth(lines.at(-1))) / 2;
      const under = y + ((lines.length - 1) / 2) * LINE + 13;
      underline.replaceChildren();
      ink(underline, generator.line(x - half, under, x + half, under, pen(seed + 3)));
    },
  };
}

function buildEdge(layer, labelLayer, edge, curve, scene) {
  const seed = hash(edge.id);
  const g = el("g", { class: "sk sk-ink sk-edge" }, layer);
  g.dataset.id = edge.id;

  const marker = el("g", { class: "sk-marker" }, g);
  const soft = { disableMultiStroke: true, roughness: 0.6 };
  ink(marker, generator.path(quad(curve), pen(seed + 2, soft)));

  const stroke = el("g", {}, g);
  if (edge.dashed) {
    const points = Array.from({ length: 21 }, (_, i) => blossom(curve, i / 20));
    const length = points.slice(1).reduce((sum, p, i) => {
      return sum + Math.hypot(p[0] - points[i][0], p[1] - points[i][1]);
    }, 0);
    const dashes = Math.max(2, Math.round(length / 17));
    for (let i = 0; i < dashes; i++) {
      const dash = piece(curve, i / dashes, (i + (i === dashes - 1 ? 1 : 0.6)) / dashes);
      ink(stroke, generator.path(quad(dash), pen(seed + i, soft)));
    }
  } else {
    ink(stroke, generator.path(quad(curve), pen(seed, { roughness: 0.7 })));
  }

  const [, control, end] = curve;
  const angle = Math.atan2(end[1] - control[1], end[0] - control[0]);
  const barb = (turn) => [end[0] - 13 * Math.cos(angle + turn), end[1] - 13 * Math.sin(angle + turn)];
  ink(stroke, generator.linearPath([barb(0.45), end, barb(-0.45)], pen(seed + 1)));

  const dot = el("circle", { class: "sk-dot", r: 6 }, g);
  const rest = blossom(curve, 0.84);
  dot.setAttribute("cx", rest[0]);
  dot.setAttribute("cy", rest[1]);

  const label = el("g", { class: "sk sk-ink sk-edge-label" }, labelLayer);
  return { g, marker, stroke, dot, label, curve, rest };
}

// --- animation ---------------------------------------------------------------

function drawOn(group, running, delay = 0) {
  const strokes = [...group.querySelectorAll(".sk-stroke")];
  const lengths = strokes.map((p) => p.getTotalLength());
  const total = lengths.reduce((a, b) => a + b, 0) || 1;
  let at = delay;
  strokes.forEach((path, i) => {
    const length = lengths[i];
    const duration = (DRAW_MS * length) / total;
    const strokeDasharray = `${length} ${length + 20}`;
    running.push(
      path.animate(
        [
          { strokeDasharray, strokeDashoffset: length + 10, opacity: 0 },
          { opacity: 1, offset: 0.02 },
          { strokeDasharray, strokeDashoffset: 0, opacity: 1 },
        ],
        { duration: Math.max(duration, 1), delay: at, fill: "backwards" },
      ),
    );
    at += duration;
  });
  for (const part of group.querySelectorAll(".sk-fill, .sk-label, text")) {
    fadeIn(part, running, delay + DRAW_MS * 0.5);
  }
}

function fadeIn(node, running, delay = 0) {
  running.push(
    node.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 350, delay, fill: "backwards" }),
  );
}

function travel(edge, running, delay) {
  const [cx, cy] = edge.rest;
  const frames = Array.from({ length: 31 }, (_, i) => {
    const [x, y] = blossom(edge.curve, i / 30);
    return { transform: `translate(${x - cx}px, ${y - cy}px)` };
  });
  // Two trips, then it comes to rest near the arrowhead.
  frames.push({ transform: "translate(0px, 0px)" });
  running.push(
    edge.dot.animate(frames, { duration: FLOW_MS, delay, iterations: 2, fill: "backwards" }),
  );
}

// --- the player --------------------------------------------------------------

/** Replaces the contents of `element` with a playable drawing of `scene`. */
export async function mountScene(element, scene) {
  await fontReady;
  const steps = scene.steps;
  const nodes = Object.fromEntries(scene.nodes.map((n) => [n.id, n]));
  const edges = scene.edges ?? [];
  const shownAt = {};
  steps.forEach((step, i) => {
    for (const id of step.show ?? []) shownAt[id] ??= i;
  });

  const player = html("div", { class: "scene-player" });
  const stage = html("div", { class: "scene-stage" }, player);
  const svg = el("svg", { role: "img" }, stage);
  svg.setAttribute("aria-label", scene.title);
  const edgeLayer = el("g", {}, svg);
  const nodeLayer = el("g", {}, svg);
  const labelLayer = el("g", {}, svg);

  const nodeViews = Object.fromEntries(scene.nodes.map((n) => [n.id, buildNode(nodeLayer, n)]));
  const curves = edges.map((e) => clip(e, nodes));
  const edgeViews = Object.fromEntries(
    edges.map((e, i) => [e.id, buildEdge(edgeLayer, labelLayer, e, curves[i], scene)]),
  );

  const placed = [];
  const area = { left: 0, top: 0, right: scene.width, bottom: scene.height };
  edges.forEach((edge, i) => {
    if (!edge.label) return;
    // Keep off other edges and off this edge's arrowhead.
    const others = curves.flatMap((curve, j) =>
      Array.from({ length: 41 }, (_, k) => (j === i && k < 36 ? null : blossom(curve, k / 40))),
    );
    const box = placeLabel(edge.label, curves[i], scene, placed, others.filter(Boolean));
    placed.push(box);
    const group = edgeViews[edge.id].label;
    el("rect", { x: box.x, y: box.y, width: box.w, height: box.h, rx: 5 }, group);
    const text = el("text", {}, group);
    writeText(text, edge.label, box.x + box.w / 2, box.y + box.h / 2, EDGE_LINE);
    area.left = Math.min(area.left, box.x);
    area.top = Math.min(area.top, box.y);
    area.right = Math.max(area.right, box.x + box.w);
    area.bottom = Math.max(area.bottom, box.y + box.h);
  });
  const width = area.right - area.left + MARGIN * 2;
  const height = area.bottom - area.top + MARGIN * 2;
  svg.setAttribute("viewBox", `${area.left - MARGIN} ${area.top - MARGIN} ${width} ${height}`);
  svg.style.setProperty("--w", width);

  // All captions share one grid cell, so the controls never jump.
  const captions = html("div", { class: "scene-captions" }, player);
  const caption = html("p", { class: "scene-caption", "aria-live": "polite" }, captions);
  for (const step of steps) {
    html("p", { class: "scene-ghost", "aria-hidden": "true" }, captions).textContent = step.say;
  }

  const controls = html("div", { class: "scene-controls" }, player);
  const button = (name, parent, onClick) => {
    const b = html("button", { type: "button", class: name }, parent);
    b.addEventListener("click", onClick);
    return b;
  };
  const back = button("scene-back", controls, () => goTo(current - 1));
  const play = button("scene-play", controls, () => (auto ? stop() : start()));
  const next = button("scene-next", controls, () => goTo(current + 1));
  back.textContent = "Back";
  next.textContent = "Next";
  const dotBar = html("div", { class: "scene-dots" }, controls);
  const dots = steps.map((_, i) => {
    const dot = button("scene-dot", dotBar, () => goTo(i));
    dot.setAttribute("aria-label", `Step ${i + 1} of ${steps.length}`);
    return dot;
  });

  let current = 0;
  let auto = false; // autoplay is wanted
  let visible = false;
  let autoStarted = false;
  let timer = null;
  let running = [];

  const labelAt = (node, i) =>
    steps.slice(0, i + 1).reduce((text, step) => step.label?.[node.id] ?? text, node.label);

  function settle() {
    for (const animation of running) animation.cancel();
    running = [];
  }

  // The picture depends only on `i`. Animation is decoration on top of it.
  function render(i, animate) {
    settle();
    current = i;
    const step = steps[i];
    const moving = animate && !reducedMotion.matches;
    const isNew = (id) => shownAt[id] === i;
    const present = (id) => !(shownAt[id] > i);
    const marked = (id) => step.highlight?.includes(id) ?? false;

    for (const node of scene.nodes) {
      const view = nodeViews[node.id];
      const text = labelAt(node, i);
      const changed = i > 0 && text !== labelAt(node, i - 1);
      view.setLabel(text);
      view.g.classList.toggle("sk-off", !present(node.id));
      view.marker.classList.toggle("sk-off", !marked(node.id));
      view.underline.classList.toggle("sk-off", !changed);
      if (!moving) continue;
      if (isNew(node.id)) drawOn(view.g, running);
      else {
        if (marked(node.id)) drawOn(view.marker, running);
        if (changed) {
          fadeIn(view.text, running, 150);
          drawOn(view.underline, running, 400);
        }
      }
    }

    for (const edge of edges) {
      const view = edgeViews[edge.id];
      const flowing = step.flow?.includes(edge.id) ?? false;
      view.g.classList.toggle("sk-off", !present(edge.id));
      view.label.classList.toggle("sk-off", !present(edge.id));
      view.marker.classList.toggle("sk-off", !marked(edge.id));
      view.dot.classList.toggle("sk-off", !flowing);
      if (!moving) continue;
      if (isNew(edge.id)) {
        drawOn(view.stroke, running);
        fadeIn(view.label, running, DRAW_MS * 0.6);
      }
      if (marked(edge.id)) drawOn(view.marker, running, isNew(edge.id) ? DRAW_MS : 0);
      if (flowing) travel(view, running, isNew(edge.id) ? DRAW_MS : 0);
    }

    if (caption.textContent !== step.say) caption.textContent = step.say;
    dots.forEach((dot, k) => {
      if (k === i) dot.setAttribute("aria-current", "step");
      else dot.removeAttribute("aria-current");
    });
    back.setAttribute("aria-disabled", i === 0);
    next.setAttribute("aria-disabled", i === steps.length - 1);
    reveal(step, moving);
    showPlayState();
  }

  // On narrow screens the stage scrolls sideways: keep this step's action in view.
  function reveal(step, smooth) {
    if (stage.scrollWidth <= stage.clientWidth) return;
    const ids = [...(step.show ?? []), ...(step.flow ?? []), ...(step.highlight ?? [])];
    const boxes = ids
      .map((id) => (nodeViews[id] ?? edgeViews[id])?.g.getBoundingClientRect())
      .filter(Boolean);
    let left = 0;
    if (boxes.length) {
      const min = Math.min(...boxes.map((b) => b.left));
      const max = Math.max(...boxes.map((b) => b.right));
      const frame = stage.getBoundingClientRect();
      const middle = (min + max) / 2 - frame.left + stage.scrollLeft;
      // When the action is wider than the screen, show where it starts.
      left = Math.min(middle - frame.width / 2, min - frame.left + stage.scrollLeft - 12);
    }
    stage.scrollTo({ left, behavior: smooth ? "smooth" : "instant" });
  }

  function showPlayState() {
    play.textContent = auto ? "Pause" : current === steps.length - 1 ? "Replay" : "Play";
  }

  function clearTimer() {
    clearTimeout(timer);
    timer = null;
  }

  // Long enough to watch the drawing and read the caption.
  function schedule() {
    clearTimer();
    if (!auto || !visible || document.hidden) return;
    if (current === steps.length - 1) {
      auto = false;
      showPlayState();
      return;
    }
    const wait = 1600 + steps[current].say.length * 60;
    timer = setTimeout(() => {
      render(current + 1, true);
      schedule();
    }, wait);
  }

  function start() {
    auto = true;
    autoStarted = true;
    render(current === steps.length - 1 ? 0 : current, true);
    schedule();
  }

  function stop() {
    auto = false;
    autoStarted = true;
    clearTimer();
    settle();
    showPlayState();
  }

  function goTo(i) {
    if (i < 0 || i >= steps.length) return;
    stop();
    render(i, true);
  }

  player.addEventListener("keydown", (event) => {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    goTo(current + move);
  });
  player.tabIndex = 0;
  player.setAttribute("role", "group");
  player.setAttribute("aria-label", scene.title);

  for (const child of element.children) child.hidden = true; // the no-JavaScript captions
  element.append(player);
  render(0, false);

  function visibilityChanged(nowVisible) {
    if (nowVisible === visible) return;
    visible = nowVisible;
    if (!visible) {
      clearTimer();
      settle();
    } else if (auto) {
      render(current, true);
      schedule();
    }
  }

  let onScreen = false;
  new IntersectionObserver(
    ([entry]) => {
      // Half the drawing, or half the window if the drawing is taller than that.
      const enough =
        entry.intersectionRatio >= 0.5 ||
        entry.intersectionRect.height >= window.innerHeight * 0.5;
      if (!entry.isIntersecting) onScreen = false;
      else if (enough) onScreen = true;
      visibilityChanged(onScreen && !document.hidden);
      if (visible && !autoStarted && !reducedMotion.matches) start();
    },
    { threshold: [0, 0.25, 0.5, 0.75, 1] },
  ).observe(stage);
  document.addEventListener("visibilitychange", () => {
    visibilityChanged(onScreen && !document.hidden);
    if (visible && !autoStarted && !reducedMotion.matches) start();
  });
  reducedMotion.addEventListener("change", () => {
    if (reducedMotion.matches) stop();
  });
}

for (const element of document.querySelectorAll("div.scene[data-scene]")) {
  fetch(element.dataset.scene)
    .then((response) => {
      if (!response.ok) throw new Error(`${response.status} ${response.url}`);
      return response.json();
    })
    .then((scene) => mountScene(element, scene))
    .catch((error) => console.error("scene:", error)); // the captions stay readable
}
