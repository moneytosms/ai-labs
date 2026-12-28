"use strict";
/* Whiteboard or blackboard. Follows the system until you choose. Loaded in <head>, so the page
   never flashes the wrong one. */
(() => {
  const root = document.documentElement;
  const dark = matchMedia("(prefers-color-scheme: dark)");
  let saved = null;
  try {
    saved = localStorage.getItem("ai-labs-theme");
  } catch {
    /* private mode */
  }
  if (saved) root.dataset.theme = saved;

  const now = () => root.dataset.theme || (dark.matches ? "dark" : "light");

  addEventListener("DOMContentLoaded", () => {
    const button = document.querySelector("[data-theme-toggle]");
    const label = () => (button.textContent = now() === "dark" ? "Whiteboard" : "Blackboard");
    button.addEventListener("click", () => {
      root.dataset.theme = now() === "dark" ? "light" : "dark";
      try {
        localStorage.setItem("ai-labs-theme", root.dataset.theme);
      } catch {
        /* the choice lasts until the page closes */
      }
      label();
    });
    dark.addEventListener("change", label);
    label();
  });
})();
