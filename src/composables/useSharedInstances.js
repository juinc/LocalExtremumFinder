import { ref } from "vue";

const expression = ref("");        // pretty form of the last solved function
const plotData = ref(null);        // parsed JSON: {type: "curve"|"surface", ...}
const criticalPoints = ref([]);    // [{x, y?, z, kind}, ...] — standardized keys
const analysis = ref(null);        // full step-by-step payload from Python
const selectedPoint = ref(null);   // click-inspector state
const pyodideStatus = ref("idle"); // "idle" | "loading" | "ready" | "error"
const errorMessage = ref(null);

// plot tweaking
const plotSettings = ref({
  xMin: -5,
  xMax: 5,
  yMin: -5,
  yMax: 5,
  resolution: 60,
  canvasHeight: 440, 
});

export function useSharedInstances() {
  return {
    expression,
    plotData,
    criticalPoints,
    analysis,
    selectedPoint,
    pyodideStatus,
    errorMessage,
    plotSettings,
  };
}