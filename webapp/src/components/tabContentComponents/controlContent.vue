<template>
  <!-- Grid managing tab content -->
  <div uk-grid class="uk-height-1-1 uk-margin-remove uk-padding-remove">
    <div class="control-component">
      <paneControl />
    </div>
    <div class="view-component uk-width-expand">
      <streamDisplay :stream-id="setStreamId" />
    </div>
  </div>
</template>

<script>
import paneControl from "./controlComponents/paneControl.vue";
import streamDisplay from "./streamContent.vue";
import { bindHardwareInputs, unbindHardwareInputs } from "@/js_utils/keyboardAndMouseControls.js";

export default {
  name: "ControlContent",

  components: {
    paneControl,
    streamDisplay,
  },

  data() {
    return {
      // This adds the parent name as value for prop streamId
      setStreamId: this.$options.name,
    };
  },

  mounted: function () {
    // Turn keys ON when connected
    bindHardwareInputs(this);
  },

  beforeUnmount: function () {
    // Remove scrollwheel listener
    unbindHardwareInputs(this);
  },

  tour: {
    id: "control",
    tab: "control",
    steps: [
      {
        element: "#control-tab-icon",
        title: "Control",
        description:
          "The Control tab provides tools for moving the microscope stage, focusing and capturing images.",
      },
      ...(paneControl.tour?.steps || []),
    ],
  },
};
</script>

<style scoped>
.control-component {
  width: 180px;
}
</style>
