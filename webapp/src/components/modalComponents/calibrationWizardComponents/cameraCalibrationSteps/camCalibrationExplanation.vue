<template>
  <div>
    <p>
      <b>Before starting camera calibration:</b>
    </p>

    <img
      :src="calibrationImage"
      alt="Camera calibration"
      class="calibration-image"
    />

    <ul class="uk-list uk-list-bullet">
      <li>Place a sample on your stage, with the objective pointing at an empty area of background.</li>
      <li>Ensure your illumination is on, well focused, and centred.</li>
    </ul>
  </div>
</template>

<script>
import calibrationImage from "@/assets/g20-6.png";

export default {
  name: "CamCalibrationExplanation",
  data() {
    return {
      calibrationImage,
    };
  },
};
</script>

<style scoped>
.calibration-image {
  width: 70%;
  height: auto;      /* keeps aspect ratio */
  display: block;    /* removes inline gaps */
  margin: 1rem auto; /* optional: center it */
}
</style>
