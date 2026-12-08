import { ref } from "vue";

const status = ref("idle");   // "idle", "loading", "ready", "error"
const progress = ref("");     // representable state for the loading screen
const error = ref(null);
let loadPromise = null;

const PYODIDE_VERSION = "v0.24.1"

import analysisPy from "@/python/analysis.py?raw";

function startLoad() {
  if (loadPromise) return loadPromise;

  status.value = "loading";
  progress.value = "Fetching the Python runtime…";
  loadPromise = (async () => {
    const { loadPyodide } = await import(
      `https://cdn.jsdelivr.net/pyodide/${PYODIDE_VERSION}/full/pyodide.mjs`
    );
    const py = await loadPyodide();

    progress.value = "Loading NumPy & SymPy…";
    await py.loadPackage(["numpy", "sympy"]);

    progress.value = "Preparing the analysis engine…";
    await py.runPythonAsync(analysisPy);

    status.value = "ready";
    progress.value = "";

    return {
      py,
      find_critical_points: py.globals.get("find_critical_points"),
      sample_function: py.globals.get("sample_function"),
    };
  })();

  loadPromise.catch((e) => {
    status.value = "error";
    progress.value = "";
    error.value = String(e);
  });

  return loadPromise;
}

export function usePyodide() {
  return { ready: loadPromise ?? startLoad(), status, progress, error, startLoad };
}