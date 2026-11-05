import tourOrder from "./config.js";

export function buildTour(availableTours) {
  return tourOrder.flatMap((id) => {
    const tour = availableTours[id];

    // Skip unavailable features or tours without steps.
    if (!tour || !Array.isArray(tour.steps)) {
      return [];
    }

    return tour.steps
      .filter((step) => {
        // Keep steps without an element, such as Welcome and Finish.
        if (!step.element) {
          return true;
        }

        // Skip steps whose target element does not exist.
        return document.querySelector(step.element) !== null;
      })
      .map((step) => ({
        ...(step.element ? { element: step.element } : {}),

        data: {
          ...(tour.tab ? { tab: tour.tab } : {}),
          ...step.data,
        },

        popover: {
          title: step.title,
          description: step.description,
          ...(step.onNextClick ? { onNextClick: step.onNextClick } : {}),
        },
      }));
  });
}
