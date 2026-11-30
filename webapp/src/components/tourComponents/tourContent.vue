<script>
import { markRaw, nextTick } from "vue";
import { driver } from "driver.js";
import "driver.js/dist/driver.css";
import UIkit from "uikit";
import { eventBus } from "@/eventBus.js";

export default {
  name: "TourContent",

  inject: {
    componentTours: { default: () => [] },
  },

  props: {
    tabOrder: {
      type: Array,
      required: true,
    },
  },

  data() {
    return {
      tour: null,
      exitConfirmation: false,
      focusFrame: null,
      navigationInProgress: false,
    };
  },

  mounted() {
    eventBus.on("startTour", this.startTour);
  },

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

  methods: {
    async closeTour() {
      await this.writeThingProperty("system", "tour_required", false);

      if (this.tour) {
        this.tour.destroy();
      }
    },

    // In TourRunner.vue -> switchToStep(step)
    async switchToStep(step) {
      const tab = step?.data?.tab;
      const innerTab = step?.data?.innerTab;

      if (!tab) return;

      const targetPath = innerTab ? `/${tab}/${innerTab}` : `/${tab}`;

      if (this.$route.path !== targetPath) {
        await this.$router.push(targetPath);
        await nextTick();
        await new Promise((resolve) => requestAnimationFrame(resolve));
      }
    },

    async navigateTour(direction, currentIndex, steps) {
      if (this.navigationInProgress || !this.tour) return;

      const destinationIndex = currentIndex + direction;
      const destinationStep = steps[destinationIndex];

      if (!destinationStep) {
        if (direction > 0) {
          await this.closeTour();
        }
        return;
      }

      this.navigationInProgress = true;

      try {
        await this.switchToStep(destinationStep);

        if (direction > 0) {
          this.tour.moveNext();
        } else {
          this.tour.movePrevious();
        }
      } finally {
        this.navigationInProgress = false;
      }
    },

    async resolveTabTours() {
      const routesByPath = new Map(
        this.$router.getRoutes().map((r) => [r.path, r.components?.default]),
      );

      // Get the ordered tab IDs (inject `tabOrder` from AppContent instead of `componentTours`)
      const resolved = await Promise.all(
        this.tabOrder.map(async (id) => {
          const entry = routesByPath.get(`/${id}`);
          if (!entry) return null;

          // If it's a lazy loader function, call it to get the module; otherwise it's already resolved
          const component = typeof entry === "function" ? (await entry()).default : entry;

          return component?.tour ? { ...component.tour, tab: id } : null;
        }),
      );

      return resolved.filter(Boolean);
    },

    async buildTour() {
      const componentTours = await this.resolveTabTours();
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
            onNextClick: () => this.closeTour(),
          },
        ],
      };

      return [welcome, ...componentTours, finish].flatMap(({ tab, steps }) => {
        if (!Array.isArray(steps)) return [];

        return steps.map((step) => {
          const navigation = tab ? { tab } : {};
          const data = { ...navigation, ...step.data };

          const popover = {
            title: step.title,
            description: step.description,
            ...(step.onNextClick ? { onNextClick: step.onNextClick } : {}),
          };

          return {
            data,
            popover,
            ...(step.element ? { element: step.element } : {}),
          };
        });
      });
    },

    async startTour() {
      if (this.tour) return;

      const steps = await this.buildTour();

      this.exitConfirmation = false;
      this.navigationInProgress = false;

      this.tour = markRaw(
        driver({
          showProgress: true,
          animate: true,
          allowClose: true,
          allowKeyboardControl: true,
          popoverClass: "openflexure-tour",
          overlayClickBehavior: "none",
          steps,

          onNextClick: (element, step, options) => {
            this.navigateTour(1, options.index, steps);
          },

          onPrevClick: (element, step, options) => {
            this.navigateTour(-1, options.index, steps);
          },

          onPopoverRender: (popover) => {
            popover.nextButton?.classList.add("uk-button", "uk-button-primary");
            popover.previousButton?.classList.add("uk-button", "uk-button-default");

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

            if (this.focusFrame !== null) {
              cancelAnimationFrame(this.focusFrame);
            }

            this.focusFrame = requestAnimationFrame(() => {
              popover.nextButton?.focus();
              this.focusFrame = null;
            });
          },

          onDestroyStarted: (element, step, options) => {
            const { driver: driverInstance, reason } = options;

            if (reason === "close" || reason === "escape") {
              this.confirmExit();
              return;
            }

            driverInstance.destroy();
          },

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

    confirmExit() {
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
      modal.$el.style.zIndex = "2000";

      UIkit.util.on(modal.$el, "shown", () => {
        modal.$el.style.zIndex = "2000";
        modal.$el.querySelector(".uk-button-primary")?.focus();
      });

      confirmation.then(
        () => {
          this.exitConfirmation = false;
          return this.closeTour();
        },
        () => {
          this.exitConfirmation = false;

          requestAnimationFrame(() => {
            document.querySelector(".driver-popover-next-btn")?.focus();
          });
        },
      );
    },
  },

  render() {
    return null;
  },
};
</script>
