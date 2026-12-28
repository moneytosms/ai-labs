"use strict";
/* Light mode is the default. Dark only after the user toggles. Loaded in <head>, so the page
   never flashes the wrong theme. */
(() => {
  const root = document.documentElement;
  let saved = null;
  try {
    saved = localStorage.getItem("ai-labs-theme");
  } catch {
    /* private mode */
  }
  root.dataset.theme = saved === "dark" ? "dark" : "light";

  addEventListener("DOMContentLoaded", () => {
    const button = document.querySelector("[data-theme-toggle]");
    if (!button) return;
    const sync = () => {
      const next = root.dataset.theme === "dark" ? "Switch to light mode" : "Switch to dark mode";
      button.setAttribute("aria-label", next);
      button.title = next;
    };
    button.addEventListener("click", () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      try {
        localStorage.setItem("ai-labs-theme", root.dataset.theme);
      } catch {
        /* the choice lasts until the page closes */
      }
      sync();
    });
    sync();
  });
})();
