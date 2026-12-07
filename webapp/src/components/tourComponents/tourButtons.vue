<template>
  <!-- Button used to start the guided tour. -->
  <button
    id="tour-launch-button"
    type="button"
    class="uk-button uk-button-default uk-width-1-1"
    @click="startTour"
  >
    Take A Tour
  </button>
  <button
    id="tour-reset-button"
    type="button"
    class="uk-button uk-button-default uk-width-1-1"
    @click="scheduleTourAfterRestart"
  >
    Run Tour After Next Reboot
  </button>
</template>

<script>
import { eventBus } from "@/eventBus.js";

export default {
  name: "TourButtons",

  methods: {
    startTour() {
      eventBus.emit("startTour");
    },

    async scheduleTourAfterRestart() {
      try {
        await this.writeThingProperty("system", "tour_on_next_boot", true);
        this.modalNotify(
          "Tour scheduled for the next time you open the webapp after the server restarts.",
        );
      } catch (error) {
        this.modalError(error);
      }
    },
  },
};
</script>

<style>
/* Keep the UIkit confirmation modal above the Driver.js tour. */
.driver-overlay {
  z-index: 1000 !important;
}

.driver-popover {
  z-index: 1001 !important;
}

.driver-active .uk-modal {
  z-index: 2000 !important;
}

/* Allow the modal and its buttons to receive clicks during the tour. */
.driver-active .uk-modal,
.driver-active .uk-modal * {
  pointer-events: auto !important;
}
</style>
