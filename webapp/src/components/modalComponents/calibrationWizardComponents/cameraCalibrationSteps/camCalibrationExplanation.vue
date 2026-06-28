<template>
  <stepTemplateWithStream>
    <div>
      <p>
        <b> Before starting camera calibration: </b>
      </p>
      <ul class="uk-list uk-list-bullet">
        <li>Ensure your illumination is on, well focused, and centred.</li>
        <li>Insert a slide with some empty areas.</li>
        <li>If your slide has no empty areas, remove it and instead calibrate with no sample.</li>
      </ul>

      <property-control
        thing-name="camera"
        property-name="exposure_time"
        label="Exposure Time (0-33251)"
        :read-back="true"
        :read-back-delay="1000"
        :show-slider="true"
      />
    </div>
  </stepTemplateWithStream>
</template>

<script>
import stepTemplateWithStream from "../stepTemplateWithStream.vue";
import PropertyControl from "../../../labThingsComponents/propertyControl.vue";

export default {
  name: "CamExplanationStep",

  components: {
    stepTemplateWithStream,
    PropertyControl,
  },
};
</script>
<style scoped></style>
