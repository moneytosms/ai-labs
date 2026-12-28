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

function updateLessonMeter(node, id, exercises, countSelector, labelVerb) {
  const isDone = lessonDone(id, exercises);
  const count = isDone ? exercises.length : exercises.filter((ex) => done.has(ex)).length;
  node.classList.toggle("done", isDone);
  node.classList.toggle("is-done", isDone);
  const counter = $(countSelector, node);
  if (counter) counter.textContent = `${count}/${exercises.length}`;
  const bar = $("progress.bar", node);
  if (bar) {
    bar.value = exercises.length ? count : isDone ? 1 : 0;
    bar.max = exercises.length || 1;
    bar.setAttribute("aria-label", `${count} of ${exercises.length} exercises ${labelVerb}`);
  }
  return isDone;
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
  for (const navLesson of $$("[data-nav-lesson]")) {
    const exercises = navLesson.dataset.exercises.split(" ").filter(Boolean);
    updateLessonMeter(navLesson, navLesson.dataset.navLesson, exercises, ".nav-count", "done");
  }

  const cards = $$(".lesson-card[data-lesson]");
  if (cards.length) {
    let completed = 0;
    let firstUndone = null;
    for (const card of cards) {
      const exercises = (card.dataset.exercises || "").split(" ").filter(Boolean);
      const isDone = updateLessonMeter(card, card.dataset.lesson, exercises, ".lesson-count", "done");
      const badge = $(".badge.done", card);
      if (badge) {
        badge.hidden = !isDone;
        badge.textContent = "✓ Done";
      }
      if (isDone) completed += 1;
      else if (!firstUndone) firstUndone = card;
    }
    const marker = $(".marker-note");
    if (marker) {
      if (!firstUndone) {
        marker.hidden = true;
      } else {
        marker.hidden = false;
        const foot = $(".row-foot", firstUndone);
        if (foot) {
          const badge = $(".badge.done", foot);
          if (badge) foot.insertBefore(marker, badge);
          else foot.append(marker);
        }
        const label = completed ? "You are here" : "Start here";
        const textNode = [...marker.childNodes].find((n) => n.nodeType === 3);
        if (textNode) textNode.textContent = label;
      }
    }
    const progressText = $("[data-progress]");
    const start = $("[data-start]");
    if (completed) {
      if (progressText) progressText.textContent = `${completed} of ${cards.length} lessons done`;
      if (start) {
        if (firstUndone) {
          start.hidden = false;
          start.href = firstUndone.getAttribute("href");
          start.textContent = "Continue";
        } else {
          start.hidden = true;
        }
      }
    } else {
      if (progressText) progressText.textContent = "";
      if (start) {
        start.hidden = false;
        start.href = cards[0].getAttribute("href");
        start.textContent = "Start reading";
      }
    }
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
