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

// Per-icon sketchnote marker palette.
// `base` gives neutral ("ink") nodes a lively main wash; colored nodes keep their own color on
// main paths while `fills` adds 2nd/3rd marker colors by path index (back to front).
const ICON_PALETTE = {
  api: { base: "teal" },
  attacker: { base: "red" },
  bike: { base: "teal", fills: { 5: "orange", 7: "blue" } },
  "bike-stand": { base: "teal", fills: { 3: "orange", 4: "blue", 5: "green" } },
  book: { base: "green" },
  brain: { base: "teal", fills: { 1: "blue", 2: "orange" } },
  brake: { base: "blue", fills: { 0: "orange", 3: "red", 4: "teal", 6: "orange" } },
  "breaker-closed": { base: "green", fills: { 2: "teal", 3: "teal" } },
  "breaker-open": { base: "red", fills: { 2: "orange", 3: "orange" } },
  browser: { base: "teal", fills: { 2: "red", 3: "orange", 4: "green" } },
  bug: { base: "red", fills: { 4: "orange", 6: "ink", 7: "ink" } },
  cable: { base: "teal", fills: { 1: "orange", 3: "blue" } },
  calendar: { base: "blue", fills: { 1: "red", 2: "orange", 3: "orange", 12: "green" } },
  chain: { base: "teal", fills: { 1: "blue", 2: "orange" } },
  "chart-down": { base: "red", fills: { 1: "orange", 2: "red", 3: "red" } },
  "chart-up": { base: "green", fills: { 1: "blue", 2: "teal", 3: "green" } },
  chat: { base: "teal", fills: { 2: "orange", 3: "blue", 4: "green" } },
  checklist: { base: "green", fills: { 0: "teal", 1: "orange" } },
  clerk: {
    base: "blue",
    fills: { 2: "ink", 3: "ink", 6: "red", 7: "teal", 8: "orange", 9: "orange", 10: "red" },
  },
  clock: { base: "blue", fills: { 0: "blue", 3: "orange" } },
  coins: { base: "orange", fills: { 6: "green" } },
  cross: { base: "red" },
  crowd: {
    base: "blue",
    fills: { 0: "teal", 2: "ink", 3: "ink", 4: "orange", 6: "ink", 7: "ink", 8: "blue", 10: "ink", 11: "ink" },
  },
  customer: { base: "blue", fills: { 2: "ink", 3: "ink", 6: "orange" } },
  database: { base: "teal", fills: { 1: "blue" } },
  dice: {
    base: "orange",
    fills: { 0: "paper", 1: "red", 2: "red", 3: "red", 4: "teal", 5: "blue", 6: "blue" },
  },
  envelope: { base: "blue" },
  fire: { base: "red", fills: { 1: "orange" } },
  flag: { base: "green", fills: { 0: "ink", 2: "orange" } },
  funnel: { base: "teal", fills: { 1: "blue" } },
  gate: { base: "orange", fills: { 1: "blue", 2: "orange", 4: "red" } },
  gear: { base: "blue", fills: { 1: "paper" } },
  hourglass: { base: "orange", fills: { 1: "orange", 2: "teal", 3: "blue", 4: "blue" } },
  inbox: { base: "blue", fills: { 2: "teal" } },
  key: { base: "orange", fills: { 1: "red" } },
  laptop: { base: "blue", fills: { 2: "teal" } },
  lock: { base: "orange", fills: { 2: "ink" } },
  "loop-arrow": { base: "green" },
  magnifier: { base: "teal", fills: { 0: "orange", 1: "blue" } },
  manager: {
    base: "blue",
    fills: { 2: "ink", 3: "ink", 5: "red", 6: "teal", 7: "orange" },
  },
  mechanic: {
    base: "teal",
    fills: { 1: "blue", 3: "ink", 4: "ink", 6: "ink", 7: "ink", 9: "orange", 10: "blue" },
  },
  package: { base: "orange", fills: { 2: "teal" } },
  page: { base: "blue", fills: { 1: "orange" } },
  "pages-stack": { base: "blue", fills: { 3: "orange" } },
  phone: { base: "blue", fills: { 3: "orange" } },
  "price-tag": { base: "teal", fills: { 1: "paper" } },
  prompt: { base: "blue" },
  queue: {
    base: "orange",
    fills: { 0: "blue", 2: "teal", 4: "orange", 6: "ink", 7: "ink", 8: "ink", 9: "ink", 10: "ink", 11: "ink" },
  },
  receipt: { base: "teal" },
  robot: {
    base: "teal",
    fills: { 1: "orange", 2: "orange", 3: "orange", 5: "blue", 6: "blue", 8: "blue" },
  },
  rocket: { base: "blue", fills: { 0: "red", 1: "red", 3: "teal", 4: "orange" } },
  ruler: { base: "teal" },
  scale: { base: "blue", fills: { 1: "teal", 2: "orange", 4: "orange", 5: "teal" } },
  server: { base: "teal", fills: { 2: "green", 3: "orange", 4: "red" } },
  "server-rack": {
    base: "teal",
    fills: { 1: "blue", 2: "teal", 3: "blue", 4: "green", 5: "orange", 6: "green", 7: "red", 8: "green", 9: "orange" },
  },
  shield: { base: "green" },
  shop: { base: "teal", fills: { 0: "blue", 1: "orange" } },
  speech: { base: "blue" },
  spreadsheet: { base: "green", fills: { 1: "green", 2: "teal" } },
  stamp: { base: "red", fills: { 0: "orange", 2: "ink" } },
  stopwatch: { base: "green", fills: { 0: "orange", 4: "red" } },
  target: { base: "green", fills: { 0: "teal", 2: "red", 4: "orange" } },
  tick: { base: "green" },
  tokens: { base: "blue", fills: { 0: "blue", 1: "teal", 2: "orange", 3: "green" } },
  "tool-call": { base: "orange", fills: { 2: "blue" } },
  toolbox: { base: "red", fills: { 3: "orange" } },
  vectors: { base: "teal", fills: { 3: "orange", 4: "blue" } },
  wallet: { base: "orange", fills: { 0: "green", 2: "teal", 3: "ink" } },
  warning: { base: "orange", fills: { 1: "ink", 2: "ink" } },
  wheel: { base: "blue", fills: { 3: "teal", 4: "orange" } },
  wrench: { base: "blue" },
  // Lesson icons
  goldfish: { base: "orange", fills: { 0: "red", 1: "red" } },
  scissors: { base: "orange", fills: { 0: "blue", 1: "teal" } },
  "double-booking": { base: "red", fills: { 1: "orange", 3: "blue", 4: "red" } },
  "rose-glasses": { base: "red", fills: { 1: "red", 2: "red" } },
  "pickup-rack": { base: "green", fills: { 0: "teal" } },
  "poisoned-page": { base: "orange", fills: { 3: "red" } },
  broom: { base: "orange", fills: { 1: "orange" } },
  ghost: { base: "blue", fills: { 0: "blue" } },
  mutant: { base: "orange", fills: { 2: "red" } },
  bottleneck: { base: "teal", fills: { 2: "blue" } },
  "lost-letter": { base: "red", fills: { 0: "blue", 1: "orange" } },
};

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

const HATCH = "#f00"; // a stand-in that marks sketched fill strokes
let clips = 0; // clip path ids must be unique on the page

// Adds one rough.js drawable to a group. Each pen stroke becomes its own path,
// so strokes can draw themselves one after another.
function ink(group, drawable, className = "sk-stroke", hatchClass = "sk-hatch") {
  for (const info of generator.toPaths(drawable)) {
    if (info.stroke === "none") {
      el("path", { d: info.d, class: "sk-fill" }, group);
    } else if (info.stroke === HATCH) {
      el("path", { d: info.d, class: hatchClass }, group);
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

// Short strokes along a line or curve, so a dashed thing can still draw itself on.
function dashed(group, at, length, seed) {
  const count = Math.max(2, Math.round(length / 17));
  for (let i = 0; i < count; i++) {
    const [from, to] = [i / count, (i + (i === count - 1 ? 1 : 0.6)) / count];
    const d = at(from, to);
    ink(group, generator.path(d, pen(seed + i, { disableMultiStroke: true, roughness: 0.6 })));
  }
}

// A bumpy ring of curves that just about fills the box.
function cloudPath(x, y, w, h) {
  const bumps = 9;
  const at = (i, reach) => {
    const angle = (i / bumps) * 2 * Math.PI;
    return `${x + w / 2 + (w / 2) * reach * Math.cos(angle)} ${y + h / 2 + (h / 2) * reach * Math.sin(angle)}`;
  };
  let d = `M${at(0, 0.87)}`;
  for (let i = 0; i < bumps; i++) d += `Q${at(i + 0.5, 1.13)} ${at(i + 1, 0.87)}`;
  return `${d}Z`;
}

/** Draws one hand-drawn shape into `svg` and returns its <g>. */
export function sketch(
  svg,
  { shape, x, y, w, h, color = "ink", seed = 1, fill = false, value = 0, head },
) {
  const g = el("g", { class: `sk sk-${color}` }, svg);
  if (shape === "text" || shape === "icon") return g; // icons come from mountIcon()
  if (shape === "meter") g.classList.add("sk-meter");
  if (shape === "note") g.classList.add("sk-note");
  if (shape === "person") g.classList.add("sk-person");
  if (shape === "frame") g.classList.add("sk-frame");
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

  if (shape === "frame") {
    const corners = [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
    corners.forEach((from, i) => {
      const to = corners[(i + 1) % 4];
      const between = (t, u) => `M${lerp(from, to, t)}L${lerp(from, to, u)}`;
      dashed(g, between, Math.hypot(to[0] - from[0], to[1] - from[1]), seed + i * 100);
    });
  } else if (shape === "meter") {
    back((o) => generator.rectangle(x, y, w, h, o));
    if (value > 0) {
      const level = el("g", { class: "sk-level" }, g);
      ink(level, generator.rectangle(x, y, w * value, h, pen(seed + 2, solid)));
    }
    line((o) => generator.rectangle(x, y, w, h, o));
  } else if (shape === "person") {
    const d = head ?? Math.min(34, h * 0.34);
    const [top, turn] = [y + d + 3, Math.min(18, w / 4)];
    const torso =
      `M${x} ${y + h}L${x} ${top + turn}Q${x} ${top} ${x + turn} ${top}L${x + w - turn} ${top}` +
      `Q${x + w} ${top} ${x + w} ${top + turn}L${x + w} ${y + h}Z`;
    both((o) => generator.path(torso, o));
    both((o) => generator.circle(x + w / 2, y + d / 2, d, { ...o, preserveVertices: false }));
  } else if (shape === "cloud") {
    both((o) => generator.path(cloudPath(x, y, w, h), o));
  } else if (shape === "document") {
    const fold = Math.min(w, h, 64) * 0.24;
    const page = [[x, y], [x + w - fold, y], [x + w, y + fold], [x + w, y + h], [x, y + h]];
    both((o) => generator.polygon(page, o));
    const corner = [[x + w - fold, y], [x + w - fold, y + fold], [x + w, y + fold]];
    line((o) => generator.linearPath(corner, o));
  } else if (shape === "box") {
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

function pathBounds(localPoints) {
  let [minX, minY, maxX, maxY] = [Infinity, Infinity, -Infinity, -Infinity];
  for (const [px, py] of localPoints) {
    if (px < minX) minX = px;
    if (py < minY) minY = py;
    if (px > maxX) maxX = px;
    if (py > maxY) maxY = py;
  }
  return { w: maxX - minX, h: maxY - minY, area: (maxX - minX) * (maxY - minY) };
}

function isClosedPath(d) {
  return /Z\s*$/i.test(d.trim());
}

// Draws icon artwork (a 100x100 box) with its top left at x, y. Paths are back to front.
function drawIcon(group, paths, { x, y, size, seed, name, color = "ink" }) {
  const scale = size / 100;
  const art = el("g", { class: "sk-art", transform: `translate(${x} ${y}) scale(${scale})` }, group);
  art.style.setProperty("--pen", 1 / scale); // keeps line widths the same at any size
  const palette = name ? ICON_PALETTE[name] : null;
  const primary = color === "ink" && palette?.base ? palette.base : color;
  const points = [];
  paths.forEach(({ d, fill }, i) => {
    const outline = el("path", { d });
    const length = outline.getTotalLength();
    const localPoints = [];
    for (let at = 0; at <= length + 3; at += 3) {
      const p = outline.getPointAtLength(Math.min(at, length));
      localPoints.push([p.x, p.y]);
      points.push([x + p.x * scale, y + p.y * scale]);
    }
    const closed = isClosedPath(d);
    const bounds = pathBounds(localPoints);
    const options = pen(seed + i, {
      roughness: 0.78,
      maxRandomnessOffset: 1.25 / scale,
      disableMultiStroke: true,
    });

    if (fill) {
      const pathColor = palette?.fills?.[i] ?? primary;
      const small = Math.max(bounds.w, bounds.h) < 24 || bounds.area < 340;
      const hatch = !small && pathColor !== "paper" && (bounds.area >= 950 || i === 0);
      el("path", { d, class: "sk-base" }, art); // hides whatever is behind
      el("path", { d, class: `sk-wash sk-${pathColor}${small ? " sk-accent" : ""}` }, art);
      if (hatch) {
        Object.assign(options, { fill: HATCH, hachureGap: 5.5 / scale, fillWeight: 1.3 / scale });
      }
      ink(art, generator.path(d, options), "sk-stroke", `sk-hatch sk-${pathColor}`);
    } else {
      // Closed unpainted paths (heads, screens, calendar/browser sheets) get a crisp paper backing.
      if (closed && bounds.area > 300) el("path", { d, class: "sk-base" }, art);
      ink(art, generator.path(d, options));
    }
  });
  return { art, outline: hull(points) };
}

/**
 * Puts one illustration into `element`. `paths` is one entry of a resolved scene's "icons".
 * Pass the icon's `name` to get its own marker colours (the second and third pens).
 */
export function mountIcon(element, paths, color = "ink", name = null) {
  const svg = el("svg", { viewBox: "-4 -4 108 108", class: "sk-icon", "aria-hidden": "true" });
  const g = el("g", { class: `sk sk-${color}` }, svg);
  drawIcon(g, paths, {
    x: 0,
    y: 0,
    size: 100,
    seed: hash(paths.map((p) => p.d).join("")),
    color,
    name,
  });
  element.replaceChildren(svg);
  return svg;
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
  if (n.shape === "ellipse" || n.shape === "cloud") return dx * dx + dy * dy < 1;
  if (n.shape === "diamond") return dx + dy < 1;
  return dx < 1 && dy < 1;
}

// The convex outline around some points, in order.
function hull(points) {
  const sorted = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const turn = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const half = (list) => {
    const out = [];
    for (const p of list) {
      while (out.length > 1 && turn(out.at(-2), out.at(-1), p) <= 0) out.pop();
      out.push(p);
    }
    return out.slice(0, -1);
  };
  return [...half(sorted), ...half(sorted.reverse())];
}

const box = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];

// Inside a convex polygon made by hull() or box(), or closer to it than `gap`.
function near(polygon, [x, y], gap) {
  let inside = true;
  let closest = Infinity;
  polygon.forEach(([ax, ay], i) => {
    const [bx, by] = polygon[(i + 1) % polygon.length];
    const [dx, dy] = [bx - ax, by - ay];
    if (dx * (y - ay) - dy * (x - ax) < 0) inside = false;
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy || 1)));
    closest = Math.min(closest, Math.hypot(x - ax - dx * t, y - ay - dy * t));
  });
  return inside || closest < gap;
}

// Where the edge parts from the node at `start` (0 or 1) of the curve. A node with an
// outline (icon, person) is clipped to what is drawn, which can have holes: take the
// last point that touches it. Other shapes: the first point outside.
function leave(curve, node, outline, start) {
  const inside = (s) => {
    const point = blossom(curve, Math.abs(start - s));
    return outline ? outline.some((p) => near(p, point, 5)) : insideShape(node, point, 5);
  };
  let i = outline ? 199 : 1;
  while (i > 0 && i < 200 && inside(i / 200) !== Boolean(outline)) i += outline ? -1 : 1;
  if (i <= 0 || i >= 200) return start;
  let [low, high] = outline ? [i / 200, (i + 1) / 200] : [(i - 1) / 200, i / 200];
  for (let k = 0; k < 12; k++) {
    const mid = (low + high) / 2;
    if (inside(mid)) low = mid;
    else high = mid;
  }
  return Math.abs(start - high);
}

function clip(edge, nodes, views) {
  const curve = curveOf(edge, nodes);
  const t = leave(curve, nodes[edge.from], views[edge.from].outline, 0);
  const u = leave(curve, nodes[edge.to], views[edge.to].outline, 1);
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
      const blocked = placed.reduce((sum, other) => {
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

// A zigzag of marker across the inside of a shape, or a straight swipe for short text.
function scribble(parent, node, seed) {
  const [cx, cy] = centre(node);
  const g = el("g", { class: "sk-marker" }, parent);
  if (node.shape === "text" && node.h <= 60) {
    ink(
      g,
      generator.line(node.x + 8, cy, node.x + node.w - 8, cy, pen(seed, { disableMultiStroke: true, roughness: 0.9 })),
    );
    return g;
  }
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
  ink(g, generator.linearPath(points, pen(seed, { disableMultiStroke: true, roughness: 1.6 })));
  return g;
}

function buildNode(layer, node, scene) {
  const color = node.color ?? "ink";
  const seed = hash(node.id);
  // Room is kept for the longest label the node ever has, so nothing jumps.
  const labels = [node.label, ...(scene.steps ?? []).map((step) => step.label?.[node.id])];
  const rows = Math.max(...labels.filter((l) => l != null).map((l) => l.split("\n").length));
  const head = Math.max(16, Math.min(34, node.h - rows * LINE - 18));
  const g = sketch(layer, { ...node, color, seed, head });
  g.classList.add("sk-node");
  g.dataset.id = node.id;

  let art;
  let drawing; // what an icon or person really covers, apart from the label
  let picture = node; // where the highlight goes
  if (node.shape === "icon") {
    const paths = scene.icons?.[node.icon];
    if (!paths) throw new Error(`no artwork for icon "${node.icon}": resolve the scene first`);
    const size = Math.min(node.w, node.h - (node.label ? rows * LINE + 6 : 0));
    const [x, y] = [node.x + (node.w - size) / 2, node.y];
    const icon = drawIcon(g, paths, { x, y, size, seed, name: node.icon, color });
    art = icon.art;
    drawing = [icon.outline];
    picture = { ...node, x, y, w: size, h: size };
  } else if (node.shape === "person") {
    const [cx, r] = [node.x + node.w / 2, head / 2];
    const circle = Array.from({ length: 24 }, (_, i) => (i / 24) * 2 * Math.PI).map((a) => [
      cx + r * Math.cos(a),
      node.y + r + r * Math.sin(a),
    ]);
    const [top, turn] = [node.y + head + 3, Math.min(18, node.w / 4)];
    const [left, right, bottom] = [node.x, node.x + node.w, node.y + node.h];
    const torso = hull([
      [left, bottom],
      [right, bottom],
      [left, top + turn],
      [right, top + turn],
      [left + turn / 3, top + turn / 3],
      [right - turn / 3, top + turn / 3],
      [left + turn, top],
      [right - turn, top],
    ]);
    drawing = [circle, torso];
    picture = { ...node, y: node.y + head, h: node.h - head };
  }

  // The marker goes above the backing and below the outline and the words.
  let marker;
  if (["frame", "box", "note", "document", "meter"].includes(node.shape)) {
    // Words fill these, so the highlight runs around them instead.
    marker = el("g", { class: "sk-marker" }, g);
    ink(marker, generator.rectangle(node.x, node.y, node.w, node.h, pen(seed + 2)));
  } else {
    marker = scribble(g, picture, seed + 2);
  }
  g.insertBefore(marker, g.querySelector(":scope > .sk-stroke, :scope > .sk-art"));
  if (art) g.append(art);

  // A hole in the highlight where the words are.
  const hole = `words-${++clips}`;
  const cut = el("path", { "clip-rule": "evenodd" }, el("clipPath", { id: hole }, g));
  marker.setAttribute("clip-path", `url(#${hole})`);

  const underline = el("g", { class: "sk-changed" }, g);
  const text = el("text", { class: "sk-label" }, g);
  if (node.shape === "text") text.classList.add("sk-colored");
  if (node.shape === "frame") text.classList.add("sk-colored", "sk-start");

  const [cx, cy] = centre(node);
  const room = node.w * ({ diamond: 0.7, ellipse: 0.85, cloud: 0.8 }[node.shape] ?? 1) - 8;

  // Where the words go, for one label.
  function place(value) {
    const lines = value.split("\n");
    const below = ((lines.length - 1) / 2) * LINE;
    let [x, y] = [cx, cy];
    if (node.shape === "cylinder") y += rim(node.h) / 2;
    if (node.shape === "person") y = node.y + (head + node.h) / 2 + 2;
    if (node.shape === "icon") y = node.y + node.h - (lines.length * LINE) / 2;
    if (node.shape === "frame") [x, y] = [node.x + 12, node.y + 18 + below];
    const width = Math.min(room, Math.max(...lines.map(textWidth)));
    const left = node.shape === "frame" ? x : x - width / 2;
    const top = y - below - LINE / 2;
    return { lines, below, x, y, left, top, width, height: lines.length * LINE };
  }

  // Edges also stop short of the words, whichever label the node has. An icon and its
  // words are one silhouette, so no edge slips in between them.
  const words = labels
    .filter((label) => label)
    .map(place)
    .map((p) => box(p.left, p.top, p.width, p.height));
  let outline = drawing && [...drawing, ...words];
  if (node.shape === "icon") outline = [hull([...drawing, ...words].flat())];

  return {
    g,
    marker,
    text,
    underline,
    outline,
    setLabel(value) {
      const { lines, below, x, y, left: from, top, width: wide, height } = place(value);
      const around = `M${node.x - 20} ${node.y - 20}h${node.w + 40}v${node.h + 40}h${-node.w - 40}Z`;
      const words = value ? `M${from - 4} ${top}h${wide + 8}v${height}h${-wide - 8}Z` : "";
      cut.setAttribute("d", around + words);
      writeText(text, value, x, y, LINE, room);
      const width = Math.min(room, textWidth(lines.at(-1)));
      const left = node.shape === "frame" ? x : x - width / 2;
      const under = y + below + 13;
      underline.replaceChildren();
      ink(underline, generator.line(left, under, left + width, under, pen(seed + 3)));
    },
  };
}

function buildEdge(layer, labelLayer, edge, curve) {
  const seed = hash(edge.id);
  const g = el("g", { class: "sk sk-ink sk-edge" }, layer);
  g.dataset.id = edge.id;

  const marker = el("g", { class: "sk-marker" }, g);
  const soft = { disableMultiStroke: true, roughness: 0.6 };
  ink(marker, generator.path(quad(curve), pen(seed + 2, soft)));

  const stroke = el("g", {}, g);
  const [, control, end] = curve;
  const angle = Math.atan2(end[1] - control[1], end[0] - control[0]);
  const tip = 14;
  const barb = (turn) => [end[0] - tip * Math.cos(angle + turn), end[1] - tip * Math.sin(angle + turn)];
  const back = [end[0] - (tip - 4) * Math.cos(angle), end[1] - (tip - 4) * Math.sin(angle)];
  const shaft = edge.dashed ? curve : [curve[0], curve[1], back];
  if (edge.dashed) {
    const points = Array.from({ length: 21 }, (_, i) => blossom(curve, i / 20));
    const length = points.slice(1).reduce((sum, p, i) => {
      return sum + Math.hypot(p[0] - points[i][0], p[1] - points[i][1]);
    }, 0);
    dashed(stroke, (t, u) => quad(piece(curve, t, u)), length, seed);
  } else {
    ink(stroke, generator.path(quad(shaft), pen(seed, { roughness: 0.7 })));
  }

  // Clear filled hand-drawn arrowhead.
  const arrow = el("g", { class: "sk-arrow" }, stroke);
  const headPoints = [barb(0.46), end, barb(-0.46)];
  const headD = `M${headPoints[0]}L${headPoints[1]}L${headPoints[2]}Z`;
  el("path", { d: headD, class: "sk-arrow-fill" }, arrow);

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
    const { opacity } = getComputedStyle(path); // markers stay translucent while drawing
    running.push(
      path.animate(
        [
          { strokeDasharray, strokeDashoffset: length + 10, opacity: 0 },
          { opacity, offset: 0.02 },
          { strokeDasharray, strokeDashoffset: 0, opacity },
        ],
        { duration: Math.max(duration, 1), delay: at, fill: "backwards" },
      ),
    );
    at += duration;
  });
  for (const part of group.querySelectorAll(".sk-fill, .sk-wash, .sk-base, .sk-hatch, .sk-arrow-fill, text")) {
    fadeIn(part, running, delay + DRAW_MS * 0.5);
  }
}

function fadeIn(node, running, delay = 0) {
  running.push(
    // No end keyframe: it fades up to whatever the stylesheet says.
    node.animate([{ opacity: 0, offset: 0 }], { duration: 350, delay, fill: "backwards" }),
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

function makeExpandButton(onToggle) {
  const b = html("button", { type: "button", class: "scene-expand" });
  b.setAttribute("aria-label", "Expand diagram");
  b.setAttribute("aria-expanded", "false");
  const icon = (cls, paths) => {
    const iconSvg = el(
      "svg",
      {
        class: cls,
        viewBox: "0 0 24 24",
        width: 16,
        height: 16,
        fill: "none",
        stroke: "currentColor",
        "stroke-width": 2,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
        "aria-hidden": "true",
      },
      b,
    );
    for (const d of paths) el("path", { d }, iconSvg);
  };
  icon("icon-expand", ["M15 3h6v6", "M9 21H3v-6", "M21 3l-7 7", "M3 21l7-7"]);
  icon("icon-close", ["M18 6 6 18", "M6 6l12 12"]);
  const text = html("span", {}, b);
  text.textContent = "Expand";
  b.addEventListener("click", onToggle);
  return { button: b, text };
}

function attachFullscreen(element, player, expandBtn, labelNode, onResize) {
  let open = false;
  let lastFocus = null;

  const onKey = (event) => {
    if (event.key === "Escape") {
      event.preventDefault();
      close();
    }
  };

  function close() {
    if (!open) return;
    open = false;
    player.classList.remove("is-fullscreen");
    element.style.minHeight = "";
    expandBtn.setAttribute("aria-expanded", "false");
    expandBtn.setAttribute("aria-label", "Expand diagram");
    labelNode.textContent = "Expand";
    document.removeEventListener("keydown", onKey);
    if (!document.querySelector(".scene-player.is-fullscreen")) {
      document.body.classList.remove("scene-open");
    }
    onResize?.();
    if (lastFocus && lastFocus.isConnected) lastFocus.focus();
    else expandBtn.focus();
  }

  function toggle() {
    if (open) {
      close();
      return;
    }
    lastFocus = document.activeElement;
    element.style.minHeight = `${player.offsetHeight}px`;
    open = true;
    player.classList.add("is-fullscreen");
    document.body.classList.add("scene-open");
    expandBtn.setAttribute("aria-expanded", "true");
    expandBtn.setAttribute("aria-label", "Close expanded diagram");
    labelNode.textContent = "Close";
    document.addEventListener("keydown", onKey);
    onResize?.();
    expandBtn.focus();
  }

  return toggle;
}

// --- the player --------------------------------------------------------------

/** Replaces the contents of `element` with a drawing of `scene`, playable if it has steps. */
export async function mountScene(element, scene) {
  await fontReady;
  const still = !scene.steps;
  const steps = scene.steps ?? [{ say: scene.caption }];
  const nodes = Object.fromEntries(scene.nodes.map((n) => [n.id, n]));
  const edges = scene.edges ?? [];
  const shownAt = {};
  steps.forEach((step, i) => {
    for (const id of step.show ?? []) shownAt[id] ??= i;
  });

  const player = html("div", { class: "scene-player" });
  const stageWrap = html("div", { class: "scene-stage-wrap" }, player);
  const stage = html("div", { class: "scene-stage" }, stageWrap);
  const scrollHint = html("p", { class: "scene-scroll-hint", "aria-hidden": "true" }, player);
  scrollHint.textContent = "Scroll sideways to see the whole diagram";
  const svg = el("svg", { role: "img" }, stage);
  svg.setAttribute("aria-label", scene.title);
  const frameLayer = el("g", {}, svg);
  const edgeLayer = el("g", {}, svg);
  const nodeLayer = el("g", {}, svg);
  const labelLayer = el("g", {}, svg);

  const frames = scene.nodes.filter((n) => n.shape === "frame");
  const solids = scene.nodes.filter((n) => n.shape !== "frame");
  frames.sort((a, b) => b.w * b.h - a.w * a.h);
  const nodeViews = Object.fromEntries([
    ...frames.map((n) => [n.id, buildNode(frameLayer, n, scene)]),
    ...solids.map((n) => [n.id, buildNode(nodeLayer, n, scene)]),
  ]);
  const curves = edges.map((e) => clip(e, nodes, nodeViews));
  const edgeViews = Object.fromEntries(
    edges.map((e, i) => [e.id, buildEdge(edgeLayer, labelLayer, e, curves[i])]),
  );

  // Labels may sit inside a frame, but not on its name or its border.
  const placed = [
    ...solids,
    ...frames.map((f) => {
      const w = Math.max(...f.label.split("\n").map(textWidth)) + 16;
      return { x: f.x + 4, y: f.y + 4, w, h: f.label.split("\n").length * LINE + 8 };
    }),
  ];
  const borders = frames.flatMap(({ x, y, w, h }) =>
    Array.from({ length: 41 }, (_, i) => i / 40).flatMap((t) => [
      [x + w * t, y], [x + w * t, y + h], [x, y + h * t], [x + w, y + h * t],
    ]),
  );
  const area = { left: 0, top: 0, right: scene.width, bottom: scene.height };
  edges.forEach((edge, i) => {
    if (!edge.label) return;
    // Keep off other edges and off this edge's arrowhead.
    const others = curves.flatMap((curve, j) =>
      Array.from({ length: 41 }, (_, k) => (j === i && k < 36 ? null : blossom(curve, k / 40))),
    );
    const avoid = [...others.filter(Boolean), ...borders];
    const box = placeLabel(edge.label, curves[i], scene, placed, avoid);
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

  const updateScrollState = () => {
    const scrollable = stage.scrollWidth > stage.clientWidth + 2;
    stageWrap.classList.toggle("can-scroll", scrollable);
    stageWrap.classList.toggle("can-scroll-left", scrollable && stage.scrollLeft > 2);
    stageWrap.classList.toggle(
      "can-scroll-right",
      scrollable && stage.scrollLeft + stage.clientWidth < stage.scrollWidth - 2,
    );
  };
  stage.addEventListener("scroll", updateScrollState, { passive: true });
  new ResizeObserver(updateScrollState).observe(stage);

  const footer = html("div", { class: "scene-footer" }, player);
  let toggleFullscreen = () => {};
  const expand = makeExpandButton(() => toggleFullscreen());
  toggleFullscreen = attachFullscreen(element, player, expand.button, expand.text, () =>
    requestAnimationFrame(updateScrollState),
  );

  if (still) {
    const bar = html("div", { class: "scene-still-bar" }, footer);
    html("p", { class: "scene-caption" }, bar).textContent = scene.caption;
    bar.append(expand.button);
    for (const view of Object.values(nodeViews)) {
      view.marker.classList.add("sk-off");
      view.underline.classList.add("sk-off");
    }
    for (const node of scene.nodes) nodeViews[node.id].setLabel(node.label);
    for (const view of Object.values(edgeViews)) {
      view.marker.classList.add("sk-off");
      view.dot.classList.add("sk-off");
    }
    for (const child of element.children) child.hidden = true;
    element.append(player);
    requestAnimationFrame(updateScrollState);
    return;
  }

  // All captions share one grid cell, so the controls never jump.
  const captions = html("div", { class: "scene-captions" }, footer);
  const caption = html("p", { class: "scene-caption", "aria-live": "polite" }, captions);
  html("p", { class: "scene-ghost", "aria-hidden": "true" }, captions).textContent = scene.title;
  for (const step of steps) {
    html("p", { class: "scene-ghost", "aria-hidden": "true" }, captions).textContent = step.say;
  }
  const srCaptions = html("ol", { class: "sr-only" }, player);
  for (const step of steps) {
    html("li", {}, srCaptions).textContent = step.say;
  }

  const controls = html("div", { class: "scene-controls" }, footer);
  const button = (name, parent, onClick) => {
    const b = html("button", { type: "button", class: name }, parent);
    b.addEventListener("click", onClick);
    return b;
  };
  const back = button("scene-back", controls, () => goTo(current - 1));
  const play = button("scene-play", controls, () => (auto ? stop() : start()));
  const next = button("scene-next", controls, () => goTo(current === -1 ? 0 : current + 1));
  back.textContent = "Back";
  next.textContent = "Next";
  const stepCount = html("span", { class: "scene-step-count" }, controls);
  controls.append(expand.button);

  let current = -1; // -1 = finished overview shown before Play or Next
  let auto = false;
  let visible = false;
  let timer = null;
  let running = [];

  const labelAt = (node, i) =>
    steps.slice(0, i + 1).reduce((text, step) => step.label?.[node.id] ?? text, node.label);

  function settle() {
    for (const animation of running) animation.cancel();
    running = [];
  }

  // Before Play or Next, show the complete finished drawing with the scene title.
  function renderOverview() {
    settle();
    current = -1;
    const last = steps.length - 1;
    for (const node of scene.nodes) {
      const view = nodeViews[node.id];
      view.setLabel(labelAt(node, last));
      view.g.classList.remove("sk-off");
      view.marker.classList.add("sk-off");
      view.underline.classList.add("sk-off");
    }
    for (const edge of edges) {
      const view = edgeViews[edge.id];
      view.g.classList.remove("sk-off");
      view.label.classList.remove("sk-off");
      view.marker.classList.add("sk-off");
      view.dot.classList.add("sk-off");
    }
    caption.textContent = scene.title;
    stepCount.textContent = steps.length === 1 ? "1 step" : `${steps.length} steps`;
    back.setAttribute("aria-disabled", true);
    next.setAttribute("aria-disabled", steps.length === 0);
    if (stage.scrollWidth > stage.clientWidth) {
      stage.scrollTo({ left: 0, behavior: "instant" });
    }
    updateScrollState();
    showPlayState();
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
    stepCount.textContent = `Step ${i + 1} of ${steps.length}`;
    back.setAttribute("aria-disabled", i === 0);
    next.setAttribute("aria-disabled", i === steps.length - 1);
    updateScrollState();
    reveal(step, moving);
    showPlayState();
  }

  // On narrow screens the stage scrolls sideways: start at the left edge unless
  // the current step's highlighted part is off screen.
  function reveal(step, smooth) {
    if (stage.scrollWidth <= stage.clientWidth) return;
    if (current === 0) {
      stage.scrollTo({ left: 0, behavior: "instant" });
      return;
    }
    const ids = step.highlight ?? [];
    if (!ids.length) {
      stage.scrollTo({ left: 0, behavior: smooth ? "smooth" : "instant" });
      return;
    }
    const boxes = ids
      .map((id) => (nodeViews[id] ?? edgeViews[id])?.g.getBoundingClientRect())
      .filter(Boolean);
    if (!boxes.length) {
      stage.scrollTo({ left: 0, behavior: smooth ? "smooth" : "instant" });
      return;
    }
    const frame = stage.getBoundingClientRect();
    const min = Math.min(...boxes.map((b) => b.left));
    const max = Math.max(...boxes.map((b) => b.right));
    // Already completely visible? Leave scroll where it is (starting at left edge).
    if (min >= frame.left + 4 && max <= frame.right - 4) return;
    const middle = (min + max) / 2 - frame.left + stage.scrollLeft;
    const left = Math.max(0, Math.min(middle - frame.width / 2, min - frame.left + stage.scrollLeft - 12));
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
    render(current === -1 || current === steps.length - 1 ? 0 : current, true);
    schedule();
  }

  function stop() {
    auto = false;
    clearTimer();
    settle();
    showPlayState();
  }

  function goTo(i) {
    if (i < -1 || i >= steps.length) return;
    stop();
    if (i === -1) renderOverview();
    else render(i, true);
  }

  player.addEventListener("keydown", (event) => {
    const move = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!move || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    goTo(current === -1 && move === 1 ? 0 : current + move);
  });
  player.tabIndex = 0;
  player.setAttribute("role", "group");
  player.setAttribute("aria-label", scene.title);

  for (const child of element.children) child.hidden = true; // the no-JavaScript captions
  element.append(player);
  renderOverview();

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
      const enough =
        entry.intersectionRatio >= 0.5 ||
        entry.intersectionRect.height >= window.innerHeight * 0.5;
      if (!entry.isIntersecting) onScreen = false;
      else if (enough) onScreen = true;
      visibilityChanged(onScreen && !document.hidden);
    },
    { threshold: [0, 0.25, 0.5, 0.75, 1] },
  ).observe(stage);
  document.addEventListener("visibilitychange", () => {
    visibilityChanged(onScreen && !document.hidden);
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
