<template>
  <div id="streamSettings" class="uk-width-large">
    <div>
      <h3>Stream Settings</h3>
      <label>
        <input v-model="disableStream" class="uk-checkbox" type="checkbox" />Disable Web Stream
      </label>
      <p class="uk-margin-small">This will disable the embedded web stream of the camera.</p>
      <label>
        <input v-model="showGraticule" class="uk-checkbox" type="checkbox" />
        Show Graticule
      </label>

      <p class="uk-margin-small">Display a grid over the camera stream.</p>

      <div class="uk-margin">
        <label for="verticalLines"> Number of vertical lines </label>
        <input
          id="verticalLines"
          v-model.number="graticuleVerticalLines"
          class="uk-input"
          type="number"
          min="0"
          max="20"
          step="1"
        />
      </div>

      <div class="uk-margin">
        <label for="horizontalLines"> Number of horizontal lines </label>
        <input
          id="horizontalLines"
          v-model.number="graticuleHorizontalLines"
          class="uk-input"
          type="number"
          min="0"
          max="20"
          step="1"
        />
      </div>
    </div>
  </div>
</template>

<script>
import { mapWritableState } from "pinia";
import { useSettingsStore } from "@/stores/settings.js";

// Export main app
export default {
  name: "StreamSettings",

  tour: {
    id: "stream-settings",
    steps: [
      {
        element: "#streamSettings",
        title: "Stream Settings",
        description:
          "These settings allow you to configure the microscope's embedded camera stream.",
      },
      {
        element: "#streamSettings input",
        title: "Disable Web Stream",
        description: "Enable this option to disable the embedded web stream of the camera.",
      },
    ],
  },

  data: function () {
    return {};
  },

  computed: {
    ...mapWritableState(useSettingsStore, [
      "disableStream",
      "showGraticule",
      "graticuleVerticalLines",
      "graticuleHorizontalLines",
    ]),
  },
};
</script>

<style lang="less"></style>
