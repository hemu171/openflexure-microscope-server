<template>
  <singleStepTask
    title="Stage Calibration"
    :step-component="zMotorDirectionStep"
    @next="$emit('next')"
    @back="$emit('back')"
  />
</template>

<script>
import singleStepTask from "./singleStepTask.vue";
import zMotorDirectionStep from "./zMotorDirectionStep.vue";

export default {
  name: "ZMotorCalibrationTask",

  components: {
    singleStepTask,
  },

  emits: ["next", "back"],

  data() {
    return {
      zMotorDirectionStep,
    };
  },
};
</script>
