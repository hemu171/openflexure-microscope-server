<template>
  <stepTemplateWithStream>
    <ul>
      <li>
        Check in the video stream below that you are viewing though an empty area (ideally looking
        through the coverslip if your slide has one).
      </li>
      <li>
        No feature should be visible. If dust or debris from the slide is visible, use buttons below
        (or Page Up/Down) to defocus slightly. visible.
      </li>
    </ul>
    <template #below-stream>
      <stageControlButtons :show-dpad="false" />
    </template>
  </stepTemplateWithStream>
</template>

<script>
import stepTemplateWithStream from "../stepTemplateWithStream.vue";
import stageControlButtons from "@/components/tabContentComponents/controlComponents/stageControlButtons.vue";
export default {
  name: "CameraFocusStep",

  components: {
    stepTemplateWithStream,
    stageControlButtons,
  },
};
</script>
<style scoped></style>
