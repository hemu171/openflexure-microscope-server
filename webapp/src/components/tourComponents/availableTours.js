import ViewContent from "../tabContentComponents/viewContent.vue";
import ControlContent from "../tabContentComponents/controlContent.vue";
import SlideScanContent from "../tabContentComponents/slideScanContent.vue";
import SettingsContent from "../tabContentComponents/settingsContent.vue";

export function getAvailableTours() {
  const components = [ViewContent, ControlContent, SlideScanContent, SettingsContent];

  const componentTours = Object.fromEntries(
    components
      .filter((component) => component.tour)
      .map((component) => [component.tour.id, component.tour]),
  );

  return {
    welcome: {
      id: "welcome",
      steps: [
        {
          title: "Welcome!",
          description:
            "Welcome to the OpenFlexure Microscope!<br><br>This tour will introduce you to the main features of the software and show you how to use your microscope.",
        },
      ],
    },

    ...componentTours,

    finish: {
      id: "finish",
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
    },
  };
}
