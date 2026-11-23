<template>
  <div id="paneControl" class="uk-padding-small">
    <positionControl v-if="stageAvailable" />
    <autofocusControl v-if="autofocusAvailable" />
    <captureControl />
  </div>
</template>

<script>
import captureControl from "./captureControl.vue";
import positionControl from "./positionControl.vue";
import autofocusControl from "./autofocusControl.vue";

export default {
  name: "PaneControl",

  components: {
    captureControl,
    positionControl,
    autofocusControl,
  },

  computed: {
    stageAvailable() {
      return this.thingAvailable("stage");
    },
    autofocusAvailable() {
      return this.thingAvailable("autofocus");
    },
  },

  tour: {
    id: "pane-control",
    steps: [
      // Load the tour steps for each control only if those controls are loaded.
      ...(positionControl.tour?.steps || []),
      ...(autofocusControl.tour?.steps || []),
      ...(captureControl.tour?.steps || []),
    ],
  },
};
</script>
