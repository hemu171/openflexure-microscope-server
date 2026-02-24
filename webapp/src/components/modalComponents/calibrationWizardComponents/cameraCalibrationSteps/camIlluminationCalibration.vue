<template>
  <stepTemplateWithStream>
    <p>
      <b>
        Your illumination should be centred on the objective, showing as a bright light in the
        middle of the stream below.</b
      >
    </p>
    <ul class="uk-list uk-list-bullet">
      <li>Remove your sample</li>
      <li>
        If the stream looks brighter on one side, loosen the illumination mounting screws, and move
        sideways until centred.
      </li>
      <li>Once the brightness is centred on the stream, retighten the screws.</li>
      <li>If it gets too light or dark to tell, click 'Reset Brightness' below.</li>
    </ul>
    <template #below-stream>
      <div class="action-button-container">
        <action-button
          class="uk-width-1-1"
          thing="camera"
          action="auto_expose_from_minimum"
          :can_terminate="false"
          :button_primary="false"
          submit-label="Reset Brightness"
        />
      </div>
    </template>
  </stepTemplateWithStream>
</template>

<script>
import stepTemplateWithStream from "../stepTemplateWithStream.vue";
import ActionButton from "../../../labThingsComponents/actionButton.vue";

export default {
  name: "CameraIlluminationCalibrationStep",

  components: {
    stepTemplateWithStream,
    ActionButton,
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
