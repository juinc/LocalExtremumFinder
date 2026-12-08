<script setup>
import { computed } from "vue";
import { useSharedInstances } from "@/composables/useSharedInstances.js";

const { selectedPoint, analysis } = useSharedInstances();

const fmt = (n) =>
  typeof n === "number" && Number.isFinite(n)
    ? String(Number(n.toFixed(3)))
    : "—";

const isMarker = computed(() => selectedPoint.value?.source === "marker");

const record = computed(() => {
  const p = selectedPoint.value;
  if (p?.source !== "marker") return null;
  return analysis.value?.critical_points?.[p.id] ?? null;
});

const title = computed(() => {
  const p = selectedPoint.value;
  if (!p) return "";
  if (p.source === "surface") return "Point on surface";
  if (p.source === "curve") return "Point on curve";
  return "Critical point";
});

const coords = computed(() => {
  const p = selectedPoint.value;
  if (!p) return "";
  if (p.source === "surface") return `x = ${fmt(p.x)},  y = ${fmt(p.y)}`;
  if (p.source === "curve") return `x = ${fmt(p.x)}`;
  return p.y !== undefined
    ? `x = ${fmt(p.x)},  y = ${fmt(p.y)}`
    : `x = ${fmt(p.x)}`;
});

const value = computed(() => {
  const p = selectedPoint.value;
  if (!p) return "";
  return fmt(p.source === "marker" ? p.z : p.f);
});

const nearest = computed(() => selectedPoint.value?.nearest ?? null);

const nearestCoords = computed(() => {
  const n = nearest.value;
  if (!n) return "";
  return n.y !== undefined
    ? `(${fmt(n.x)}, ${fmt(n.y)})`
    : `(${fmt(n.x)})`;
});
</script>

<template>
  <Transition name="pop">
    <div
      v-if="selectedPoint"
      class="point-card"
      role="status"
      aria-label="Selected point details"
    >
      <button
        class="point-close"
        aria-label="Close point details"
        @click="selectedPoint = null"
      >
        ✕
      </button>

      <p class="point-title">{{ title }}</p>

      <!-- classification: minimum, saddle or maximum -->
      <p v-if="isMarker && selectedPoint.kind" class="point-kind">
        <span class="descriptor" :data-kind="selectedPoint.kind">{{ selectedPoint.kind }}</span>
      </p>

      <p class="mono point-line">{{ coords }}</p>
      <p class="mono point-line">
        {{ selectedPoint.source === "curve" ? "f(x)" : "f(x, y)" }} = {{ value }}
      </p>

      <!-- eigen-data -->
      <template v-if="record">
        <p class="mono point-line small">λ = {{ record.eigenvalues.join(", ") }}</p>
        <p class="mono point-line small">det H = {{ record.determinant }}</p>
      </template>

      <p v-if="nearest" class="point-near">
        Near
        <span class="descriptor" :data-kind="nearest.kind">{{ nearest.kind }}</span>
        <span class="mono small"> at {{ nearestCoords }}</span>
      </p>
    </div>
  </Transition>
</template>

<style scoped>
.point-card {
  position: absolute;
  top: 12px;
  right: 12px;
  min-width: 190px;
  max-width: 240px;
  padding: 12px 14px;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: var(--shadow);
  display: grid;
  gap: 4px;
}

.point-close {
  position: absolute;
  top: 6px;
  right: 6px;
  border: 0;
  background: none;
  color: var(--text);
  font-size: 13px;
  cursor: pointer;
  padding: 4px 6px;
  border-radius: 6px;
}

.point-close:hover {
  background: var(--code-bg);
  color: var(--text-h);
}

.point-title {
  font-weight: 600;
  font-size: 13px;
  color: var(--text-h);
  margin: 0;
  padding-right: 18px;
}

.point-kind {
  margin: 2px 0;
}

.point-line {
  margin: 0;
  font-size: 13px;
  color: var(--text-h);
  overflow-wrap: anywhere;
}

.small {
  font-size: 12px;
  color: var(--text);
}

.point-near {
  margin: 6px 0 0;
  font-size: 12.5px;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}

.pop-enter-active,
.pop-leave-active {
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.pop-enter-from,
.pop-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>