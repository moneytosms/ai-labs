// Whiteboard lesson page enhancements: hand-drawn frames via sketch(),
// sidebar toggle with localStorage, scroll spy, and flip notes.
import { sketch } from "./scene.js";

const SVG_NS = "http://www.w3.org/2000/svg";
const DESKTOP = matchMedia("(min-width: 1100px)");
const SIDEBAR_KEY = "ai-labs-sidebar";

function svgEl(tag, attrs = {}) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  return node;
}

function hashSeed(text) {
  let h = 0;
  for (const ch of text) h = (h * 31 + ch.charCodeAt(0)) | 0;
  return (Math.abs(h) % 90000) + 1;
}

/* --- Drawn frames via sketch() from scene.js ------------------------------- */

function drawFrame(target, layer, color, seed, shape = "box", pad = 2) {
  const rect = target.getBoundingClientRect();
  const w = Math.round(rect.width);
  const h = Math.round(rect.height);
  if (w < 16 || h < 16) return { w: 0, h: 0 };
  const svg = svgEl("svg", {
    viewBox: `0 0 ${w} ${h}`,
    width: String(w),
    height: String(h),
    preserveAspectRatio: "none",
    class: "drawn-frame-svg",
    "aria-hidden": "true",
    focusable: "false",
  });
  sketch(svg, {
    shape,
    x: pad,
    y: pad,
    w: w - pad * 2,
    h: h - pad * 2,
    color,
    seed,
    fill: false,
  });
  layer.replaceChildren(svg);
  return { w, h };
}

function attachFrame(target, layer, color, seed, shape = "box", pad = 2) {
  let lastW = 0;
  let lastH = 0;
  const render = (force = false) => {
    const rect = target.getBoundingClientRect();
    const w = Math.round(rect.width);
    const h = Math.round(rect.height);
    if (w < 16 || h < 16) return;
    if (!force && w === lastW && h === lastH) return;
    const drawn = drawFrame(target, layer, color, seed, shape, pad);
    lastW = drawn.w;
    lastH = drawn.h;
  };
  render(true);
  if (document.fonts?.ready) {
    document.fonts.ready.then(() => render(false));
  }
  window.addEventListener("load", () => render(false), { once: true });
  requestAnimationFrame(() => render(false));
  if (typeof ResizeObserver === "function") {
    new ResizeObserver(() => render(false)).observe(target);
  }
}

document.querySelectorAll(".exercise-card").forEach((card, i) => {
  const layer = card.querySelector(".exercise-frame");
  if (!layer) return;
  attachFrame(card, layer, "green", hashSeed(card.id || `ex-${i}`), "box", 3);
});

document.querySelectorAll(".runner").forEach((runner, i) => {
  let layer = runner.querySelector(".runner-frame");
  if (!layer) {
    layer = document.createElement("div");
    layer.className = "runner-frame";
    layer.setAttribute("aria-hidden", "true");
    runner.prepend(layer);
  }
  const textarea = runner.querySelector("textarea");
  if (textarea) {
    const fitHeight = () => {
      textarea.style.height = "auto";
      textarea.style.height = `${Math.max(120, textarea.scrollHeight + 4)}px`;
    };
    fitHeight();
    textarea.addEventListener("input", fitHeight);
    runner.querySelector("[data-reset]")?.addEventListener("click", () => {
      requestAnimationFrame(fitHeight);
    });
  }
  attachFrame(runner, layer, "green", hashSeed(`runner-${i}`), "box", 3);
});

document.querySelectorAll(".sticky-note").forEach((note, i) => {
  const layer = document.createElement("span");
  layer.className = "sticky-frame";
  layer.setAttribute("aria-hidden", "true");
  note.prepend(layer);
  const colors = ["blue", "green", "ink", "red", "blue"];
  attachFrame(note, layer, colors[i % colors.length], hashSeed(`sticky-${i}`), "note", 3);
});

/* --- Quiz drawn double rule ------------------------------------------------ */

function drawQuizRules() {
  document.querySelectorAll(".quiz-rule").forEach((rule) => {
    const w = Math.max(200, Math.round(rule.offsetWidth || 600));
    const svg = svgEl("svg", {
      viewBox: `0 0 ${w} 16`,
      width: String(w),
      height: "16",
      preserveAspectRatio: "none",
      "aria-hidden": "true",
    });
    const d1 = `M2 4.6 Q${w * 0.28} 2.8 ${w * 0.56} 4.8 T${w - 2} 3.9`;
    const d2 = `M2 11.4 Q${w * 0.34} 13.0 ${w * 0.66} 10.9 T${w - 2} 11.8`;
    svg.append(
      svgEl("path", { d: d1, class: "quiz-rule-stroke" }),
      svgEl("path", { d: d2, class: "quiz-rule-stroke" }),
    );
    rule.replaceChildren(svg);
  });
}

drawQuizRules();
if (typeof ResizeObserver === "function") {
  document.querySelectorAll(".quiz-rule").forEach((rule) => {
    let lastW = rule.offsetWidth;
    new ResizeObserver(() => {
      if (Math.abs(rule.offsetWidth - lastW) > 4) {
        lastW = rule.offsetWidth;
        drawQuizRules();
      }
    }).observe(rule);
  });
}

/* --- Margin notes ----------------------------------------------------------- */

const NOTE_GAP = 16;

// Notes sit beside their paragraph and slide up when they would hit the next full-width block.
// If a stretch of text is too short for its notes, they go under their paragraph, as on a phone.
function placeNotes(flow) {
  const rows = [...flow.querySelectorAll(":scope > .has-note")];
  rows.forEach((row) => row.classList.remove("is-lifted", "is-inline"));
  if (!rows.length || getComputedStyle(rows[0].querySelector(".term-notes")).gridColumnStart !== "2") return;

  const box = (element) => element.getBoundingClientRect();
  const isWide = (element) => getComputedStyle(element).gridColumnEnd === "-1";
  const place = (group, wideAbove, wideBelow) => {
    if (!group.length) return;
    for (const row of group) {
      const note = box(row.querySelector(".term-notes"));
      row.style.setProperty("--note-left", `${note.left - box(flow).left}px`);
      row.style.setProperty("--note-width", `${note.width}px`);
      row.style.setProperty("--note-top", "0px");
    }
    group.forEach((row) => row.classList.add("is-lifted"));
    const heights = group.map((row) => box(row.querySelector(".term-notes")).height);
    const tops = [];
    let floor = wideAbove ? box(wideAbove).bottom + NOTE_GAP : box(flow).top;
    group.forEach((row, i) => {
      tops[i] = Math.max(box(row).top, i ? tops[i - 1] + heights[i - 1] + NOTE_GAP : floor);
    });
    let limit = wideBelow ? box(wideBelow).top - NOTE_GAP : box(flow).bottom;
    for (let i = group.length - 1; i >= 0; i--) {
      tops[i] = Math.min(tops[i], limit - heights[i]);
      limit = tops[i] - NOTE_GAP;
    }
    if (tops[0] < floor) group.forEach((row) => row.classList.replace("is-lifted", "is-inline"));
    else group.forEach((row, i) => row.style.setProperty("--note-top", `${tops[i] - box(row).top}px`));
  };

  let group = [];
  let wideAbove = null;
  for (const child of [...flow.children]) {
    if (child.classList.contains("has-note")) group.push(child);
    else if (isWide(child)) {
      place(group, wideAbove, child);
      group = [];
      wideAbove = child;
    }
  }
  place(group, wideAbove, null);
}

document.querySelectorAll(".lesson-flow").forEach((flow) => {
  new ResizeObserver(() => placeNotes(flow)).observe(flow);
});

/* --- Sticky-note recap flip cards ----------------------------------------- */

document.querySelectorAll("[data-sticky]").forEach((card) => {
  card.addEventListener("click", () => {
    const pressed = card.getAttribute("aria-pressed") === "true";
    card.setAttribute("aria-pressed", String(!pressed));
  });
});

/* --- Sidebar toggle (desktop docked + mobile overlay drawer) --------------- */

const shell = document.querySelector("[data-lesson-shell]");
const sidebar = document.getElementById("lesson-sidebar");
const toggle = document.querySelector("[data-sidebar-toggle]");
const scrim = shell?.querySelector(".drawer-scrim");

if (shell && sidebar && toggle) {
  let savedDesktop = "open";
  try {
    savedDesktop = localStorage.getItem(SIDEBAR_KEY) || "open";
  } catch {
    /* private mode */
  }
  let lastFocused = null;

  const focusable = () =>
    [...sidebar.querySelectorAll('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])')].filter(
      (n) => n.offsetParent !== null,
    );

  function applyDesktopState() {
    const open = savedDesktop !== "closed";
    shell.classList.toggle("sidebar-closed", !open);
    sidebar.classList.remove("is-open");
    scrim?.classList.remove("is-open");
    sidebar.removeAttribute("role");
    sidebar.removeAttribute("aria-modal");
    sidebar.setAttribute("aria-hidden", String(!open));
    sidebar.inert = !open;
    document.body.classList.remove("drawer-open");
    toggle.setAttribute("aria-expanded", String(open));
  }

  function applyMobileClosed() {
    shell.classList.remove("sidebar-closed");
    sidebar.classList.remove("is-open");
    scrim?.classList.remove("is-open");
    sidebar.setAttribute("role", "dialog");
    sidebar.setAttribute("aria-modal", "true");
    sidebar.setAttribute("aria-hidden", "true");
    sidebar.inert = true;
    document.body.classList.remove("drawer-open");
    toggle.setAttribute("aria-expanded", "false");
  }

  function openMobileDrawer() {
    lastFocused = document.activeElement;
    sidebar.inert = false;
    sidebar.setAttribute("aria-hidden", "false");
    sidebar.classList.add("is-open");
    scrim?.classList.add("is-open");
    toggle.setAttribute("aria-expanded", "true");
    document.body.classList.add("drawer-open");
    document.addEventListener("keydown", onDrawerKey);
    sidebar.querySelector(".drawer-close")?.focus();
  }

  function closeMobileDrawer() {
    if (!sidebar.classList.contains("is-open")) return;
    document.removeEventListener("keydown", onDrawerKey);
    applyMobileClosed();
    if (lastFocused && lastFocused.isConnected) lastFocused.focus();
    else toggle.focus();
  }

  function onDrawerKey(event) {
    if (event.key === "Escape") {
      event.preventDefault();
      closeMobileDrawer();
      return;
    }
    if (event.key === "Tab") {
      const items = focusable();
      if (!items.length) return;
      const [first, last] = [items[0], items[items.length - 1]];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
  }

  toggle.addEventListener("click", () => {
    if (DESKTOP.matches) {
      savedDesktop = shell.classList.contains("sidebar-closed") ? "open" : "closed";
      try {
        localStorage.setItem(SIDEBAR_KEY, savedDesktop);
      } catch {
        /* private mode */
      }
      applyDesktopState();
    } else if (sidebar.classList.contains("is-open")) {
      closeMobileDrawer();
    } else {
      openMobileDrawer();
    }
  });

  shell.querySelectorAll("[data-drawer-close]").forEach((node) => {
    node.addEventListener("click", closeMobileDrawer);
  });

  sidebar.querySelectorAll('a[href^="#"]').forEach((link) => {
    link.addEventListener("click", () => {
      if (!DESKTOP.matches) closeMobileDrawer();
    });
  });

  function syncMode() {
    document.removeEventListener("keydown", onDrawerKey);
    if (DESKTOP.matches) applyDesktopState();
    else applyMobileClosed();
  }

  DESKTOP.addEventListener("change", syncMode);
  syncMode();
}

/* --- Scroll spy for current lesson's parts --------------------------------- */

const tocLinks = [...document.querySelectorAll(".toc-part-link[data-toc-target]")];
if (tocLinks.length) {
  const sections = tocLinks
    .map((link) => ({ link, target: document.getElementById(link.dataset.tocTarget) }))
    .filter((entry) => entry.target);

  let activeId = "";
  function setActive(id) {
    if (id === activeId) return;
    activeId = id;
    for (const { link } of sections) {
      const match = link.dataset.tocTarget === id;
      link.classList.toggle("is-active", match);
      if (match) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    }
  }

  function updateSpy() {
    const line = Math.max(120, Math.min(240, window.innerHeight * 0.28));
    let current = sections[0]?.target.id || "";
    for (const { target } of sections) {
      if (target.getBoundingClientRect().top <= line) current = target.id;
    }
    const atBottom = window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4;
    if (atBottom && sections.length) current = sections[sections.length - 1].target.id;
    setActive(current);
  }

  let ticking = false;
  window.addEventListener(
    "scroll",
    () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        ticking = false;
        updateSpy();
      });
    },
    { passive: true },
  );
  updateSpy();
}

/* --- Exercise brief scenes: scale to column from 1100px, or span full width
   when text inside the SVG would shrink below 13px. ------------------------- */

const briefCol = document.querySelector(".ex-brief");
const wideSlot = document.getElementById("brief-scenes-wide");
if (briefCol && wideSlot) {
  const desktopBrief = matchMedia("(min-width: 1100px)");
  const entries = [...briefCol.querySelectorAll(".scene")].map((scene) => {
    const marker = document.createComment("scene-home");
    scene.before(marker);
    return { scene, marker };
  });

  const mo = new MutationObserver(layoutBriefScenes);
  function observe() {
    mo.observe(briefCol, { childList: true, subtree: true });
    mo.observe(wideSlot, { childList: true, subtree: true });
  }

  function layoutBriefScenes() {
    mo.disconnect();
    let promoted = 0;
    const colW = briefCol.getBoundingClientRect().width;
    for (const { scene, marker } of entries) {
      const svg = scene.querySelector(".scene-stage svg");
      const naturalW = svg ? parseFloat(svg.style.getPropertyValue("--w")) : 0;
      if (desktopBrief.matches && naturalW > 0 && colW > 0) {
        const renderedFont = (17 * colW) / naturalW;
        if (renderedFont < 13) {
          scene.classList.remove("scene-fit");
          if (scene.parentElement !== wideSlot) wideSlot.append(scene);
          promoted += 1;
        } else {
          if (scene.parentElement !== marker.parentElement) marker.after(scene);
          scene.classList.add("scene-fit");
        }
      } else {
        scene.classList.remove("scene-fit");
        if (scene.parentElement !== marker.parentElement) marker.after(scene);
      }
    }
    wideSlot.hidden = promoted === 0;
    observe();
  }

  // Wait for scene.js to mount the SVGs asynchronously, then re-check on resize.
  desktopBrief.addEventListener("change", layoutBriefScenes);
  window.addEventListener("resize", layoutBriefScenes);
  layoutBriefScenes();
}
