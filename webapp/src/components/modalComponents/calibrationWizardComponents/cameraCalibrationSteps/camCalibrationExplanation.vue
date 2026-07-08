<template>
  <stepTemplateWithStream>
    <div>
      <p>
        <b> Before starting camera calibration: </b>
      </p>
      <p>Insert a slide with some empty areas within the coverslip.</p>
      <p><i>If you don't have a slide with empty areas, don't insert a slide.</i></p>
    </div>
  </stepTemplateWithStream>
</template>

<script>
import stepTemplateWithStream from "../stepTemplateWithStream.vue";
export default {
  name: "CamExplanationStep",

  components: {
    stepTemplateWithStream,
  },
};
</script>
<style scoped></style>
