import Mousetrap from "mousetrap";
import { eventBus } from "@/eventBus.js";
import { useSettingsStore } from "@/stores/settings";

/**
 * Bind hardware input listeners (mouse wheel and keyboard shortcuts) to the app.
 * If these are updated, ensure that the manual in keyboardHelp.vue is also updated.
 *
 */

const move_keys = ["up", "down", "left", "right", "pageup", "pagedown"];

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

// Stack of active components that use the movement keys
const activeMovementContexts = [];
const getActiveMovementContext = () => activeMovementContexts[activeMovementContexts.length - 1];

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
  const context = getActiveMovementContext();
  if (!context || !event.target?.closest?.(".scrollTarget")) return;

  const z_rel = event.deltaY / 100;
  const z = z_rel * useSettingsStore().navigationStepSize.z;
  context.invokeAction("stage", "jog", { x: 0, y: 0, z });
  eventBus.emit("globalUpdatePositionEvent");
}

function handleBlur() {
  const context = getActiveMovementContext();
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
    updateJogFromKeys(getActiveMovementContext());
  }
}

/**
 * Bind global inputs for the app.
 */
export function bindAppInputs(context) {
  Mousetrap.bind("?", () => {
    context.$refs.keyboardHelp.toggle();
  });

  // This signal is managed on lifecycle mounted and unmounted optionsAPI at appContent.vue.
  Mousetrap.bind("shift+down", () => eventBus.emit("globalIncrementTab", {}));
  // This signal is managed on lifecycle mounted and unmounted optionsAPI at appContent.vue.
  Mousetrap.bind("shift+up", () => eventBus.emit("globalDecrementTab", {}));
}

/**
 * Unbind global inputs for the app.
 *
 * This is important to prevent memory leaks and unintended behavior when components are destroyed.
 */
export function unbindAppInputs() {
  Mousetrap.unbind("?");
  Mousetrap.unbind("shift+down");
  Mousetrap.unbind("shift+up");
}

export function bindMovementInputs(context) {
  // Don't bind if there is not stage
  if (!context.stageIsAvailable()) return;
  // If another component is currently jogging, stop it before handing over
  const previous = getActiveMovementContext();
  if (previous && previous !== context && keysDown.size > 0) {
    keysDown.clear();
    jogStop(previous);
  }

  // Move context to top of stack if already present, otherwise push
  const existingIndex = activeMovementContexts.indexOf(context);
  if (existingIndex !== -1) {
    activeMovementContexts.splice(existingIndex, 1);
  }
  activeMovementContexts.push(context);

  // Only attach global listeners on the first active component
  if (activeMovementContexts.length > 1) return;

  window.addEventListener("wheel", handleWheel);
  window.addEventListener("blur", handleBlur);
  window.addEventListener("keyup", handleKeyUp);

  Mousetrap.bind(
    move_keys,
    (event, key) => {
      event.preventDefault();
      keysDown.add(key);
      updateJogFromKeys(getActiveMovementContext());
    },
    "keydown",
  );

  Mousetrap.bind(
    move_keys,
    (event, key) => {
      event.preventDefault();
      keysDown.delete(key);
      updateJogFromKeys(getActiveMovementContext());
    },
    "keyup",
  );

  // The following signal is managed (on/off) by actionButton.vue at this.submitOnEvent.
  // There's no visual feedback when the event is triggered
  if (context.autofocusIsAvailable()) {
    Mousetrap.bind("a", () => context.invokeAction("autofocus", "fast_autofocus", { dz: 2000 }));
  }
}

export function unbindMovementInputs(context) {
  const index = activeMovementContexts.indexOf(context);
  if (index === -1) return;

  // Stop any in-progress jog before removing the active owner
  if (index === activeMovementContexts.length - 1 && keysDown.size > 0) {
    keysDown.clear();
    jogStop(context);
  }

  activeMovementContexts.splice(index, 1);

  // Only tear down global listeners when no component needs them
  if (activeMovementContexts.length > 0) return;

  window.removeEventListener("wheel", handleWheel);
  window.removeEventListener("blur", handleBlur);
  window.removeEventListener("keyup", handleKeyUp);
  Mousetrap.unbind("a");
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
