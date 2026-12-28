"use strict";

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

async function api(path, body) {
  const options = body && {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Lab": "1" },
    body: JSON.stringify(body),
  };
  let response;
  try {
    response = await fetch(path, options || {});
  } catch {
    throw new Error("The app is not running. Start it again with: lab start");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(typeof data.message === "string" ? data.message : "That did not work.");
  }
  return data;
}

function say(box, ...content) {
  box.replaceChildren(...content);
}

function showSync(message) {
  const notice = $("#sync");
  notice.hidden = !message;
  $("span", notice).textContent = message;
}

function setState(id, state) {
  for (const node of $$(`[data-exercise="${id}"] .state, [data-stop="${id}"]`)) {
    node.classList.toggle("just-passed", state === "Passed" && node.dataset.state !== "Passed");
    node.dataset.state = state;
    if (node.classList.contains("state")) node.textContent = state;
    else $(".stop-state", node).textContent = state + ($("[aria-current]", node) ? ", you are here" : "");
    const navLesson = node.closest(".nav-lesson");
    if (navLesson) {
      const stops = $$("[data-stop]", navLesson);
      const count = stops.filter((s) => s.dataset.state === "Passed").length;
      const counter = $(".nav-count", navLesson);
      if (counter) counter.textContent = `${count}/${stops.length}`;
      const bar = $("progress.bar", navLesson);
      if (bar) {
        bar.value = count;
        bar.max = stops.length || 1;
        bar.setAttribute("aria-label", `${count} of ${stops.length} exercises done`);
      }
    }
  }
}

/* Slide-in progress drawer. */
const drawer = $("#progress-drawer");
const drawerTrigger = $("[data-drawer-open]");
const drawerScrim = $(".drawer-scrim");
if (drawer && drawerTrigger && drawerScrim) {
  let lastFocused = null;
  const focusable = () =>
    $$('a[href], button:not([disabled]), summary, input, textarea, [tabindex]:not([tabindex="-1"])', drawer)
      .filter((el) => el.offsetParent !== null);

  function closeDrawer() {
    if (!drawer.classList.contains("is-open")) return;
    drawer.classList.remove("is-open");
    drawerScrim.classList.remove("is-open");
    drawer.setAttribute("aria-hidden", "true");
    drawer.inert = true;
    drawerTrigger.setAttribute("aria-expanded", "false");
    document.body.classList.remove("drawer-open");
    document.removeEventListener("keydown", onDrawerKey);
    if (lastFocused && lastFocused.isConnected) lastFocused.focus();
    else drawerTrigger.focus();
  }

  function onDrawerKey(event) {
    if (event.key === "Escape") {
      event.preventDefault();
      closeDrawer();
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

  drawerTrigger.addEventListener("click", () => {
    lastFocused = document.activeElement;
    drawer.inert = false;
    drawer.setAttribute("aria-hidden", "false");
    drawer.classList.add("is-open");
    drawerScrim.classList.add("is-open");
    drawerTrigger.setAttribute("aria-expanded", "true");
    document.body.classList.add("drawer-open");
    document.addEventListener("keydown", onDrawerKey);
    $(".drawer-close", drawer)?.focus();
  });

  for (const node of $$("[data-drawer-close]")) {
    node.addEventListener("click", closeDrawer);
  }
  for (const link of $$('a[href^="#"]', drawer)) {
    link.addEventListener("click", closeDrawer);
  }
}

async function check(container) {
  const id = container.dataset.exercise;
  const box = $(".result", container);
  const button = $("[data-check]", container);
  button.disabled = true;
  say(box, "Checking…");
  try {
    const result = await api("/api/check", { id });
    const parts = [el("p", { className: "verdict " + (result.passed ? "pass" : "fail") },
      (result.passed ? "✓ Passed. " : "✗ Not yet. ") + result.summary)];
    if (result.details.length) {
      parts.push(el("ul", {}, ...result.details.map((line) => el("li", {}, line))));
    }
    if (result.first_failure) {
      parts.push(el("pre", { className: "first-failure", tabIndex: 0 }, result.first_failure));
    }
    if (result.output && result.output.trim() !== result.first_failure) {
      parts.push(el("details", {}, el("summary", {}, "Show all output"),
        el("pre", { tabIndex: 0 }, result.output)));
    }
    say(box, ...parts);
    if (result.passed) {
      setState(id, "Passed");
      if (container.matches("article.work") && result.next) {
        box.append(el("p", { className: "actions" },
          el("a", { className: "button primary", href: result.next.url }, `Next: ${result.next.title}`)));
      }
    }
    showSync(result.sync);
    return result.version;
  } catch (error) {
    say(box, el("p", { className: "verdict fail" }, error.message));
  } finally {
    button.disabled = false;
  }
}

async function openExercise(id, box) {
  try {
    await api("/api/open", { id });
    location.reload();
  } catch (error) {
    say(box, el("p", { className: "verdict fail" }, error.message));
  }
}

/* Lesson cards. A check needs files, so the card creates them on the first try. */
for (const card of $$(".card[data-exercise]")) {
  $("[data-check]", card)?.addEventListener("click", async () => {
    if ($(".state", card).dataset.state === "Not started") {
      try {
        await api("/api/open", { id: card.dataset.exercise });
        setState(card.dataset.exercise, "In progress");
        say($(".result", card), "Your files are ready. Open the exercise to edit them.");
        return;
      } catch (error) {
        say($(".result", card), error.message);
        return;
      }
    }
    check(card);
  });
}

/* Quiz. */
for (const form of $$("form[data-question]")) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const box = $(".result", form);
    const picked = Number(new FormData(form).get(form.dataset.question));
    try {
      const result = await api("/api/quiz", { id: form.dataset.question, answer: picked });
      $$("label", form).forEach((label, index) => {
        const right = index === result.answer;
        label.classList.toggle("right", right);
        label.classList.toggle("wrong", !right && index === picked);
        $(".mark", label).textContent = right ? "Right" : index === picked ? "Not quite" : "";
      });
      const why = el("div");
      why.innerHTML = result.why; // course content, rendered by the server
      say(box, el("p", { className: "verdict " + (result.correct ? "pass" : "fail") },
        result.correct ? "Right." : "Not quite."), why);
    } catch (error) {
      say(box, el("p", { className: "verdict fail" }, error.message));
    }
  });
}

/* Setup. */
const setup = $("#setup");
if (setup) {
  setup.addEventListener("change", () => {
    $("#source-row").hidden = new FormData(setup).get("mode") === "new";
  });
  setup.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = new FormData(setup);
    const source = data.get("mode") === "existing" ? data.get("source") : "";
    const box = $(".result", setup);
    if (data.get("mode") === "existing" && !source.trim()) {
      say(box, el("p", { className: "verdict fail" }, "Enter the repo URL or path."));
      return;
    }
    say(box, "Setting up…");
    try {
      await api("/api/setup", { source, path: data.get("path") });
      location.href = "/";
    } catch (error) {
      say(box, el("p", { className: "verdict fail" }, error.message));
    }
  });
}

/* Hints, one at a time. */
$("[data-hint]")?.addEventListener("click", (event) => {
  const hidden = $$(".hints li[hidden]");
  hidden[0].hidden = false;
  hidden[0].focus();
  event.currentTarget.textContent = "Show another hint";
  event.currentTarget.hidden = hidden.length === 1;
});

/* Exercise page. The published site has no server behind it, so there is nothing to wire up. */
const work = $("article.work:not(.static)");
if (work) exercisePage(work);

function exercisePage(work) {
  const id = work.dataset.exercise;
  const box = $(".result", work);
  const opened = !work.hasAttribute("data-needs-open");
  let checked = null; // file version of the last check; null until the first one
  let busy = false;

  if (!opened) {
    openExercise(id, box);
    $("[data-open]").addEventListener("click", () => openExercise(id, box));
  }

  $("[data-copy]").addEventListener("click", async (event) => {
    const button = event.currentTarget;
    try {
      await navigator.clipboard.writeText($("#path").textContent);
      button.textContent = "Copied";
    } catch {
      getSelection().selectAllChildren($("#path"));
      button.textContent = "Selected, now copy";
    }
  });

  $("[data-editor]")?.addEventListener("click", async () => {
    try {
      say(box, (await api("/api/editor", { id })).message);
    } catch (error) {
      say(box, error.message);
    }
  });

  async function runCheck() {
    busy = true;
    checked = (await check(work)) ?? checked;
    busy = false;
  }
  $("[data-check]", work).addEventListener("click", runCheck);

  const refresh = !opened ? null
    : work.dataset.kind === "review" ? reviewView(id)
    : work.dataset.kind === "design" ? designView(id)
    : null;

  let seen = null;
  setInterval(async () => {
    if (!opened || busy || document.hidden) return;
    try {
      const { version } = await api("/api/version?id=" + encodeURIComponent(id));
      if (seen !== null && version !== seen) await refresh?.();
      seen = version;
      if (checked !== null && version !== checked && !busy) await runCheck();
    } catch {
      /* the next poll tries again */
    }
  }, 2000);
}

function fileError(message) {
  const notice = $("#file-error");
  notice.hidden = !message;
  notice.textContent = message;
}

function reviewView(id) {
  let state = JSON.parse($("#state").textContent);

  async function save(findings) {
    try {
      state = await api("/api/findings", { id, version: state.version, findings });
      draw();
      return true;
    } catch (error) {
      fileError(error.message);
      return false;
    }
  }

  function draw() {
    fileError(state.error);
    for (const row of $$(".row")) {
      const file = row.parentElement.dataset.file;
      const marked = state.findings.some((f) => f.file === file && f.line === Number(row.dataset.line));
      row.classList.toggle("marked", marked);
    }
    $("#no-findings").hidden = state.findings.length > 0;
    say($("#findings"), ...state.findings.map((finding, index) => {
      const remove = el("button", { type: "button" }, "Remove");
      remove.addEventListener("click", () => save(state.findings.filter((_, i) => i !== index)));
      return el("li", {}, el("code", {}, `${finding.file}:${finding.line}`), " ", finding.why, " ", remove);
    }));
  }

  for (const button of $$(".num")) {
    button.addEventListener("click", () => {
      $(".finding-form")?.remove();
      const row = button.parentElement;
      const file = row.parentElement.dataset.file;
      const line = Number(row.dataset.line);
      const reason = el("textarea", { rows: 2, required: true, minLength: 15, id: "reason" });
      const cancel = el("button", { type: "button" }, "Cancel");
      const form = el("form", { className: "finding-form" },
        el("label", { htmlFor: "reason" }, `Why is line ${line} wrong?`), reason,
        el("p", { className: "actions" }, el("button", { className: "primary" }, "Add finding"), cancel));
      cancel.addEventListener("click", () => { form.remove(); button.focus(); });
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        if (await save([...state.findings, { file, line, why: reason.value.trim() }])) {
          form.remove();
          button.focus();
        }
      });
      row.after(form);
      reason.focus();
    });
  }

  draw();
  return async () => {
    state = await api("/api/findings?id=" + encodeURIComponent(id));
    draw();
  };
}

function designView(id) {
  let state = JSON.parse($("#state").textContent);
  const area = $("#design");
  let saved = area.value;
  let timer;
  let queue = Promise.resolve(); // one save at a time, so each sends the latest version

  function draw() {
    fileError(state.error);
    $("#words").textContent = `${state.words} of ${state.min_words} words`;
    $("#grading").hidden = !state.criteria.length;
    say($("#criteria"), ...state.criteria.map((c) => {
      const choices = ["met", "partial", "missed"].map((grade) => {
        const input = el("input", { type: "radio", name: c.id, checked: c.grade === grade });
        input.addEventListener("change", async () => {
          try {
            state = await api("/api/grade", { id, criterion: c.id, grade });
            draw();
          } catch (error) {
            fileError(error.message);
          }
        });
        return el("label", {}, input, " ", grade);
      });
      return el("fieldset", {}, el("legend", {}, c.text), el("p", { className: "hint" }, c.look_for), ...choices);
    }));
    $("#model").innerHTML = state.model; // course content, rendered by the server
  }

  function save() {
    clearTimeout(timer);
    queue = queue.then(async () => {
      const text = area.value;
      if (text === saved) return;
      try {
        state = await api("/api/design", { id, version: state.version, text });
        saved = text;
        $("#saved").textContent = "Saved";
        draw();
      } catch (error) {
        $("#saved").textContent = "Not saved";
        fileError(error.message);
      }
    });
    return queue;
  }

  area.addEventListener("input", () => {
    $("#saved").textContent = "";
    clearTimeout(timer);
    timer = setTimeout(save, 1000);
  });
  $("[data-save]").addEventListener("click", save);
  addEventListener("beforeunload", (event) => {
    if (area.value !== saved) event.preventDefault();
  });

  draw();
  return async () => {
    await queue;
    if (area.value !== saved) return; // unsaved typing wins here; saving will report the clash
    const next = await api("/api/design?id=" + encodeURIComponent(id));
    const changed = JSON.stringify(next) !== JSON.stringify(state);
    state = next;
    area.value = saved = state.text;
    if (changed) draw();
  };
}

/* Mark code blocks wider than their container so they show a scroll cue and accept keyboard focus. */
function markScrollableCode() {
  for (const pre of $$(".prose pre")) {
    const overflows = pre.scrollWidth > pre.clientWidth + 1;
    let hint = pre.nextElementSibling?.classList.contains("scroll-hint") ? pre.nextElementSibling : null;
    if (overflows) {
      pre.dataset.scrollable = "true";
      pre.tabIndex = 0;
      pre.setAttribute("aria-label", "Scrollable code block");
      pre.toggleAttribute("data-scroll-end", pre.scrollLeft + pre.clientWidth >= pre.scrollWidth - 1);
      if (!pre.dataset.scrollBound) {
        pre.dataset.scrollBound = "true";
        pre.addEventListener("scroll", () => {
          pre.toggleAttribute("data-scroll-end", pre.scrollLeft + pre.clientWidth >= pre.scrollWidth - 1);
        }, { passive: true });
      }
      if (!hint) {
        hint = el("p", { className: "scroll-hint", ariaHidden: "true" }, "Scroll code sideways →");
        pre.after(hint);
      }
    } else {
      delete pre.dataset.scrollable;
      pre.removeAttribute("data-scroll-end");
      pre.removeAttribute("tabindex");
      pre.removeAttribute("aria-label");
      hint?.remove();
    }
  }
}
markScrollableCode();
addEventListener("resize", markScrollableCode);
