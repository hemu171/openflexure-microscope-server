<template>
  <stepTemplateWithStream>
    <p>
      <b> To perform coarse camera calibration: </b>
    </p>
    <ul class="uk-list uk-list-bullet">
      <li>Ensure there's no sample under the microscope.</li>
      <li>Ensure your illumination is on, well focused, and centred.</li>
      <li>Click Reset Brightness.</li>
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
  name: "CameraCoarseCalibrationStep",

  components: {
    stepTemplateWithStream,
    ActionButton,
  },

  emits: ["awaiting-user"],
};
</script>

<style scoped>
.action-button-container {
  padding: 4px;
}
</style>
