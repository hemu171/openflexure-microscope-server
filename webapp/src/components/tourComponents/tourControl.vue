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
import { markRaw, nextTick } from "vue";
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
      navigationInProgress: false,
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

    async setTourNotRequired() {
      await this.writeThingProperty("system", "tour_required", false);
    },

    // Switch to the tab containing the destination step before
    // asking Driver.js to highlight that step.
    async switchToStep(step) {
      const tab = step?.data?.tab;
      const innerTab = step?.data?.innerTab;

      if (tab) {
        document.getElementById(`${tab}-tab-icon`)?.click();
        await nextTick();

        // Allow Vue and the browser to update the visible tab.
        await new Promise((resolve) => requestAnimationFrame(resolve));
      }

      if (innerTab) {
        document.getElementById(`setting-${innerTab}-tab-icon`)?.click();
        await nextTick();

        await new Promise((resolve) => requestAnimationFrame(resolve));
      }
    },

    // Handle both forward and backward tour navigation.
    async navigateTour(direction, currentIndex, steps) {
      if (this.navigationInProgress || !this.tour) return;

      const destinationIndex = currentIndex + direction;
      const destinationStep = steps[destinationIndex];

      if (!destinationStep) return;

      this.navigationInProgress = true;

      try {
        // Make the destination element visible first.
        await this.switchToStep(destinationStep);

        // Now move Driver.js to the destination.
        if (direction > 0) {
          this.tour.moveNext();
        } else {
          this.tour.movePrevious();
        }
      } finally {
        this.navigationInProgress = false;
      }
    },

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
          data: { tab: "view" },
          popover: {
            title: "View",
            description:
              "The View tab displays the live image from your microscope camera.<br><br>This is where you can observe your sample.",
          },
        },
        {
          element: "#stream-display",
          data: { tab: "view" },
          popover: {
            title: "Live camera feed",
            description:
              "This is the live microscope image.<br><br>If your camera-to-stage mapping has been calibrated, you can double-click a point in the image to move the stage to that location.",
          },
        },
        {
          element: "#control-tab-icon",
          data: { tab: "control" },
          popover: {
            title: "Control",
            description:
              "The Control tab provides tools for moving the microscope stage, focusing and capturing images.",
          },
        },
        {
          element: "#stage-direction-controls",
          data: { tab: "control" },
          popover: {
            title: "Stage movement",
            description:
              "Use the directional buttons to move the microscope stage horizontally and vertically. Use the focus buttons to move the stage up and down.<br><br>You can also expand the Position section to enter coordinates, move to a specific position, or set the current position as zero.",
          },
        },
        {
          element: "#autofocus",
          data: { tab: "control" },
          popover: {
            title: "Autofocus",
            description:
              "Where supported by your microscope, use Autofocus to automatically find the best focus for your sample.",
          },
        },
        {
          element: "#captureControl",
          data: { tab: "control" },
          popover: {
            title: "Image capture",
            description:
              "Choose whether captured images are saved to the microscope's Gallery or downloaded to your device.<br><br>Click Capture to take an image.",
          },
        },
        {
          element: "#slide-scan-tab-icon",
          data: { tab: "slide-scan" },
          popover: {
            title: "Slide Scan",
            description:
              "Slide Scan automates the process of imaging a larger area of your sample by collecting and stitching multiple images.",
          },
        },
        {
          element: "#slide-scan-tab-content .control-component",
          data: { tab: "slide-scan" },
          popover: {
            title: "Choose a scanning workflow",
            description:
              "Choose the scanning workflow you want to use.<br><br>Different workflows can provide different ways of detecting and imaging your sample.",
          },
        },
        {
          element: "#slide-scan-tab-content .control-component",
          data: { tab: "slide-scan" },
          popover: {
            title: "Scan and stitching settings",
            description:
              "Configure the workflow settings and choose whether images should be stitched automatically.<br><br>You can also choose whether stitching produces a pyramidal TIFF.",
          },
        },
        {
          element: "#slide-scan-tab-content .control-component",
          data: { tab: "slide-scan" },
          popover: {
            title: "Start your scan",
            description:
              "Enter a sample ID and select Start Smart Scan.<br><br>You can monitor progress, cancel a running scan when possible, and download the resulting images as a ZIP file.",
          },
        },
        {
          element: "#settings-tab-icon",
          data: { tab: "settings" },
          popover: {
            title: "Settings",
            description:
              "The Settings tab contains application preferences and microscope configuration and calibration options.",
          },
        },
        {
          element: "#launch-calibration-wizard",
          data: { tab: "settings" },
          popover: {
            title: "Calibration wizard",
            description:
              "Use the Calibration Wizard to calibrate your microscope.<br><br>Calibration helps ensure that the camera, stage and background are configured correctly.",
          },
        },
        {
          element: "#setting-camera-tab-icon",
          data: { tab: "settings", innerTab: "camera" },
          popover: {
            title: "Camera settings",
            description:
              "Camera settings include automatic calibration and manual camera controls.<br><br>Changes to camera settings can affect the appearance and quality of your images.",
          },
        },
        {
          element: "#setting-stage-tab-icon",
          data: { tab: "settings", innerTab: "stage" },
          popover: {
            title: "Stage settings",
            description:
              "Stage settings allow you to check the stage configuration and correct the z-axis direction if it is inverted.",
          },
        },
        {
          element: "#setting-mapping-tab-icon",
          data: { tab: "settings", innerTab: "mapping" },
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
            onNextClick: () => {
              this.tour?.destroy();
            },
          },
        },
      ];

      this.exitConfirmation = false;
      this.navigationInProgress = false;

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

          // Override Driver.js navigation so tabs are switched
          // before the destination step is highlighted.
          onNextClick: (element, step, options) => {
            this.navigateTour(1, options.index, steps);
          },

          onPrevClick: (element, step, options) => {
            this.navigateTour(-1, options.index, steps);
          },

          // Apply UIkit styling, add the logo and focus Next.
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

            if (reason === "close" || reason === "escape") {
              this.confirmExit(driverInstance);
            }
          },

          // Clean up when the tour has actually been destroyed.
          onDestroyed: () => {
            if (this.focusFrame !== null) {
              cancelAnimationFrame(this.focusFrame);
              this.focusFrame = null;
            }

            this.tour = null;
            this.exitConfirmation = false;
            this.navigationInProgress = false;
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
