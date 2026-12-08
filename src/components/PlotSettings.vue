<script setup>
import { useAnalysisRunner } from "@/composables/useAnalysisRunner.js";
import { useSharedInstances } from "@/composables/useSharedInstances.js";

const { plotSettings, plotData } = useSharedInstances();
const { variables } = useAnalysisRunner();
</script>

<template>
  <section class="panel" aria-label="Plot settings">
    <div class="panel-head">
      <h2>Plot settings</h2>
      <span class="dim hint">changes re-apply automatically</span>
    </div>

    <!-- 3+ variables: solved but can't be plotted -->
    <p v-if="variables.length > 2" class="notice" role="status">
      {{ variables.length }} variables declared — the function will be
      <strong>solved and fully analyzed</strong>, but not plotted.
      Plotting supports 1 or 2 variables.
    </p>

    <template v-else>
      <!-- plot ranges -->
      <div class="settings-grid">
        <label class="setting">
          <span>x min</span>
          <input type="number" step="0.5" v-model.number="plotSettings.xMin" />
        </label>
        <label class="setting">
          <span>x max</span>
          <input type="number" step="0.5" v-model.number="plotSettings.xMax" />
        </label>
        <label class="setting">
          <span>y min</span>
          <input type="number" step="0.5" v-model.number="plotSettings.yMin" />
        </label>
        <label class="setting">
          <span>y max</span>
          <input type="number" step="0.5" v-model.number="plotSettings.yMax" />
        </label>
      </div>

      <!-- resolution -->
      <div class="range-row">
        <span class="range-label">Resolution</span>
        <input
          type="range"
          min="20"
          max="120"
          step="5"
          v-model.number="plotSettings.resolution"
        />
        <span class="range-val mono">{{ plotSettings.resolution }}</span>
      </div>
    </template>

    <!-- canvas height -->
    <div class="range-row">
      <span class="range-label">Canvas height</span>
      <input
        type="range"
        min="300"
        max="800"
        step="20"
        v-model.number="plotSettings.canvasHeight"
      />
      <span class="range-val mono">{{ plotSettings.canvasHeight }}px</span>
    </div>

    <p v-if="plotData?.type === 'none' && plotData?.plot_note" class="notice" role="status">
      {{ plotData.plot_note }}
    </p>
  </section>
</template>

<style scoped>
.hint {
  font-size: 12.5px;
}

.notice {
  margin: 0;
  padding: 10px 12px;
  border-radius: 8px;
  background: var(--accent-soft);
  color: var(--text-h);
  font-size: 13px;
}

/* range inputs */
.settings-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(110px, 1fr));
  gap: 10px;
}

.setting {
  display: grid;
  gap: 4px;
  font-size: 12px;
  font-weight: 600;
  color: var(--text);
}

.setting input {
  font: 14px var(--mono);
  padding: 7px 9px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--code-bg);
  color: var(--text-h);
  width: 100%;
  box-sizing: border-box;
}

.setting input:focus {
  outline: none;
  border-color: var(--accent);
}

/* slider rows */
.range-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
}

.range-label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
  min-width: 96px;
}

.range-row input[type="range"] {
  flex: 1;
  accent-color: var(--accent);
  min-width: 0;
}

.range-val {
  font-size: 12.5px;
  color: var(--text-h);
  min-width: 4ch;
  text-align: right;
}
</style>