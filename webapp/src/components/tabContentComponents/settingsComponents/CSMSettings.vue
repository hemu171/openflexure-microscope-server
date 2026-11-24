<template>
  <div id="CSMSettings">
    <div class="uk-grid uk-grid-divider uk-child-width-expand" uk-grid>
      <div class="uk-width-large">
        <h3>Camera to Stage Mapping</h3>
        <p>
          Camera-stage mapping allows the stage to move relative to the camera view. This enables
          functions like click-to-move, and more precise tile scans.
        </p>
        <CSMCalibrationSettings />
      </div>
      <div id="mini-stream">
        <miniStreamDisplay :stream-id="setStreamId" />
      </div>
    </div>
  </div>
</template>

<script>
import CSMCalibrationSettings from "./CSMSettingsComponents/CSMCalibrationSettings.vue";
import miniStreamDisplay from "../../genericComponents/miniStreamDisplay.vue";

// Export main app
export default {
  name: "CSMSettings",

  components: {
    CSMCalibrationSettings,
    miniStreamDisplay,
  },

  data() {
    return {
      // This adds the parent name as value for prop streamId
      setStreamId: this.$options.name,
    };
  },

  tour: {
    id: "camera-stage-mapping",
    steps: [
      {
        element: "#setting-mapping-tab-icon",
        title: "Camera-to-stage mapping",
        description:
          "Camera-to-stage mapping connects movements in the camera image to movements of the physical stage.<br><br>It enables features such as click-to-move and more accurate tile scans.",
      },
    ],
  },
};
</script>

<style lang="less">
.center-spinner {
  margin-left: auto;
  margin-right: auto;
}

#mini-stream {
  min-width: 300px;
  max-width: 600px;
  text-align: center;
  margin-left: auto;
  margin-right: auto;
  margin-top: 50px;
}
</style>
