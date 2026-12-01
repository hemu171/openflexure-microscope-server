import Mousetrap from "mousetrap";
import { eventBus } from "@/eventBus.js";
import { useSettingsStore } from "@/stores/settings";

/**
 * Bind hardware input listeners (mouse wheel and keyboard shortcuts) to the app.
 *
 */

const move_keys = ["up", "down", "left", "right", "pageup", "pagedown"];
const single_keys = ["?", "c", "a", "shift+down", "shift+up"];

// Native KeyboardEvent.key values for move_keys, used by the keyup fallback
const native_move_keys = {
  ArrowUp: "up",
  ArrowDown: "down",
  ArrowLeft: "left",
  ArrowRight: "right",
  PageUp: "pageup",
  PageDown: "pagedown",
};

const jogDistance = 600; // A step limit to the distance of a single jog command, to prevent a missing "stop" causing the stage to jog forever
const jogTime = 300; // Minimum interval between keyboard jog requests in milliseconds.
let lastJogTime = 0;
const keysDown = new Set(); // A set of keys being pressed, to allow simultaneous keys

// Stack of active components; the top entry receives all hardware inputs
const activeContexts = [];
const getActiveContext = () => activeContexts[activeContexts.length - 1];

// This is shown in the keyboard manual modal, which is opened by pressing ? key
// Note that this closes all other modals, and closing the manual doesn't reopen them
export const keyboardManual = [
  { shortcut: "←↑→↓", description: "Move the microscope stage" },
  { shortcut: "pgup / pgdn", description: "Move the microscope focus" },
  { shortcut: "c", description: "Take a capture" },
  { shortcut: "a", description: "Fast autofocus" },
  { shortcut: "shift+↑ / shift+↓", description: "Switch tab" },
];

// Override Mousetrap's default stopCallback: ignore shortcuts while typing in inputs,
// selects, textareas, contenteditable elements and lightboxes, unless the element
// has the "mousetrap" class.
Mousetrap.prototype.stopCallback = function (e, element) {
  // if the element has the class "mousetrap" then no need to stop
  // (the capitalised "Mousetrap" is also accepted, as the previous version checked for it)
  if (element.classList?.contains("mousetrap") || element.classList?.contains("Mousetrap")) {
    return false;
  }

  // if we're in a lightbox, stop mousetrap
  if (element.classList?.contains("lightbox-link")) {
    return true;
  }

  // don't fire shortcuts if in a form, text area or other control where keys are used to control or type
  return (
    element.tagName === "INPUT" ||
    element.tagName === "SELECT" ||
    element.tagName === "TEXTAREA" ||
    element.isContentEditable
  );
};

/**
 * Handle global mouse wheel events to be associated with navigation
 */
function handleWheel(event) {
  const context = getActiveContext();
  if (!context || !event.target?.closest?.(".scrollTarget")) return;

  const z_rel = event.deltaY / 100;
  const z = z_rel * useSettingsStore().navigationStepSize.z;
  context.invokeAction("stage", "jog", { x: 0, y: 0, z });
  eventBus.emit("globalUpdatePositionEvent");
}

function handleBlur() {
  const context = getActiveContext();
  if (context && keysDown.size > 0) {
    keysDown.clear();
    jogStop(context);
  }
}

/**
 * Fallback for missed key-ups.
 *
 * Mousetrap needs modifiers to match exactly on keyup, so holding an arrow,
 * pressing shift and then releasing the arrow never reaches the Mousetrap
 * keyup binding. This native listener clears the key in that case. When
 * Mousetrap already handled the keyup the key is gone from keysDown and this
 * does nothing.
 */
function handleKeyUp(event) {
  const key = native_move_keys[event.key];
  if (key && keysDown.delete(key)) {
    updateJogFromKeys(getActiveContext());
  }
}

export function bindHardwareInputs(context) {
  // If another component is currently jogging, stop it before handing over
  const previous = getActiveContext();
  if (previous && previous !== context && keysDown.size > 0) {
    keysDown.clear();
    jogStop(previous);
  }

  // Move context to top of stack if already present, otherwise push
  const existingIndex = activeContexts.indexOf(context);
  if (existingIndex !== -1) {
    activeContexts.splice(existingIndex, 1);
  }
  activeContexts.push(context);

  // Only attach global listeners on the first active component
  if (activeContexts.length > 1) return;

  window.addEventListener("wheel", handleWheel);
  window.addEventListener("blur", handleBlur);
  window.addEventListener("keyup", handleKeyUp);

  Mousetrap.bind("?", () => {
    // Use the topmost active component that actually has the manual modal
    const owner = [...activeContexts].reverse().find((ctx) => ctx.$refs?.["keyboardManualModal"]);
    owner?.toggleModalElement?.(owner.$refs["keyboardManualModal"]);
  });

  Mousetrap.bind(
    move_keys,
    (event, key) => {
      event.preventDefault();
      keysDown.add(key);
      updateJogFromKeys(getActiveContext());
    },
    "keydown",
  );

  Mousetrap.bind(
    move_keys,
    (event, key) => {
      event.preventDefault();
      keysDown.delete(key);
      updateJogFromKeys(getActiveContext());
    },
    "keyup",
  );

  // The following signal is managed (on/off) by actionButton.vue at this.submitOnEvent.
  Mousetrap.bind("c", () => eventBus.emit("globalCaptureEvent", {}));
  // The following signal is managed (on/off) by actionButton.vue at this.submitOnEvent.
  // There's no visual feedback when the event is triggered
  Mousetrap.bind("a", () => eventBus.emit("globalFastAutofocusEvent", {}));
  // This signal is managed on lifecycle mounted and unmounted optionsAPI at appContent.vue.
  Mousetrap.bind("shift+down", () => eventBus.emit("globalIncrementTab", {}));
  // This signal is managed on lifecycle mounted and unmounted optionsAPI at appContent.vue.
  Mousetrap.bind("shift+up", () => eventBus.emit("globalDecrementTab", {}));
}

/**
 * Unbind hardware input listeners (mouse wheel and keyboard shortcuts) from the app.
 * This is important to prevent memory leaks and unintended behavior when components are destroyed.
 */
export function unbindHardwareInputs(context) {
  const index = activeContexts.indexOf(context);
  if (index === -1) return;

  // Stop any in-progress jog before removing the active owner
  if (index === activeContexts.length - 1 && keysDown.size > 0) {
    keysDown.clear();
    jogStop(context);
  }

  activeContexts.splice(index, 1);

  // Only tear down global listeners when no component needs them
  if (activeContexts.length > 0) return;

  window.removeEventListener("wheel", handleWheel);
  window.removeEventListener("blur", handleBlur);
  window.removeEventListener("keyup", handleKeyUp);
  Mousetrap.unbind(single_keys);
  Mousetrap.unbind(move_keys, "keydown");
  Mousetrap.unbind(move_keys, "keyup");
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
  if (now - lastJogTime < jogTime) {
    return;
  }
  lastJogTime = now;
  const settings = useSettingsStore();
  context.invokeAction("stage", "jog", {
    x: x * jogDistance * (settings.navigationInvert.x ? -1 : 1),
    y: y * jogDistance * (settings.navigationInvert.y ? -1 : 1),
    z: z * jogDistance,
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
  lastJogTime = 0;
  setTimeout(() => {
    eventBus.emit("globalUpdatePositionEvent");
  }, 100);
}

/**
 * Track which keys are still down on keypress (or key repeat).
 */
export function updateJogFromKeys(context) {
  // No active component to send the jog to, so there is nothing to track
  if (!context) {
    keysDown.clear();
    return;
  }

  let x = 0,
    y = 0,
    z = 0;
  if (keysDown.has("left")) x -= 1;
  if (keysDown.has("right")) x += 1;
  if (keysDown.has("up")) y += 1;
  if (keysDown.has("down")) y -= 1;
  if (keysDown.has("pageup")) z += 1;
  if (keysDown.has("pagedown")) z -= 1;

  if (x || y || z) {
    jog(context, x, y, z);
  } else {
    jogStop(context);
  }
}
