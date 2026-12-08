<script setup>
import { ref, computed } from "vue";
import { usePyodide } from "@/composables/usePyodide.js";

const { status, progress, error } = usePyodide();
const dismissed = ref(false);

const STAGES = [
  ["Fetching the Python runtime", 12],
  ["Loading NumPy & SymPy", 45],
  ["Preparing the analysis engine", 82],
];

const pct = computed(() => {
  if (status.value === "ready") return 100;
  const hit = STAGES.find(([msg]) => progress.value.startsWith(msg));
  return hit ? hit[1] : 8;
});

const visible = computed(() => !dismissed.value && status.value !== "ready");
</script>

<template>
  <Transition name="fade">
    <div v-if="visible" class="loading-screen" role="status" aria-live="polite">
      <div class="loading-box">
        <h1 class="loading-title">Local Extremum Finder</h1>
        <p class="loading-sub">
          Visual explorer for gradients, Hessians and critical points - representing local extrema.
        </p>

        <div class="loading-track" aria-hidden="true">
          <div class="loading-fill" :style="{ width: pct + '%' }"></div>
        </div>

        <p class="loading-msg">
          {{
            status === "error"
              ? "Something went wrong while loading Python."
              : progress || "Starting…"
          }}
        </p>
        <p v-if="error" class="loading-error">{{ error }}</p>

        <button v-if="status === 'error'" class="btn" @click="dismissed = true">
          Continue anyway
        </button>
      </div>
    </div>
  </Transition>
</template>

<style scoped>
.loading-screen {
  position: fixed;
  inset: 0;
  z-index: 100;
  display: grid;
  place-items: center;
  background: var(--bg);
  padding: 24px;
}

.loading-box {
  max-width: 420px;
  text-align: center;
  display: grid;
  gap: 10px;
  justify-items: center;
}

.loading-kicker {
  margin: 0;
  font-size: 12px;
  font-weight: 600;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  color: var(--accent);
}

.loading-title {
  margin: 0;
  font-size: clamp(32px, 6vw, 44px);
  font-weight: 650;
  letter-spacing: -0.03em;
  line-height:1em;
  color: var(--text-h);
}

.loading-sub {
  margin: 0;
  font-size: 14.5px;
  color: var(--text);
}

.loading-track {
  width: min(280px, 70vw);
  height: 4px;
  margin-top: 14px;
  border-radius: 999px;
  background: var(--border);
  overflow: hidden;
}

.loading-fill {
  height: 100%;
  border-radius: inherit;
  background: var(--accent);
  transition: width 0.6s ease;
}

.loading-msg {
  margin: 8px 0 0;
  font-size: 13.5px;
  color: var(--text);
}

.loading-error {
  margin: 0;
  font-size: 12.5px;
  color: var(--error);
  overflow-wrap: anywhere;
  max-width: 100%;
}

/* enter/leave */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.4s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>