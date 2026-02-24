<template>
  <stepTemplateWithStream>
    <p>
      <b> To align your illumination: </b>
    </p>
    <ul class="uk-list uk-list-bullet">
      <li>Put a slide on your stage, sample facing downwards.</li>
      <li>Use the buttons below to bring the sample roughly into focus.</li>
      <li>You may also adjust the z position with <b>page up</b> and <b>page down</b>.</li>
    </ul>
    <p>Once your sample is roughly focused, click <b>Next</b></p>
    <template #below-stream>
      <stageControlButtons :show-dpad="false" />
    </template>
  </stepTemplateWithStream>
</template>

<script>
import stepTemplateWithStream from "../stepTemplateWithStream.vue";
import stageControlButtons from "@/components/tabContentComponents/controlComponents/stageControlButtons.vue";

export default {
  name: "CameraMainCalibrationStep",

  components: {
    stepTemplateWithStream,
    stageControlButtons,
  },
};
</script>
<style scoped></style>
