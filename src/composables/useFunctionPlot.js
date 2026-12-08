import { onUnmounted } from "vue";
import * as THREE from "three";

const cssColor = (name, fallback) => {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
};

export function useFunctionPlot(scene) {
  // everything currently added — for disposal
  let plotted = [];
  // main interactive objects only (no wireframe) — for raycasting
  const pickables = [];

  // themed gradient: low heights → high heights
  const lowColor = new THREE.Color(cssColor("--plot-low", "#eae4f7"));
  const highColor = new THREE.Color(cssColor("--plot-high", "#6d28d9"));
  const wireColor = new THREE.Color(cssColor("--grid-strong", "#c9c4b4"));

  const clear = () => {
    plotted.forEach((obj) => {
      scene.remove(obj);
      obj.geometry.dispose();
      obj.material.dispose();
    });
    plotted = [];
    pickables.length = 0;
  };

  // 1 variable means a line
  const plotCurve = (points) => {
    // drop nulls (singularities) BEFORE building the buffer
    const valid = points.filter(([, f]) => f !== null && Number.isFinite(f));
    const n = valid.length;
    if (!n) return;

    let lo = Infinity, hi = -Infinity;
    valid.forEach(([, f]) => { if (f < lo) lo = f; if (f > hi) hi = f; });
    const span = (hi - lo) || 1;

    const positions = new Float32Array(n * 3);
    const colors = new Float32Array(n * 3);
    const c = new THREE.Color();

    valid.forEach(([x, f], i) => {
      positions[i * 3 + 0] = x;
      positions[i * 3 + 1] = f;   // height (Three.js Y is up)
      positions[i * 3 + 2] = 0;   // flat — curve lies in the x/f plane
      c.copy(lowColor).lerp(highColor, (f - lo) / span);
      colors[i * 3 + 0] = c.r;
      colors[i * 3 + 1] = c.g;
      colors[i * 3 + 2] = c.b;
    });

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));

    const line = new THREE.Line(
      geometry,
      new THREE.LineBasicMaterial({ vertexColors: true })
    );
    line.userData = { type: "curve" };
    scene.add(line);
    plotted.push(line);
    pickables.push(line);
  };

  // 2 variables means a mesh
  const plotSurface = ({ nx, ny, x, y, z }) => {
    const count = nx * ny;
    const positions = new Float32Array(count * 3);
    const colors = new Float32Array(count * 3);
    const finite = new Array(count);

    let lo = Infinity, hi = -Infinity;
    for (let i = 0; i < count; i++) {
      finite[i] = z[i] !== null && Number.isFinite(z[i]);
      if (finite[i]) {
        if (z[i] < lo) lo = z[i];
        if (z[i] > hi) hi = z[i];
      }
    }
    const span = (hi - lo) || 1;

    const c = new THREE.Color();
    for (let i = 0; i < count; i++) {
      positions[i * 3 + 0] = x[i];
      positions[i * 3 + 1] = z[i];   // f(x,y) is the height
      positions[i * 3 + 2] = y[i];   // math y means Three.js z
      const t = finite[i] ? (z[i] - lo) / span : 0;
      c.copy(lowColor).lerp(highColor, t);
      colors[i * 3 + 0] = c.r;
      colors[i * 3 + 1] = c.g;
      colors[i * 3 + 2] = c.b;
    }

    // triangulate the grid, skipping quads that touch a singularity
    const indices = [];
    for (let iy = 0; iy < ny - 1; iy++) {
      for (let ix = 0; ix < nx - 1; ix++) {
        const a = iy * nx + ix;
        const b = a + 1;
        const cc = a + nx;
        const d = cc + 1;
        if (finite[a] && finite[b] && finite[cc] && finite[d]) {
          indices.push(a, cc, b,  b, cc, d);
        }
      }
    }
    if (!indices.length) return;

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));
    geometry.setIndex(indices);
    geometry.computeVertexNormals();

    const mesh = new THREE.Mesh(
      geometry,
      new THREE.MeshStandardMaterial({
        vertexColors: true,
        side: THREE.DoubleSide,
        roughness: 0.9,
        metalness: 0,
      })
    );
    mesh.userData = { type: "surface" };

    // subtle graph paper overlay
    const wire = new THREE.Mesh(
      geometry,
      new THREE.MeshBasicMaterial({
        wireframe: true,
        color: wireColor,
        transparent: true,
        opacity: 0.16,
      })
    );
    wire.userData = { type: "wire" };

    scene.add(mesh, wire);
    plotted.push(mesh, wire);
    pickables.push(mesh);
  };

  const plot = (data) => {
    clear();
    if (data.type === "curve") plotCurve(data.points);
    else if (data.type === "surface") plotSurface(data);
  };

  onUnmounted(clear);
  return { plot, clear, pickables };
}