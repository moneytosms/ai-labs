// Runnable Python blocks: a ```python run fence becomes an editor with Run and Reset.
// Pyodide loads only on the first Run, inside one module Web Worker, and each Run gets fresh globals.
(() => {
  const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";
  const RUN_LIMIT_MS = 10000;
  const LOAD_LIMIT_MS = 60000;
  const OUTPUT_LIMIT = 20000;
  const LOADING = "Loading Python, first time only";
  const CUT_NOTICE = "Output cut at 20,000 characters";
  const CANNOT_LOAD =
    "Python could not load. The first run needs internet access to fetch it from " +
    "cdn.jsdelivr.net. You can run this code on your own machine with Python.";
  const HELP =
    "Tab indents by 4 spaces. To leave the field, press Escape, then Tab. " +
    "Ctrl or Cmd plus Enter runs the code.";

  const WORKER_SOURCE = `
    import { loadPyodide } from "${PYODIDE_URL}";
    const LIMIT = ${OUTPUT_LIMIT};
    const output = { stdout: [], stderr: [], used: 0, cut: false };
    const keep = (stream, text) => {
      if (output.cut) return;
      const room = LIMIT - output.used;
      if (text.length <= room) {
        output[stream].push(text);
        output.used += text.length;
        return;
      }
      output[stream].push(text.slice(0, room));
      output.used = LIMIT;
      output.cut = true;
      postMessage({
        type: "cut",
        cut: true,
        stdout: output.stdout.join(""),
        stderr: output.stderr.join(""),
      });
    };
    const line = (s) => (s.endsWith("\\n") ? s : s + "\\n");
    const pyodide = await loadPyodide().catch(() => null);
    if (!pyodide) {
      postMessage({ type: "failed" });
    } else {
      pyodide.setStdout({ batched: (s) => keep("stdout", line(s)) });
      pyodide.setStderr({ batched: (s) => keep("stderr", line(s)) });
      postMessage({ type: "ready" });
      onmessage = async ({ data }) => {
        output.stdout = [];
        output.stderr = [];
        output.used = 0;
        output.cut = false;
        const globals = pyodide.globals.get("dict")();
        let error = "";
        try {
          await pyodide.runPythonAsync(data.code, { globals });
        } catch (e) {
          error = String(e.message || e);
        }
        postMessage({
          type: "done",
          cut: output.cut,
          stdout: output.stdout.join(""),
          stderr: output.stderr.join(""),
          error,
        });
      };
    }
  `;

  let session = null; // { worker, url, loaded }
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

  function outputText(data) {
    const body = (data.stdout + data.stderr).trimEnd();
    const parts = [body, data.cut ? CUT_NOTICE : "", data.error ? usefulError(data.error) : ""];
    return parts.filter(Boolean).join("\n") || "Ran with no output.";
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

  // Resolves to the value, or null when the time is up.
  function withTimeout(promise, ms) {
    let timer;
    const limit = new Promise((resolve) => {
      timer = setTimeout(() => resolve(null), ms);
    });
    return Promise.race([promise, limit]).finally(() => clearTimeout(timer));
  }

  function startWorker() {
    const url = URL.createObjectURL(new Blob([WORKER_SOURCE], { type: "text/javascript" }));
    const worker = new Worker(url, { type: "module" });
    return { worker, url, loaded: false };
  }

  // The blob is only needed until the worker has loaded or failed.
  function release(current) {
    if (current.url) {
      URL.revokeObjectURL(current.url);
      current.url = null;
    }
  }

  function stopWorker() {
    if (session) {
      session.worker.terminate();
      release(session);
    }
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
        const current = session;
        const message = await withTimeout(
          nextMessage(current.worker, ["ready", "failed"]).catch(() => null),
          LOAD_LIMIT_MS,
        );
        release(current);
        if (message?.type !== "ready") {
          stopWorker();
          show(panel, CANNOT_LOAD);
          return;
        }
        current.loaded = true;
      }

      show(panel, "Running…");
      const worker = session.worker;
      let latest = null;
      const onCut = ({ data }) => {
        if (data.type !== "cut") return;
        latest = data;
        show(panel, outputText(data));
      };
      worker.addEventListener("message", onCut);
      const done = nextMessage(worker, ["done"]);
      worker.postMessage({ code: panel.textarea.value });
      let result;
      try {
        result = await withTimeout(done, RUN_LIMIT_MS);
      } finally {
        worker.removeEventListener("message", onCut);
      }
      if (result === null) {
        const kept = latest ? `${outputText(latest)}\n` : "";
        stopWorker();
        show(panel, `${kept}Stopped after ${RUN_LIMIT_MS / 1000} seconds. Run again to start Python fresh.`);
        return;
      }
      show(panel, outputText(result));
    } catch (error) {
      const wasLoaded = session?.loaded;
      stopWorker();
      show(
        panel,
        wasLoaded ? "Python stopped unexpectedly. Run again to start Python fresh." : CANNOT_LOAD,
      );
    } finally {
      setBusy(false);
    }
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
