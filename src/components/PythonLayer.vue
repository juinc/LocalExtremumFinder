<script setup>
import { computed } from "vue";
import { usePyodide } from "@/composables/usePyodide.js";
import { useAnalysisRunner } from "@/composables/useAnalysisRunner.js";
import { useSharedInstances } from "@/composables/useSharedInstances.js";

const { status } = usePyodide();
const { targetFunction, targetVariable, isComputing, variables, runPython } =
  useAnalysisRunner();
const { expression, errorMessage } = useSharedInstances();

const varsLabel = computed(() => variables.value.join(", ") || "…");

const EXAMPLES = [
  { label: "x² + y²", fn: "x**2 + y**2", vars: "x, y" },
  { label: "x² − y²", fn: "x**2 - y**2", vars: "x, y" },
  { label: "sin(x)·cos(y)", fn: "sin(x)*cos(y)", vars: "x, y" },
  { label: "x³ − 3x", fn: "x**3 - 3*x", vars: "x" },
  { label: "x² + y² + z²", fn: "x**2 + y**2 + z**2", vars: "x, y, z" },
];

function applyExample(ex) {
  targetFunction.value = ex.fn;
  targetVariable.value = ex.vars;
  runPython();
}
</script>

<template>
  <section class="panel" aria-label="Function input">
    <div class="panel-head">
      <h2>Function</h2>
      <span class="mono dim" v-if="expression">f = {{ expression }}</span>
    </div>

    <form class="fields" @submit.prevent="runPython">
      <label class="field">
        <span>f(<var>{{ varsLabel }}</var>) =</span>
        <input
          v-model="targetFunction"
          placeholder="x**2 + y**2"
          autocomplete="off"
          spellcheck="false"
          aria-label="Function expression"
        />
      </label>

      <label class="field field-vars">
        <span>Variables</span>
        <input
          v-model="targetVariable"
          placeholder="x, y"
          autocomplete="off"
          spellcheck="false"
          aria-label="Variable names, comma separated"
        />
      </label>

      <button
        class="btn primary"
        type="submit"
        :disabled="isComputing || status !== 'ready'"
      >
        {{ isComputing ? "Computing…" : "Analyze" }}
      </button>
    </form>

    <div class="examples" aria-label="Example functions">
      <span class="dim examples-label">Try:</span>
      <button
        v-for="ex in EXAMPLES"
        :key="ex.fn"
        type="button"
        class="chip"
        @click="applyExample(ex)"
      >
        {{ ex.label }}
      </button>
    </div>

    <p v-if="errorMessage" class="error" role="alert">⚠️ {{ errorMessage }}</p>
  </section>
</template>