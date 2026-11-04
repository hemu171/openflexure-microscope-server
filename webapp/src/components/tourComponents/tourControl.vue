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
  <button
    id="tour-reset-button"
    type="button"
    class="uk-button uk-button-default uk-width-1-1"
    @click="setTourRequiredAfterReboot"
  >
    Run tour on next boot
  </button>
</template>

<script>
import { markRaw } from "vue";
import { driver } from "driver.js";
import "driver.js/dist/driver.css";
import UIkit from "uikit";
import { eventBus } from "@/eventBus.js";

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

    eventBus.off("startTour", this.startTour);
  },

  mounted() {
    eventBus.on("startTour", this.startTour);
  },

  methods: {
    async setTourRequiredAfterReboot() {
      await this.writeThingProperty("system", "tour_on_next_boot", true);
    },
    // Create and start the guided tour.
    async startTour() {
      // Prevent multiple instances of the tour running at once.
      if (this.tour) return;

      await this.setTourNotRequired();

      const steps = [
        {
          popover: {
            title: "Welcome!",
            description:
              "Welcome to the OpenFlexure Microscope!<br><br>This tour will introduce you to the main features of the software and show you how to use your microscope.",
          },
        },
        {
          element: "#view-tab-icon",
          onHighlightStarted: () => {
            document.querySelector("#view-tab-icon")?.click();
          },
          popover: {
            title: "View",
            description:
              "The View tab displays the live image from your microscope camera.<br><br>This is where you can observe your sample.",
          },
        },
        {
          element: "#stream-display",
          popover: {
            title: "Live camera feed",
            description:
              "This is the live microscope image.<br><br>If your camera-to-stage mapping has been calibrated, you can double-click a point in the image to move the stage to that location.",
          },
        },
        {
          element: "#control-tab-icon",
          onHighlightStarted: () => {
            document.querySelector("#control-tab-icon")?.click();
          },
          popover: {
            title: "Control",
            description:
              "The Control tab provides tools for moving the microscope stage, focusing and capturing images.",
          },
        },
        {
          element: "#paneControl",
          popover: {
            title: "Stage movement",
            description:
              "Use the directional controls to move the stage.<br><br>You can also enter coordinates, move to a specific position and set the current position as zero.",
          },
        },
        {
          element: "#paneControl",
          popover: {
            title: "Autofocus and image capture",
            description:
              "Where supported by your microscope, use Autofocus to find the best focus.<br><br>The capture button lets you save  images to your microscope or device.",
          },
        },
        {
          element: "#slide-scan-tab-icon",
          onHighlightStarted: () => {
            document.querySelector("#slide-scan-tab-icon")?.click();
          },
          popover: {
            title: "Slide Scan",
            description:
              "Slide Scan automates the process of imaging a larger area of your sample by collecting and stitching multiple images.",
          },
        },
        {
          element: "#slide-scan-tab-content .control-component",
          popover: {
            title: "Choose a scanning workflow",
            description:
              "Choose the scanning workflow you want to use.<br><br>Different workflows can provide different ways of detecting and imaging your sample.",
          },
        },
        {
          element: "#slide-scan-tab-content .control-component",
          popover: {
            title: "Scan and stitching settings",
            description:
              "Configure the workflow settings and choose whether images should be stitched automatically.<br><br>You can also choose whether stitching produces a pyramidal TIFF.",
          },
        },
        {
          element: "#slide-scan-tab-content .control-component",
          popover: {
            title: "Start your scan",
            description:
              "Enter a sample ID and select Start Smart Scan.<br><br>You can monitor progress, cancel a running scan when possible, and download the resulting images as a ZIP file.",
          },
        },
        {
          element: "#settings-tab-icon",
          onHighlightStarted: () => {
            document.querySelector("#settings-tab-icon")?.click();
          },
          popover: {
            title: "Settings",
            description:
              "The Settings tab contains application preferences and microscope configuration and calibration options.",
          },
        },
        {
          element: "#launch-calibration-wizard",
          popover: {
            title: "Calibration wizard",
            description:
              "Use the Calibration Wizard to calibrate your microscope.<br><br>Calibration helps ensure that the camera, stage and background are configured correctly.",
          },
        },
        {
          element: "#setting-camera-tab-icon",
          onHighlightStarted: () => {
            document.querySelector("#setting-camera-tab-icon")?.click();
          },
          popover: {
            title: "Camera settings",
            description:
              "Camera settings include automatic calibration and manual camera controls.<br><br>Changes to camera settings can affect the appearance and quality of your images.",
          },
        },
        {
          element: "#setting-stage-tab-icon",
          onHighlightStarted: () => {
            document.querySelector("#setting-stage-tab-icon")?.click();
          },
          popover: {
            title: "Stage settings",
            description:
              "Stage settings allow you to check the stage configuration and correct the z-axis direction if it is inverted.",
          },
        },
        {
          element: "#setting-mapping-tab-icon",
          onHighlightStarted: () => {
            document.querySelector("#setting-mapping-tab-icon")?.click();
          },
          popover: {
            title: "Camera-to-stage mapping",
            description:
              "Camera-to-stage mapping connects movements in the camera image to movements of the physical stage.<br><br>It enables features such as click-to-move and more accurate tile scans.",
          },
        },
        {
          popover: {
            title: "You're ready to go!",
            description:
              "That's the main tour complete. You can revisit it at any time from Settings.<br><br>Enjoy using your OpenFlexure Microscope!",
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
          popoverClass: "openflexure-tour",

          // Clicking the overlay should not close the tour.
          overlayClickBehavior: "none",

          steps,

          // Apply UIkit styling and focus the Next button on each step.
          onPopoverRender: (popover) => {
            popover.nextButton?.classList.add("uk-button", "uk-button-primary");
            popover.previousButton?.classList.add("uk-button", "uk-button-default");

            // Add the OpenFlexure logo beside the title.
            if (!popover.wrapper.querySelector(".openflexure-tour-logo")) {
              const logo = document.createElement("img");
              logo.className = "openflexure-tour-logo";
              logo.src = "titleiconpink.svg";
              logo.alt = "OpenFlexure";

              Object.assign(logo.style, {
                position: "absolute",
                top: "16px",
                right: "44px",
                width: "28px",
                height: "28px",
                objectFit: "contain",
                pointerEvents: "none",
              });

              const title = popover.wrapper.querySelector(".driver-popover-title");

              if (title) {
                title.style.paddingRight = "44px";
                title.style.boxSizing = "border-box";
              }

              popover.wrapper.appendChild(logo);
            }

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
    async setTourNotRequired() {
      await this.writeThingProperty("system", "tour_required", false);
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
