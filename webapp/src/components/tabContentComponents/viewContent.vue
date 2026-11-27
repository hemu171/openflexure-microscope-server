<template>
  <!-- Grid managing tab content -->
  <div uk-grid class="uk-height-1-1 uk-margin-remove uk-padding-remove">
    <div class="view-component uk-width-expand">
      <streamDisplay :stream-id="setStreamId" />
    </div>
  </div>
</template>

<script>
import streamDisplay from "./streamContent.vue";
import { bindHardwareInputs, unbindHardwareInputs } from "@/js_utils/keyboardAndMouseControls.js";

export default {
  name: "ViewContent",

  components: {
    streamDisplay,
  },

  data() {
    return {
      // This adds the parent name as value for prop streamId
      setStreamId: this.$options.name,
    };
  },

  mounted: function () {
    bindHardwareInputs(this); // Turn keys ON when connected
  },

  beforeUnmount: function () {
    // Remove scrollwheel listener
    unbindHardwareInputs(this);
  },

  // Tour information for the View tab.
  tour: {
    id: "view",
    tab: "view",

    steps: [
      {
        element: "#view-tab-icon",
        title: "View",
        description:
          "The View tab displays the live image from your microscope camera. This is where you can observe your sample.",
      },
      {
        element: "#stream-display",
        title: "Live camera feed",
        description:
          "This is the live microscope image. If your camera-to-stage mapping has been calibrated, you can double-click a point in the image to move the stage to that location.",
      },
    ],
  },
};
</script>
