<template>
  <div id="streamSettings" class="uk-width-large">
    <div>
      <h3>Stream Settings</h3>
      <label
        ><input v-model="disableStream" class="uk-checkbox" type="checkbox" />Disable Web
        Stream</label
      >
      <p class="uk-margin-small">This will disable the embedded web stream of the camera.</p>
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
    ...mapWritableState(useSettingsStore, ["disableStream"]),
  },
};
</script>

<style lang="less"></style>
