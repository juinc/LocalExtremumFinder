<script setup>
import { computed } from "vue";
import katex from "katex";

const props = defineProps({
  tex: { type: String, default: "" },
  display: { type: Boolean, default: false },
});

const html = computed(() => {
  try {
    return katex.renderToString(props.tex, {
      displayMode: props.display,
      throwOnError: false,
      strict: false,
    });
  } catch {
    return props.tex;
  }
});
</script>

<template>
  <span class="latex" v-html="html"></span>
</template>