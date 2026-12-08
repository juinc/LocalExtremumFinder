<template>
  <section class="scene-card" aria-label="Interactive 3D plot">
    <div
      ref="container"
      class="canvas-host"
      :style="{ height: plotSettings.canvasHeight + 'px' }"
      role="img"
      aria-label="Interactive 3D plot. Drag to rotate, scroll or pinch to zoom, click a marked point or the surface for details."
    ></div>

    <PointInfoCard />

    <!-- analysis-only mode: explain instead of showing an empty canvas -->
    <div
      v-if="plotData && plotData.type === 'none'"
      class="empty-state"
      role="status"
    >
      <p class="empty-title">Analysis only</p>
      <p class="empty-note">
        {{ plotData.plot_note || "Plotting supports 1 or 2 variables." }}
      </p>
      <p class="empty-note dim">The full step-by-step solution is in the Analysis panel.</p>
    </div>

    <div class="scene-controls">
      <button class="chip glass" type="button" @click="orbit?.toggle()">
        {{ orbit?.isEnabled.value ? "Pause camera" : "Resume camera" }}
      </button>
      <button
        class="chip glass"
        :class="{ on: helpers?.showGrid.value }"
        type="button"
        @click="helpers && (helpers.showGrid.value = !helpers.showGrid.value)"
        :aria-pressed="!!helpers?.showGrid.value"
      >
        Grid
      </button>
      <button
        class="chip glass"
        :class="{ on: helpers?.showAxes.value }"
        type="button"
        @click="helpers && (helpers.showAxes.value = !helpers.showAxes.value)"
        :aria-pressed="!!helpers?.showAxes.value"
      >
        Axes
      </button>
      <button class="chip glass" type="button" @click="fitCamera()">Recenter</button>
    </div>
  </section>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from "vue";
import * as THREE from "three";
import { useOrbitControls } from "@/composables/useOrbitControls.js";
import { useSceneHelpers } from "@/composables/useSceneHelpers.js";
import { useFunctionPlot } from "@/composables/useFunctionPlot.js";
import { useCriticalPointMarkers } from "@/composables/useCriticalPointMarkers.js";
import { useSharedInstances } from "@/composables/useSharedInstances.js";
import PointInfoCard from "@/components/PointInfoCard.vue";

const container = ref(null);
const { plotData, criticalPoints, selectedPoint, plotSettings } =
  useSharedInstances();

let el, renderer, camera, scene, raycaster, pointer, resizeObserver;
let orbit, helpers, plotter, markers;
let animationId = null;
let downAt = null;
const clock = new THREE.Clock();

const reduceMotion =
  typeof matchMedia === "function" &&
  matchMedia("(prefers-reduced-motion: reduce)").matches;

const cssVar = (name, fallback) =>
  getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;

function addLights() {
  const key = new THREE.DirectionalLight(0xffffff, 1.6);
  key.position.set(4, 6, 5);
  scene.add(key);
  const fill = new THREE.DirectionalLight(0xffffff, 0.5);
  fill.position.set(-5, 3, -4);
  scene.add(fill);
  scene.add(new THREE.AmbientLight(0xffffff, 0.55));
}

// fit the camera to plot content and canvas size
function fitCamera() {
  const box = new THREE.Box3();
  const content = [...plotter.pickables, ...markers.markers];
  if (content.length) {
    content.forEach((o) => box.expandByObject(o));
  } else {
    // empty scene (analysis-only mode), so we frame a default region
    box.set(new THREE.Vector3(-5, -2, -5), new THREE.Vector3(5, 5, 5));
  }
  const sphere = box.getBoundingSphere(new THREE.Sphere());
  const radius = Math.max(sphere.radius, 1.5);

  // distance so the content fits BOTH vertically and horizontally —
  // on a narrow phone the horizontal constraint is the binding one
  const fovRad = (camera.fov * Math.PI) / 180;
  const distV = radius / Math.sin(fovRad / 2);
  const distH = radius / (Math.sin(fovRad / 2) * camera.aspect);
  const dist = 1.1 * Math.max(distV, distH, 4);

  // keep the user's viewing direction — only reframe target + distance
  const dir = camera.position.clone().sub(orbit.controls.target).normalize();
  orbit.controls.target.copy(sphere.center);
  camera.position.copy(sphere.center).addScaledVector(dir, dist);
  camera.near = Math.max(dist / 200, 0.01);
  camera.far = dist * 50;
  camera.updateProjectionMatrix();
  orbit.controls.update();
}

// resizing
function resize() {
  const w = el.clientWidth;
  const h = el.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  fitCamera();
}

// nearest declared critical point to a click, within ~1 world unit
function nearestCritical(hit) {
  const pts = criticalPoints.value;
  if (!pts.length) return null;
  let best = null;
  let bestD = Infinity;
  for (const p of pts) {
    const d =
      p.y !== undefined
        ? Math.hypot(p.x - hit.x, p.y - hit.y)
        : Math.abs(p.x - hit.x);
    if (d < bestD) {
      bestD = d;
      best = p;
    }
  }
  return bestD <= 1 ? { ...best, dist: bestD } : null;
}

// separate clicks and drags
function onPointerDown(e) {
  downAt = { x: e.clientX, y: e.clientY };
}

function onPointerUp(e) {
  if (!downAt) return;
  const moved = Math.hypot(e.clientX - downAt.x, e.clientY - downAt.y);
  downAt = null;
  if (moved > 6) return;   // it was an orbit drag, not a click

  const rect = renderer.domElement.getBoundingClientRect();
  pointer.x = ((e.clientX - rect.left) / rect.width) * 2 - 1;
  pointer.y = -((e.clientY - rect.top) / rect.height) * 2 + 1;
  raycaster.setFromCamera(pointer, camera);

  const hits = raycaster.intersectObjects(
    [...plotter.pickables, ...markers.markers],
    false
  );
  if (!hits.length) {
    selectedPoint.value = null;
    return;
  }

  const { object, point } = hits[0];
  const ud = object.userData;

  if (ud.type === "marker") {
    selectedPoint.value = { source: "marker", ...ud };
  } else if (ud.type === "surface") {
    // the mesh IS the graph: intersection height = f(x, y)
    selectedPoint.value = {
      source: "surface",
      x: point.x,
      y: point.z,
      f: point.y,
      nearest: nearestCritical({ x: point.x, y: point.z }),
    };
  } else if (ud.type === "curve") {
    selectedPoint.value = {
      source: "curve",
      x: point.x,
      f: point.y,
      nearest: nearestCritical({ x: point.x }),
    };
  }
}

onMounted(() => {
  el = container.value;

  renderer = new THREE.WebGLRenderer({ antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  el.appendChild(renderer.domElement);

  scene = new THREE.Scene();
  scene.background = new THREE.Color(cssVar("--plot-bg", "#f4f2ec"));

  camera = new THREE.PerspectiveCamera(45, 1, 0.1, 200);
  camera.position.set(7.5, 6, 8.5);

  raycaster = new THREE.Raycaster();
  raycaster.params.Line.threshold = 0.2;
  pointer = new THREE.Vector2();

  orbit = useOrbitControls(camera, renderer.domElement, { enabled: true });
  helpers = useSceneHelpers(scene, { gridSize: 12, gridDivisions: 12, axisLength: 5.5 });
  plotter = useFunctionPlot(scene);
  markers = useCriticalPointMarkers(scene);

  addLights();

  el.addEventListener("pointerdown", onPointerDown);
  el.addEventListener("pointerup", onPointerUp);

  // responsivity
  resizeObserver = new ResizeObserver(resize);
  resizeObserver.observe(el);
  resize();

  // react to data published by the runner — "none" clears the plot
  watch(plotData, (data) => {
    selectedPoint.value = null;
    if (!data || data.type === "none") {
      plotter.clear();
      markers.clear();
    } else {
      plotter.plot(data);
      markers.update(data.critical_points);
    }
    fitCamera();
  }, { immediate: true });

  // two-way selection: canvas click OR analysis-panel click
  watch(
    selectedPoint,
    (p) => markers.setSelected(p?.source === "marker" ? p.id : -1),
    { immediate: true }
  );

  const animate = () => {
    animationId = requestAnimationFrame(animate);
    markers.pulse(clock.getElapsedTime(), !reduceMotion);
    orbit.controls.update();
    renderer.render(scene, camera);
  };
  animate();
});

onUnmounted(() => {
  cancelAnimationFrame(animationId);
  resizeObserver?.disconnect();
  el?.removeEventListener("pointerdown", onPointerDown);
  el?.removeEventListener("pointerup", onPointerUp);
  renderer.dispose();
  renderer.domElement.remove();
});
</script>

<style scoped>
.scene-card {
  position: relative;
  background: var(--bg-soft);
  border: 1px solid var(--border);
  border-radius: 14px;
  overflow: hidden;
}

.canvas-host {
  width: 100%;
  touch-action: none;   /* let OrbitControls own touch gestures */
}

.canvas-host :deep(canvas) {
  display: block;
}

.scene-controls {
  position: absolute;
  top: 12px;
  left: 12px;
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

/* analysis-only mode */
.empty-state {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  justify-items: center;
  gap: 6px;
  text-align: center;
  padding: 24px;
  pointer-events: none; 
}

.empty-title {
  margin: 0;
  font-size: 17px;
  font-weight: 650;
  color: var(--text-h);
}

.empty-note {
  margin: 0;
  font-size: 13.5px;
  color: var(--text);
  max-width: 40ch;
}
</style>