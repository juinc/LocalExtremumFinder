<script setup>
import { useSharedInstances } from "@/composables/useSharedInstances.js";
import Latex from "@/components/Latex.vue";

const { analysis, criticalPoints, selectedPoint } = useSharedInstances();

const pointLabel = (cp) =>
  Object.entries(cp.point_display)
    .map(([k, v]) => `${k} = ${v}`)
    .join(", ");

function selectPoint(i) {
  const cp = criticalPoints.value[i];
  if (!cp) return;
  selectedPoint.value = { source: "marker", id: i, ...cp };
}

const isActive = (i) =>
  selectedPoint.value?.source === "marker" && selectedPoint.value.id === i;
</script>

<template>
  <section class="panel analysis" aria-label="Step-by-step analysis">
    <div class="panel-head">
      <h2>Analysis</h2>
      <span v-if="analysis?.ok" class="mono dim">
        {{ analysis.variables.length }} variable{{ analysis.variables.length > 1 ? "s" : "" }}
      </span>
    </div>

    <p v-if="!analysis" class="empty">
      Run a function to see the full calculation, step by step.
    </p>

    <template v-else-if="analysis.ok">
      <ol class="steps">
        <li v-for="(step, i) in analysis.steps" :key="step.id" class="step">
          <span class="step-num" aria-hidden="true">{{ i + 1 }}</span>
          <div class="step-body">
            <h3>{{ step.title }}</h3>
            <p v-if="step.body">{{ step.body }}</p>

            <div v-if="step.body_latex" class="math-scroll">
              <Latex :tex="step.body_latex" display />
            </div>

            <ul v-if="step.items" class="step-items">
              <li v-for="(item, k) in step.items" :key="k">
                <Latex v-if="item.latex" :tex="item.latex" />
                <template v-else>{{ item.text }}</template>
              </li>
            </ul>

            <div v-if="step.matrix_latex" class="math-scroll">
              <Latex :tex="step.matrix_latex" display />
            </div>
            <div
              v-else-if="step.matrix"
              class="matrix"
              role="img"
              :aria-label="step.title + ' matrix'"
            >
              <div v-for="(row, r) in step.matrix" :key="r" class="matrix-row">
                <span v-for="(cell, c) in row" :key="c" class="mono">{{ cell }}</span>
              </div>
            </div>
          </div>
        </li>
      </ol>

      <div v-if="analysis.critical_points.length" class="points">
        <h3>Critical points</h3>
        <button
          v-for="(cp, i) in analysis.critical_points"
          :key="i"
          type="button"
          class="point-row"
          :class="{ active: isActive(i) }"
          :aria-pressed="isActive(i)"
          @click="selectPoint(i)"
        >
          <span class="descriptor" :data-kind="cp.classification">{{ cp.classification }}</span>
          <Latex v-if="cp.point_latex" :tex="cp.point_latex" />
          <span v-else class="mono">({{ pointLabel(cp) }})</span>

          <details @click.stop>
            <summary>Eigen-data</summary>
            <div v-if="cp.hessian_at_latex" class="math-scroll">
              <Latex :tex="cp.hessian_at_latex" display />
            </div>
            <p class="mono small">λ = {{ cp.eigenvalues.join(", ") }}</p>
            <p class="mono small">det H = {{ cp.determinant }}</p>
            <ul v-if="cp.eigenvectors_latex && cp.eigenvectors_latex.length" class="step-items">
              <li v-for="(vec, k) in cp.eigenvectors_latex" :key="k">
                <Latex :tex="vec" />
              </li>
            </ul>
          </details>
        </button>
      </div>

      <p v-if="analysis.warning" class="warning" role="status">⚠️ {{ analysis.warning }}</p>
    </template>

    <p v-else class="error" role="alert">⚠️ {{ analysis.error }}</p>
  </section>
</template>

<style scoped>
.analysis {
  display: grid;
  gap: 16px;
  align-content: start;
}

.empty {
  color: var(--text);
  font-size: 14px;
  margin: 0;
}

/* step timeline */
.steps {
  list-style: none;
  margin: 0;
  padding: 0;
}

.step {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr);
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px dashed var(--border);
}

.step:last-child {
  border-bottom: 0;
}

.step-num {
  width: 26px;
  height: 26px;
  margin-top: 2px;
  border-radius: 50%;
  background: var(--accent-soft);
  color: var(--accent);
  font-weight: 700;
  font-size: 13px;
  display: grid;
  place-items: center;
}

.step-body {
  display: grid;
  gap: 6px;
  min-width: 0;
}

.step-body h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-h);
}

.step-body p {
  margin: 0;
  font-size: 13.5px;
  color: var(--text);
}

.step-items {
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 6px;
}

.step-items li {
  font-size: 14px;
  color: var(--text-h);
  min-width: 0;
}

/* matrices (text fallback) */
.matrix {
  display: inline-grid;
  gap: 3px 14px;
  background: var(--code-bg);
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 10px 14px;
  margin-top: 4px;
  justify-content: start;
  overflow-x: auto;
  max-width: 100%;
}

.matrix-row {
  display: flex;
  gap: 14px;
  justify-content: space-between;
}

.matrix-row span {
  font-size: 13.5px;
  color: var(--text-h);
  min-width: 2ch;
}

/* critical point rows */
.points {
  display: grid;
  gap: 8px;
}

.points h3 {
  margin: 0;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-h);
}

.point-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--bg-soft);
  cursor: pointer;
  font: inherit;
  color: var(--text-h);
  text-align: left;
  transition: border-color 0.15s ease, background 0.15s ease;
}

.point-row:hover {
  border-color: var(--accent-border);
}

.point-row:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.point-row.active {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.point-row .mono {
  font-size: 13.5px;
  overflow-wrap: anywhere;
}

/* collapsible eigen-data */
details {
  width: 100%;
  margin-top: 4px;
}

summary {
  font-size: 12.5px;
  color: var(--accent);
  cursor: pointer;
  user-select: none;
  list-style: none;
}

summary::before {
  content: "+";
  display: inline-block;
  margin-right: 6px;
  font-weight: 700;
  transition: transform 0.15s ease;
}

details[open] summary::before {
  transform: rotate(45deg);
}

summary:focus-visible {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
  border-radius: 4px;
}

details p {
  margin: 4px 0 0;
  color: var(--text-h);
}

.small {
  font-size: 12.5px;
}

.warning {
  margin: 0;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--marker-saddle-soft);
  color: var(--text-h);
  font-size: 13.5px;
}

.error {
  margin: 0;
  color: var(--error);
  font-size: 13.5px;
}
</style>