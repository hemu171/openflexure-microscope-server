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
    @click="scheduleTourAfterRestart"
  >
    Run tour after next server restart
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

  inject: {
    // AppContent provides the tab tours in sidebar order. Each has a tab ID and steps.
    componentTours: { default: () => [] },
  },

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

    async setTourNotRequired() {
      await this.writeThingProperty("system", "tour_required", false);
    },

    // Switch to the tab containing the destination step before
    // asking Driver.js to highlight that step.
    async switchToStep(step) {
      // A step can name a main tab and a tab inside it.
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

      // If there is no next step, finish the tour.
      if (!destinationStep) {
        if (direction > 0) {
          this.tour.destroy();
        }
        return;
      }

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

    buildTour() {
      const welcome = {
        steps: [
          {
            title: "Welcome!",
            description:
              "Welcome to the OpenFlexure Microscope!<br><br>This tour will introduce you to the main features of the software and show you how to use your microscope.",
          },
        ],
      };
      const finish = {
        steps: [
          {
            title: "You're ready to go!",
            description:
              "That's the main tour complete. You can revisit it at any time from Settings.<br><br>Enjoy using your OpenFlexure Microscope!",
            onNextClick: (element, step, options) => {
              options.driver.destroy();
            },
          },
        ],
      };

      // Add the two standalone screens around the tabs, then make one list of steps.
      return [welcome, ...this.componentTours, finish].flatMap(({ tab, steps }) => {
        if (!Array.isArray(steps)) return [];

        // Standalone screens have no target. Other steps need an element to highlight.
        const availableSteps = steps.filter((step) => {
          return !step.element || document.querySelector(step.element) !== null;
        });

        return availableSteps.map((step) => {
          // Use the tour's tab as the default. Individual steps can add or override details.
          const navigation = tab ? { tab } : {};
          const data = { ...navigation, ...step.data };

          // Driver.js uses these fields to show the message and handle the Next button.
          const popover = {
            title: step.title,
            description: step.description,
          };
          if (step.onNextClick) {
            popover.onNextClick = step.onNextClick;
          }

          // Give Driver.js a target only when the step highlights an element.
          const driverStep = { data, popover };
          if (step.element) {
            driverStep.element = step.element;
          }
          return driverStep;
        });
      });
    },

    async startTour() {
      // Prevent multiple instances of the tour running at once.
      if (this.tour) return;

      await this.setTourNotRequired();

      const steps = this.buildTour();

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
              return;
            }

            // Allow normal destruction, including completing the tour.
            driverInstance.destroy();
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
