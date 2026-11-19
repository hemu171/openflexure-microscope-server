<template>
  <span class="wrappable-text">
    <template v-for="(part, index) in parts" :key="index"
      >{{ part.text }}<wbr v-if="part.breakAfter"
    /></template>
  </span>
</template>

<script>
import { splitForWrapping } from "@/js_utils/formatter.mjs";

export default {
  name: "WrappableText",
  props: {
    text: {
      type: String,
      required: true,
    },
  },
  computed: {
    parts() {
      return splitForWrapping(this.text);
    },
  },
};
</script>

<style scoped>
.wrappable-text {
  overflow-wrap: anywhere;
}
</style>
