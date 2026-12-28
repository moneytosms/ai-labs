"use strict";
/* The published site: no server, nothing runs. Quizzes are answered in the page and
   "done" marks live in this browser only. Loaded after app.js, whose helpers it uses. */

const KEY = "ai-labs-done";

function loadDone() {
  try {
    return new Set(JSON.parse(localStorage.getItem(KEY)) || []);
  } catch {
    return new Set();
  }
}

const done = loadDone();

/* Stands in for the server's quiz route. */
window.api = async (_path, body) => {
  const form = $(`form[data-question="${body.id}"]`);
  const answer = Number(form.dataset.answer);
  return { correct: body.answer === answer, answer, why: $("template", form).innerHTML };
};

function lessonDone(id, exercises) {
  return done.has(id) || (exercises.length > 0 && exercises.every((ex) => done.has(ex)));
}

function draw() {
  for (const button of $$("button[data-done]")) {
    const on = done.has(button.dataset.done);
    button.setAttribute("aria-pressed", on);
    const what = button.dataset.done.split("/").length === 2 ? "Mark lesson as done" : "Mark as done";
    button.textContent = on ? "✓ Done" : what;
  }
  for (const node of $$("[data-stop]")) {
    const on = done.has(node.dataset.stop);
    node.dataset.state = on ? "Passed" : "Not started";
    $(".stop-state", node).textContent = on ? "Done" : "";
  }
  for (const node of $$(".card .state")) {
    const on = done.has(node.closest(".card").dataset.exercise);
    node.hidden = !on;
    node.dataset.state = "Passed";
    node.textContent = "Done";
  }
}

for (const button of $$("button[data-done]")) {
  button.addEventListener("click", () => {
    const id = button.dataset.done;
    if (!done.delete(id)) done.add(id);
    try {
      localStorage.setItem(KEY, JSON.stringify([...done]));
    } catch {
      /* private mode: the mark lasts until the page closes */
    }
    draw();
  });
}
draw();

/* The map. Runs before sketched.js, which draws from these attributes. */
const lessons = new Map();
for (const node of $$(".map a[data-lesson]")) {
  const id = node.dataset.lesson;
  if (!lessonDone(id, node.dataset.exercises.split(" ").filter(Boolean))) {
    lessons.set(id, lessons.get(id) ?? node);
    continue;
  }
  lessons.set(id, null);
  node.classList.add("done");
  $("[data-sketch]", node).dataset.fill = "";
  const label = $(".label", node);
  const mark = document.createElementNS("http://www.w3.org/2000/svg", "tspan");
  mark.setAttribute("class", "passed");
  mark.setAttribute("x", label.getAttribute("x"));
  mark.setAttribute("dy", "20");
  mark.textContent = "✓ Done";
  label.append(mark);
  node.setAttribute("aria-label", node.getAttribute("aria-label") + ", done");
}

const count = [...lessons.values()].filter((node) => node === null).length;
if (count) {
  $("[data-progress]").textContent = `${count} of ${lessons.size} lessons done`;
  const next = [...lessons.values()].find(Boolean);
  const start = $("[data-start]");
  if (next) {
    start.href = next.getAttribute("href");
    start.textContent = "Continue";
  } else {
    start.hidden = true;
  }
}
