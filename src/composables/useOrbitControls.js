import { ref, watch, onMounted, onUnmounted } from 'vue'
import { OrbitControls } from 'three/examples/jsm/Addons.js'

export function useOrbitControls(camera, domElement, {enabled = true} = {}){
  const controls = new OrbitControls(camera, domElement);

  const isEnabled = ref(enabled);
  controls.enabled = isEnabled.value;

  watch(isEnabled, (v) => (controls.enabled = v));

  const toggle = () => (isEnabled.value = !isEnabled.value);
  const enable = () => (isEnabled.value = true);
  const disable = () => (isEnabled.value = false);

  const dispose = () => controls.dispose();
  onUnmounted(dispose);

  return {controls, isEnabled, toggle, enable, disable, dispose}; 
}