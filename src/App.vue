<template>
  <LoadingScreen />

  <div class="page">
    <header class="site-head">
      <div class="brand">
        <h1>Local Extremum Finder</h1>
        <p class="tagline">
          Computes and visualizes gradients, Hessians and critical points locally.
        </p>
      </div>
    </header>

    <main class="layout">
      <div class="col col-input">
        <PythonLayer />
        <PlotSettings />
        <AnalysisPanel />
        <SyntaxHelp />
      </div>
      <div class="col col-scene">
        <TheScene />
      </div>
    </main>

    <footer class="site-foot">
      <p>
        Click on any marked point or the surface itself to inspect it. Some functions such as $sin(x^y)$ may not be calculated as their solution is too complex. They may, in return, still be plotted.
      </p>
    </footer>
  </div>
</template>

<script setup>
import LoadingScreen from "./components/LoadingScreen.vue";
import PythonLayer from "./components/PythonLayer.vue";
import PlotSettings from "./components/PlotSettings.vue";
import AnalysisPanel from "./components/AnalysisPanel.vue";
import SyntaxHelp from "./components/SyntaxHelp.vue";
import TheScene from "./components/TheScene.vue";
</script>

<style scoped>
.page {
  max-width: 1280px;
  margin: 0 auto;
  padding: 24px clamp(16px, 4vw, 40px) 40px;
  display: flex;
  flex-direction: column;
  gap: 24px;
  min-height: 100svh;
  box-sizing: border-box;
}

/* --- header --- */
.site-head {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--border);
}

.brand h1 {
  margin: 0;
  font-size: clamp(28px, 4vw, 40px);
  font-weight: 650;
  letter-spacing: -0.03em;
  color: var(--text-h);
}

.tagline {
  margin: 6px 0 0;
  font-size: 14.5px;
  max-width: 52ch;
  color: var(--text);
}

.stack-note {
  font-size: 12.5px;
  white-space: nowrap;
}

/* main layout - small screens first, big ones second */
.layout {
  display: grid;
  gap: 24px;
  grid-template-areas: "scene" "input";
  align-items: start;
}

/* min-width: 0 on BOTH columns — without it, long math/monospace content
   forces the grid wider than the viewport and nothing shrinks. */
.col {
  min-width: 0;
}

.col-scene {
  grid-area: scene;
}

.col-input {
  grid-area: input;
  display: grid;
  gap: 24px;
}

@media (min-width: 960px) {
  .layout {
    grid-template-columns: minmax(360px, 5fr) minmax(0, 7fr);
    grid-template-areas: "input scene";
  }

  .col-scene {
    position: sticky;
    top: 16px;   /* the plot stays visible while you scroll the steps */
  }
}

/* footer */
.site-foot {
  border-top: 1px solid var(--border);
  padding-top: 16px;
}

.site-foot p {
  margin: 0;
  font-size: 12.5px;
  color: var(--text);
}
</style>