import { ref, computed, watch } from "vue";
import { usePyodide } from "./usePyodide.js";
import { useSharedInstances } from "./useSharedInstances.js";

// module scope: ONE runner for the whole app
const targetFunction = ref("");
const targetVariable = ref("");
const isComputing = ref(false);
const lastRun = ref(null);

export function useAnalysisRunner() {
  const { ready, status, error: pyodideError } = usePyodide();
  const store = useSharedInstances();

  watch(status, (s) => (store.pyodideStatus.value = s), { immediate: true });
  watch(pyodideError, (e) => (store.errorMessage.value = e), { immediate: true });

  // parse "x" or "x, y, z" into a clean array
  const variables = computed(() =>
    targetVariable.value
      .split(",")
      .map((v) => v.trim())
      .filter(Boolean)
  );

  async function runPython() {
    const fn = targetFunction.value.trim();
    const vars = variables.value;
    if (!fn || !vars.length) {
      store.errorMessage.value = "Enter a function and its variables first.";
      return;
    }

    isComputing.value = true;
    store.errorMessage.value = null;
    try {
      const py = await ready;
      const s = store.plotSettings.value;

      // guard against inverted ranges
      const xMin = Math.min(s.xMin, s.xMax);
      const xMax = Math.max(s.xMin, s.xMax);
      const yMin = Math.min(s.yMin, s.yMax);
      const yMax = Math.max(s.yMin, s.yMax);

      const rawJson = py.sample_function(
        fn,
        vars,
        xMin, xMax,
        yMin, yMax,
        s.resolution
      );
      const data = JSON.parse(rawJson);

      if (!data.ok) {
        store.errorMessage.value = data.error;
        return;
      }

      store.expression.value = data.expression;
      store.plotData.value = data;
      store.criticalPoints.value = data.critical_points;
      store.analysis.value = data.analysis;
      lastRun.value = { fn, vars: vars.join(", ") };
    } catch (err) {
      store.errorMessage.value = String(err);
    } finally {
      isComputing.value = false;
    }
  }

  // live tweaking with debounce
  let rerunTimer = null;
  watch(
    store.plotSettings,
    () => {
      if (status.value !== "ready" || isComputing.value) return;
      if (!lastRun.value) return;
      if (lastRun.value.fn !== targetFunction.value.trim()) return;
      if (lastRun.value.vars !== variables.value.join(", ")) return;
      clearTimeout(rerunTimer);
      rerunTimer = setTimeout(runPython, 400);
    },
    { deep: true }
  );

  return {
    targetFunction,
    targetVariable,
    isComputing,
    variables,
    runPython,
  };
}