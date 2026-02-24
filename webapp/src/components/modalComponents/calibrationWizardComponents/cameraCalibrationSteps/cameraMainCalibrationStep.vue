<template>
  <stepTemplateWithStream>
    <p>
      <b> To complete camera calibration: </b>
    </p>
    <ul class="uk-list uk-list-bullet">
      <li>Insert a slide.</li>
      <li>Move your slide to view an empty area, ideally looking through the coverslip.</li>
      <li>If your slide has no empty areas, remove it and instead calibrate on no sample.</li>
    </ul>
    <p>
      <b> Once your stream shows an empty area, click Full Auto-Calibrate</b>
    </p>
    <template #below-stream>
      <div class="action-button-container">
        <cameraCalibrationSettings
          :show-extra-settings="false"
          :camera-uri="cameraUri"
          @action-finished="checkCalibrationState"
        />
      </div>
    </template>
  </stepTemplateWithStream>
</template>

<script>
import stepTemplateWithStream from "../stepTemplateWithStream.vue";
import cameraCalibrationSettings from "../../../tabContentComponents/settingsComponents/cameraSettingsComponents/cameraCalibrationSettings.vue";

export default {
  name: "CameraMainCalibrationStep",

  components: {
    stepTemplateWithStream,
    cameraCalibrationSettings,
  },

  emits: ["awaiting-user"],

  computed: {
    cameraUri: function () {
      return `${this.$store.getters.baseUri}/camera/`;
    },
  },

  mounted() {
    this.checkCalibrationState();
  },

  methods: {
    async checkCalibrationState() {
      const needsCal = await this.readThingProperty("camera", "calibration_required");
      this.$emit("awaiting-user", needsCal);
    },
  },
};
</script>

<style scoped>
.action-button-container {
  padding: 4px;
}
</style>
