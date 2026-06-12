import Mousetrap from "mousetrap";
import { eventBus } from "@/eventBus.js";

/**
 * Bind hardware input listeners (mouse wheel and keyboard shortcuts) to the app.
 *
 */

const move_keys = ["up", "down", "left", "right", "pageup", "pagedown"];

Mousetrap.prototype.stopCallback = function (e, element) {
  // if the element has the class "mousetrap" then no need to stop
  if ((" " + element.className + " ").indexOf(" Mousetrap ") > -1) {
    return false;
  }

  // if we're in a lightbox, stop mousetrap
  if (element.classList.contains("lightbox-link")) {
    return true;
  }

  // stop for input, select, and textarea
  return (
    element.tagName == "INPUT" ||
    element.tagName == "SELECT" ||
    element.tagName == "TEXTAREA" ||
    (element.contentEditable && element.contentEditable == "true")
  );
};

export function bindHardwareInputs(context) {
  window.addEventListener("wheel", context.wheelMonitor);

  Mousetrap.bind("?", () => {
    context.toggleModalElement(context.$refs["keyboardManualModal"]);
  });

  Mousetrap.bind(
    move_keys,
    (event, key) => {
      event.preventDefault();
      context.keysDown.add(key);
      updateJogFromKeys(context);
    },
    "keydown",
  );

  Mousetrap.bind(
    move_keys,
    (event, key) => {
      event.preventDefault();
      context.keysDown.delete(key);
      updateJogFromKeys(context);
    },
    "keyup",
  );

  context.keyboardManual.push({
    shortcut: "←↑→↓",
    description: "Move the microscope stage",
  });

  context.keyboardManual.push({
    shortcut: "pgup / pgdn",
    description: "Move the microscope focus",
  });
  // The following signal is managed (on/off) by actionButton.vue at this.submitOnEvent.
  Mousetrap.bind("c", () => {
    eventBus.emit("globalCaptureEvent", {});
  });
  context.keyboardManual.push({
    shortcut: "c",
    description: "Take a capture",
  });
  // The following signal is managed (on/off) by actionButton.vue at this.submitOnEvent.
  // There's no visual feedback when the event is triggered
  Mousetrap.bind("a", () => {
    eventBus.emit("globalFastAutofocusEvent", {});
  });
  context.keyboardManual.push({
    shortcut: "a",
    description: "Fast autofocus",
  });
  // This signal is managed on lifecycle mounted and unmounted optionsAPI at appContent.vue.
  Mousetrap.bind("shift+down", () => {
    eventBus.emit("globalIncrementTab", {});
  });
  // This signal is managed on lifecycle mounted and unmounted optionsAPI at appContent.vue.
  Mousetrap.bind("shift+up", () => {
    eventBus.emit("globalDecrementTab", {});
  });
  context.keyboardManual.push({
    shortcut: "shift+↑ / shift+↓",
    description: "Switch tab",
  });
}

/**
 * Unbind hardware input listeners (mouse wheel and keyboard shortcuts) from the app.
 * This is important to prevent memory leaks and unintended behavior when components are destroyed.
 */
export function unbindHardwareInputs(context) {
  window.removeEventListener("wheel", context.wheelMonitor);
  Mousetrap.reset();
  context.keyboardManual = [];
}

/**
 *  Handle global mouse wheel events to be associated with navigation
 */
export function wheelMonitor(context) {
  return function (event) {
    if (
      event.target.parentNode.classList.contains("scrollTarget") ||
      event.target.classList.contains("scrollTarget")
    ) {
      const z_rel = event.deltaY / 100;
      const z = z_rel * context.navigationStepSize.z;
      context.invokeAction("stage", "jog", { x: 0, y: 0, z: z });
      eventBus.emit("globalUpdatePositionEvent");
    }
  };
}

/**
 * Jog for key-presses.
 *
 * This is a similar to the function in stageControlButtons.vue however it uses
 * uses the key repeat to fire in case a key up is missed. It debounces any
 * request to jog that is too recent after the last jog.
 */
export function jog(context, x, y, z) {
  const now = Date.now();
  if (now - context.lastJogTime < context.jogTime) {
    return;
  }
  context.lastJogTime = now;
  context.invokeAction("stage", "jog", {
    x: x * context.jogDistance * (context.navigationInvert.x ? -1 : 1),
    y: y * context.jogDistance * (context.navigationInvert.y ? -1 : 1),
    z: z * context.jogDistance,
  });
  eventBus.emit("globalUpdatePositionEvent");
}

/**
 * Stop jogging on key-up
 *
 * This is also similar to the function in stageControlButtons.vue. It handles
 * stopping jogging and resetting the `lastJogTime` so there is no delay when
 * starting a new jog after an old jog finished.
 */
export function jogStop(context) {
  context.invokeAction("stage", "jog", { stop: true });
  context.lastJogTime = 0;
  setTimeout(() => {
    eventBus.emit("globalUpdatePositionEvent");
  }, 100);
}

/**
 * Track which keys are still down on keypress (or key repeat).
 */
export function updateJogFromKeys(context) {
  let x = 0,
    y = 0,
    z = 0;
  if (context.keysDown.has("left")) x -= 1;
  if (context.keysDown.has("right")) x += 1;
  if (context.keysDown.has("up")) y += 1;
  if (context.keysDown.has("down")) y -= 1;
  if (context.keysDown.has("pageup")) z += 1;
  if (context.keysDown.has("pagedown")) z -= 1;

  if (x || y || z) {
    jog(context, x, y, z);
  } else {
    jogStop(context);
  }
}
