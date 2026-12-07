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
