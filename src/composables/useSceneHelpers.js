import { ref, watch } from "vue";
import * as THREE from "three";

function makeLabel(text, colorHex) {
  const canvas = document.createElement("canvas");
  canvas.width = 128;
  canvas.height = 128;
  const ctx = canvas.getContext("2d");
  ctx.font = "bold 80px Inter, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillStyle = colorHex;
  ctx.fillText(text, 64, 64);

  const texture = new THREE.CanvasTexture(canvas);
  const sprite = new THREE.Sprite(
    new THREE.SpriteMaterial({ map: texture, depthTest: false })
  );
  sprite.scale.set(0.5, 0.5, 1);
  sprite.renderOrder = 1;
  return sprite;
}

export function useSceneHelpers(
  scene,
  { gridSize = 12, gridDivisions = 12, axisLength = 5.5 } = {}
) {
  const showGrid = ref(true);
  const showAxes = ref(true);

  const cssVar = (name, fallback) =>
    getComputedStyle(document.documentElement).getPropertyValue(name).trim() ||
    fallback;

  const gridColor = new THREE.Color(cssVar("--grid", "#e7e4da"));
  const centerColor = new THREE.Color(cssVar("--grid-strong", "#c9c4b4"));

  // grid
  const grid = new THREE.GridHelper(gridSize, gridDivisions, centerColor, gridColor);
  grid.material.transparent = true;
  grid.material.opacity = 0.55;
  grid.material.depthWrite = false;   // never occludes the axes or the plot
  grid.renderOrder = -1;              // drawn first, everything paints over it
  scene.add(grid);

  // axes
  const AXIS_LIFT = 0.02;    // enough to clear the grid, invisible to the eye
  const RADIUS = 0.035;      // axis thickness
  const TIP_LEN = 0.35;
  const TIP_R = 0.09;

  const axisGroup = new THREE.Group();
  axisGroup.position.y = AXIS_LIFT;   // THE overlap fix
  scene.add(axisGroup);

  function makeAxis(dir, colorHex, length) {
    const g = new THREE.Group();
    const mat = new THREE.MeshBasicMaterial({ color: colorHex });

    const shaftLen = length - TIP_LEN;
    const shaft = new THREE.Mesh(
      new THREE.CylinderGeometry(RADIUS, RADIUS, shaftLen, 12),
      mat
    );

    if (dir === "x") shaft.rotation.z = -Math.PI / 2;
    if (dir === "z") shaft.rotation.x = Math.PI / 2;
  
    const tip = new THREE.Mesh(
      new THREE.ConeGeometry(TIP_R, TIP_LEN, 12),
      mat
    );
    if (dir === "x") tip.rotation.z = -Math.PI / 2;
    if (dir === "z") tip.rotation.x = Math.PI / 2;

    // place shaft centered, tip at the end
    if (dir === "x") {
      shaft.position.x = shaftLen / 2;
      tip.position.x = shaftLen + TIP_LEN / 2;
    } else if (dir === "z") {
      shaft.position.z = shaftLen / 2;
      tip.position.z = shaftLen + TIP_LEN / 2;
    } else {
      shaft.position.y = shaftLen / 2;
      tip.position.y = shaftLen + TIP_LEN / 2;
    }

    g.add(shaft, tip);
    return g;
  }

  const labelOffset = axisLength + 0.35;

  const lx = makeLabel("Ox", cssVar("--axis-x", "#b45309"));
  lx.position.set(labelOffset, 0, 0);

  const ly = makeLabel("Oy", cssVar("--axis-f", "#7c3aed"));
  ly.position.set(0, labelOffset, 0);

  const lz = makeLabel("Oz", cssVar("--axis-y", "#0e7490"));
  lz.position.set(0, 0, labelOffset);

  axisGroup.add(lx, ly, lz);

  axisGroup.add(makeAxis("x", cssVar("--axis-x", "#b45309"), axisLength));
  axisGroup.add(makeAxis("y", cssVar("--axis-f", "#7c3aed"), axisLength));
  axisGroup.add(makeAxis("z", cssVar("--axis-y", "#0e7490"), axisLength));

  const applyVisibility = () => {
    grid.visible = showGrid.value;
    axisGroup.visible = showAxes.value;
  };
  watch(showGrid, applyVisibility, { immediate: true });
  watch(showAxes, applyVisibility, { immediate: true });

  function dispose() {
    scene.remove(grid, axisGroup);
    grid.geometry?.dispose?.();
    grid.material.dispose();
    axisGroup.traverse((o) => {
      if (o.geometry) o.geometry.dispose();
      if (o.material) o.material.dispose();
    });
  }

  return { showGrid, showAxes, dispose };
}