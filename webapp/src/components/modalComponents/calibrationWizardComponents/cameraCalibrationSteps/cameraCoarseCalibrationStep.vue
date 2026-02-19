<template>
  <stepTemplateWithStream>
    <p>
      <b>Once your field of view appears empty and well illuminated, click Full Auto-Calibrate.</b>
    </p>

    <template #below-stream>
      <div class="action-button-container">
        <action-button
            class="uk-width-1-1"
            thing="camera"
            action="auto_expose_from_minimum",
            can_terminate=False,
            button_primary=False,
            submit-label="Reset Brightness"
          />
      </div>
    </template>
  </stepTemplateWithStream>
</template>

<script>
import stepTemplateWithStream from "../stepTemplateWithStream.vue";
import ServerSpecifiedActionButton from "../../../labThingsComponents/serverSpecifiedActionButton.vue";

export default {
  name: "CameraMainCalibrationStep",

  components: {
    stepTemplateWithStream,
    ServerSpecifiedActionButton,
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
