<template>
  <calibrationWizardTask
    title="Camera Calibration"
    :first="first"
    :final="final"
    :start-on-last="startOnLast"
    :steps="steps"
    @next="$emit('next')"
    @back="$emit('back')"
  />
</template>

<script>
import calibrationWizardTask from "./calibrationWizardTask.vue";
import cameraMainCalibrationStep from "./cameraCalibrationSteps/cameraMainCalibrationStep.vue";
import cameraCoarseCalibrationStep from "./cameraCalibrationSteps/cameraCoarseCalibrationStep.vue";
import camFocusStep from "./cameraCalibrationSteps/camFocusStep.vue";
import camIlluminationCalibration from "./cameraCalibrationSteps/camIlluminationCalibration.vue";
import { markRaw } from "vue";

export default {
  name: "CameraCalibrationTask",
  components: {
    calibrationWizardTask,
  },

  props: {
    // Standard calibrationWizardTask props below:
    first: Boolean,
    final: Boolean,
    startOnLast: {
      type: Boolean,
      default: false,
    },
  },

  emits: ["next", "back"],

  data: function () {
    return {
      steps: [
        { component: markRaw(cameraCoarseCalibrationStep) },
        { component: markRaw(camFocusStep) },
        { component: markRaw(camIlluminationCalibration) },
        { component: markRaw(cameraMainCalibrationStep) },
      ],
    };
  },
};
</script>
