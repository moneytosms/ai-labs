// Runnable Python blocks: a ```python run fence becomes an editor with Run and Reset.
// Pyodide loads only on the first Run, inside one module Web Worker, and each Run gets fresh globals.
(() => {
  const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
  const TIMEOUT_MS = 10000;
  const LOADING = "Loading Python, first time only";
  const HELP =
    "Tab indents by 4 spaces. To leave the field, press Escape, then Tab. " +
    "Ctrl or Cmd plus Enter runs the code.";

  const WORKER_SOURCE = `
    import { loadPyodide } from "${PYODIDE_URL}";
    const output = { stdout: [], stderr: [] };
    const pyodide = await loadPyodide();
    const line = (s) => (s.endsWith("\\n") ? s : s + "\\n");
    pyodide.setStdout({ batched: (s) => output.stdout.push(line(s)) });
    pyodide.setStderr({ batched: (s) => output.stderr.push(line(s)) });
    postMessage({ type: "ready" });
    onmessage = async ({ data }) => {
      output.stdout = [];
      output.stderr = [];
      const globals = pyodide.globals.get("dict")();
      let error = "";
      try {
        await pyodide.runPythonAsync(data.code, { globals });
      } catch (e) {
        error = String(e.message || e);
      }
      postMessage({
        type: "done",
        stdout: output.stdout.join(""),
        stderr: output.stderr.join(""),
        error,
      });
    };
  `;

  let session = null; // { worker, loaded }
  let busy = false;

  // Keep the Python error from the reader's own lines: drop frames inside Pyodide.
  function usefulError(message) {
    const kept = [];
    let keep = true;
    for (const line of message.split("\n")) {
      if (/^\s*File "/.test(line)) keep = line.includes('"<exec>"');
      else if (/^\S/.test(line)) keep = true;
      if (keep && line.trim() && !line.startsWith("Traceback")) kept.push(line);
    }
    return kept.join("\n") || message.trim();
  }

  function nextMessage(worker, wanted) {
    return new Promise((resolve, reject) => {
      const finish = (settle) => {
        worker.removeEventListener("message", onMessage);
        worker.removeEventListener("error", onError);
        settle();
      };
      const onMessage = ({ data }) => {
        if (wanted.includes(data.type)) finish(() => resolve(data));
      };
      const onError = (event) => finish(() => reject(event));
      worker.addEventListener("message", onMessage);
      worker.addEventListener("error", onError);
    });
  }

  function startWorker() {
    const url = URL.createObjectURL(new Blob([WORKER_SOURCE], { type: "text/javascript" }));
    const worker = new Worker(url, { type: "module" });
    URL.revokeObjectURL(url);
    return { worker, loaded: false };
  }

  function stopWorker() {
    if (session) session.worker.terminate();
    session = null;
  }

  function show(panel, text) {
    panel.output.textContent = text;
    panel.output.hidden = false;
  }

  function setBusy(value) {
    busy = value;
    document.querySelectorAll("[data-run]").forEach((button) => {
      button.disabled = value;
    });
  }

  async function run(panel) {
    if (busy) return;
    setBusy(true);
    try {
      if (!session) session = startWorker();
      if (!session.loaded) {
        show(panel, LOADING);
        await nextMessage(session.worker, ["ready"]);
        session.loaded = true;
      }
      show(panel, "Running…");
      const done = nextMessage(session.worker, ["done"]);
      session.worker.postMessage({ code: panel.textarea.value });
      const result = await withTimeout(done);
      if (result === null) {
        stopWorker();
        show(panel, `Stopped after ${TIMEOUT_MS / 1000} seconds. Run again to start Python fresh.`);
        return;
      }
      const text = result.stdout + result.stderr;
      const error = result.error ? usefulError(result.error) : "";
      show(panel, [text.trimEnd(), error].filter(Boolean).join("\n") || "Ran with no output.");
    } catch (event) {
      stopWorker();
      show(
        panel,
        "Python could not load. The first run needs internet access to fetch it from " +
          "cdn.jsdelivr.net. You can run this code on your own machine with Python.",
      );
    } finally {
      setBusy(false);
    }
  }

  // Resolves to the message, or null when the time is up.
  function withTimeout(promise) {
    let timer;
    const limit = new Promise((resolve) => {
      timer = setTimeout(() => resolve(null), TIMEOUT_MS);
    });
    return Promise.race([promise, limit]).finally(() => clearTimeout(timer));
  }

  function setup(root, index) {
    const textarea = root.querySelector("textarea");
    const output = root.querySelector(".runner-out");
    const panel = {
      textarea,
      output,
      original: textarea.defaultValue,
    };

    const help = document.createElement("span");
    help.className = "sr-only";
    help.id = `runner-help-${index}`;
    help.textContent = HELP;
    textarea.after(help);
    textarea.setAttribute("aria-describedby", help.id);

    let leaving = false;
    textarea.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        leaving = true;
        return;
      }
      const afterEscape = leaving;
      leaving = false;
      if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        run(panel);
      } else if (event.key === "Tab" && !afterEscape && !event.shiftKey) {
        if (event.ctrlKey || event.metaKey || event.altKey) return;
        event.preventDefault();
        const { selectionStart: start, selectionEnd: end } = textarea;
        textarea.setRangeText("    ", start, end, "end");
      }
    });

    root.querySelector("[data-run]").addEventListener("click", () => run(panel));
    root.querySelector("[data-reset]").addEventListener("click", () => {
      textarea.value = panel.original;
      output.hidden = true;
      output.textContent = "";
    });
  }

  document.querySelectorAll("[data-runner]").forEach(setup);
})();
