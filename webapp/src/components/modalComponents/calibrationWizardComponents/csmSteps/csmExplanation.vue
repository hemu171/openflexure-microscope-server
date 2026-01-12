<template>
  <div>
    <p>Camera-stage mapping will calibrate the stage movement using the camera.</p>
    <p>
      <b> Before starting camera-stage mapping: </b>
    </p>

    <img
      :src="calibrationImage"
      alt="Camera calibration"
      class="calibration-image"
    />

    <ul class="uk-list uk-list-bullet">
      <li>Add a sample with dense features to the microscope.</li>
      <li>Ensure the sample is reasonably well centered on the microscope.</li>
    </ul>
  </div>
</template>

<script>
import calibrationImage from "@/assets/g20.png";

export default {
  name: "CsmExplanation",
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

