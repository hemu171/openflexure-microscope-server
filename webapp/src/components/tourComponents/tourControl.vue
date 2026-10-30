<template>
  <!-- Button used to start the guided tour. -->
  <button
    id="tour-launch-button"
    type="button"
    class="uk-button uk-button-default uk-width-1-1"
    @click="startTour"
  >
    Take a tour
  </button>
</template>

<script>
import { markRaw } from "vue";
import { driver } from "driver.js";
import { useSettingsStore } from "@/stores/settings.js";
import "driver.js/dist/driver.css";
import UIkit from "uikit";

export default {
  name: "TourControl",

  data() {
    return {
      tour: null,
      exitConfirmation: false,
      focusFrame: null,
    };
  },

  // Clean up if the Vue component is removed while the tour is running.
  beforeUnmount() {
    if (this.focusFrame !== null) {
      cancelAnimationFrame(this.focusFrame);
      this.focusFrame = null;
    }

    if (this.tour) {
      this.tour.destroy();
      this.tour = null;
    }
  },

  methods: {
    // Create and start the guided tour.
    startTour() {
      // Prevent multiple instances of the tour running at once.
      if (this.tour) return;
      const store = useSettingsStore();
      store.hasRunTour = true;

      const steps = [
        {
          // Welcome screen, with no highlighted element.
          popover: {
            title: "Welcome!",
            description: "This is the OpenFlexure Microscope software v3 tour.",
          },
        },
        {
          // Introduce the View tab and open it automatically.
          element: "#view-tab-icon",
          popover: {
            title: "View tab",
            description: "From View, you can see the live feed from your microscope.",
          },
          onHighlightStarted: () => {
            document.querySelector("#view-tab-icon")?.click();
          },
        },
        {
          // Introduce the Settings tab.
          element: "#settings-tab-icon",
          popover: {
            title: "Settings",
            description: "Open this tab to calibrate your microscope, or manually adjust settings.",
          },
        },
        {
          // Introduce the Calibration Wizard button and open Settings.
          element: "#launch-calibration-wizard",
          popover: {
            title: "Launch Calibration Wizard",
            description: "Launch the wizard to calibrate the camera, stage and background.",
          },
          onHighlightStarted: () => {
            document.querySelector("#settings-tab-icon")?.click();
          },
        },
      ];

      this.exitConfirmation = false;

      // Create the Driver.js instance.
      this.tour = markRaw(
        driver({
          showProgress: true,
          animate: true,
          allowClose: true,
          allowKeyboardControl: true,

          // Clicking the overlay should not close the tour.
          overlayClickBehavior: "none",

          steps,

          // Apply UIkit styling and focus the Next button on each step.
          onPopoverRender: (popover) => {
            popover.nextButton?.classList.add("uk-button", "uk-button-primary");

            popover.previousButton?.classList.add("uk-button", "uk-button-default");

            // Cancel any previous scheduled focus operation.
            if (this.focusFrame !== null) {
              cancelAnimationFrame(this.focusFrame);
            }

            this.focusFrame = requestAnimationFrame(() => {
              popover.nextButton?.focus();
              this.focusFrame = null;
            });
          },

          // Decide whether the tour can be destroyed.
          onDestroyStarted: (element, step, options) => {
            const { driver: driverInstance, reason } = options;

            // Completing the final step should close the tour normally.
            if (reason === "done") {
              driverInstance.destroy();
              return;
            }

            // Closing with X or Escape requires confirmation.
            if (reason === "close" || reason === "escape") {
              this.confirmExit(driverInstance);
            }

            // Other exit attempts are ignored.
          },

          // Clean up when the tour has actually been destroyed.
          onDestroyed: () => {
            if (this.focusFrame !== null) {
              cancelAnimationFrame(this.focusFrame);
              this.focusFrame = null;
            }

            this.tour = null;
            this.exitConfirmation = false;
          },
        }),
      );

      this.tour.drive();
    },

    // Ask the user to confirm before ending the tour.
    confirmExit(driverInstance) {
      // Prevent multiple confirmation dialogs from opening.
      if (this.exitConfirmation) return;

      this.exitConfirmation = true;

      const confirmation = UIkit.modal.confirm(
        "Are you sure you want to leave the microscope tour?",
        {
          i18n: {
            ok: "Confirm Exit",
            cancel: "Continue tour",
          },
        },
      );

      const modal = confirmation.dialog;

      // Keep the confirmation above the Driver.js overlay.
      modal.$el.style.zIndex = "2000";

      // Focus Confirm Exit when the modal has finished opening.
      UIkit.util.on(modal.$el, "shown", () => {
        modal.$el.style.zIndex = "2000";
        modal.$el.querySelector(".uk-button-primary")?.focus();
      });

      confirmation.then(
        () => {
          // The user confirmed: close the tour.
          this.exitConfirmation = false;
          driverInstance.destroy();
        },
        () => {
          // The user chose Continue tour: keep the tour running.
          this.exitConfirmation = false;

          // Return keyboard focus to the tour's Next button.
          requestAnimationFrame(() => {
            document.querySelector(".driver-popover-next-btn")?.focus();
          });
        },
      );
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
