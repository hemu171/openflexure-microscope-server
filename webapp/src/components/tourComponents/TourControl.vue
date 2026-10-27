
<template>
  <button
    type="button"
    class="tour-control"
    @click="startTour"
  >
    Take a tour
  </button>
</template>

<script>
import { driver } from "driver.js";
import "driver.js/dist/driver.css";

export default {
  name: "tourControl",

  methods: {
    startTour() {
      const tour = driver({
        showProgress: true,
        steps: [
          {
            popover: {
              title: "Welcome!",
              description: "Your guided tour is working.",
            },
          },
          {
          element: "#settings-tab-icon",
          popover: {
            title: "Settings",
            description: "Open this tab to configure your microscope.",
          },
          onHighlightStarted: () => {
            document.querySelector("#settings-tab-icon")?.click();
          },
        },
        {
          element: "#launch-calibration-wizard",
          popover: {
            title: "Launch Calibration Wizard",
            description: "Launch the wizard to calibrate the camera, stage and background.",
          },
        },
        ],
      });

      tour.drive();
    },
  },
};
</script>

<style scoped>
.tour-control {
  position: fixed;
  top: 10px;
  right: 10px;
  z-index: 100000;

  padding: 8px 14px;
  border: 1px solid #ccc;
  border-radius: 4px;

  background: #fff;
  color: #222;
  font-size: 14px;
  cursor: pointer;
  box-shadow: 0 2px 6px rgb(0 0 0 / 20%);
}

.tour-control:hover {
  background: #f0f0f0;
}

.tour-control:focus-visible {
  outline: 2px solid #1976d2;
  outline-offset: 2px;
}
</style>
