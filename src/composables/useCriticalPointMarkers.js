import { onUnmounted } from "vue";
import * as THREE from "three";

const cssColor = (name, fallback) => {
  const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return v || fallback;
};

export function useCriticalPointMarkers(scene) {
  let markers = [];

  const colorFor = (kind) =>
    cssColor(
      {
        "local minimum": "--marker-min",
        "local maximum": "--marker-max",
        "saddle point": "--marker-saddle",
      }[kind] ?? "--marker-unknown",
      "#94a3b8"
    );

  const clear = () => {
    markers.forEach((m) => {
      scene.remove(m);
      m.geometry.dispose();
      m.material.dispose();
    });
    markers = [];
  };

  // points: [{x, y?, z, kind}, ...] — y absent for 1-variable functions
  const update = (points) => {
    clear();
    points.forEach((p, i) => {
      const color = new THREE.Color(colorFor(p.kind));
      const sphere = new THREE.Mesh(
        new THREE.SphereGeometry(0.17, 24, 16),
        new THREE.MeshStandardMaterial({
          color,
          roughness: 0.35,
          emissive: color,
          emissiveIntensity: 0.2,
        })
      );
      // math (x, y, f) → three (x, f, y)
      sphere.position.set(p.x, p.z ?? 0, p.y ?? 0);
      sphere.userData = { type: "marker", id: i, ...p };
      scene.add(sphere);
      markers.push(sphere);
    });
  };

  // highlight the marker matching the store's selection (id = -1 means none)
  const setSelected = (id) => {
    markers.forEach((m) => (m.userData.selected = m.userData.id === id));
  };

  const pulse = (t, enabled = true) => {
    if (!enabled) {
      markers.forEach((m) => m.scale.setScalar(m.userData.selected ? 1.35 : 1));
      return;
    }
    markers.forEach((m) => {
      const base = m.userData.selected ? 1.35 : 1;
      m.scale.setScalar(base * (1 + 0.07 * Math.sin(t * 2.2 + m.userData.id)));
    });
  };

  onUnmounted(clear);
  return { update, clear, markers, setSelected, pulse };
}