import {
  bindAppInputs,
  unbindAppInputs,
  bindMovementInputs,
  unbindMovementInputs,
} from "@/js_utils/keyboardAndMouseControls.js";
import { createPinia, setActivePinia } from "pinia";
import KeyboardHelp from "@/components/modalComponents/keyboardHelp.vue";
import UIkit from "uikit";

/**
 * Test cases for keyboardAndMouseControls.js
 * Verify that the keyboard manual modal opens when Shift+? is pressed and closes when unbound.
 * Verify that an open modal or tour blocks keyboard help from opening.
 * Verify that jogging works on arrow keydown and stops on keyup, and that it ignores keys when unbound.
 */

// Mock the settings store to provide default values for navigationStepSize and navigationInvert
beforeEach(() => {
  setActivePinia(createPinia());
});

// Mock the settings store to provide default values for navigationStepSize and navigationInvert
vi.mock("@/stores/settings", () => ({
  useSettingsStore: () => ({
    navigationInvert: { x: false, y: false },
    navigationStepSize: { z: 10 },
  }),
}));

// Helper function to simulate keydown and keyup events
const dispatchKey = (type, key, which) =>
  document.body.dispatchEvent(
    Object.defineProperty(new KeyboardEvent(type, { key, bubbles: true }), "which", {
      value: which,
    }),
  );

// Helper function to simulate pressing Shift+? (which opens the keyboard manual modal)
const pressHelp = () =>
  document.body.dispatchEvent(
    Object.defineProperty(
      new KeyboardEvent("keypress", { key: "?", shiftKey: true, bubbles: true }),
      "which",
      { value: 63 },
    ),
  );

// Verify that the keyboard manual modal opens when Shift+? is pressed and closes when unbound
it("loads and runs Mousetrap shortcuts when bound and stops when unbound", () => {
  const toggle = vi.fn();
  const ctx = { $refs: { keyboardHelp: { toggle } } };

  bindAppInputs(ctx);
  pressHelp();
  expect(toggle).toHaveBeenCalledTimes(1);

  unbindAppInputs(ctx);
  pressHelp();
  // if more than 1, then the unbind failed and the shortcut is still active
  // keep value at 1 to ensure the first call was made and the second was not
  expect(toggle).toHaveBeenCalledTimes(1);
});

// Verify that an open modal or tour blocks keyboard help modal from opening.
it("blocks keyboard help from opening over a modal or tour", () => {
  const helpModal = document.createElement("div");
  const overlay = document.createElement("div");
  const toggle = vi.fn(() => helpModal.classList.toggle("uk-open"));
  // Run the component's guard directly. The shortcut binding is tested above.
  const toggleHelp = () => KeyboardHelp.methods.toggle.call({ $refs: { modal: helpModal } });
  document.body.append(overlay);

  const modal = vi.spyOn(UIkit, "modal").mockReturnValue({ toggle });
  try {
    // UIkit marks open modals with uk-open
    overlay.className = "uk-modal uk-open";
    toggleHelp();
    expect(toggle).not.toHaveBeenCalled();
    expect(document.querySelector(".uk-modal.uk-open")).toBe(overlay);

    // Driver.js (our tour) marks open with driver-active
    overlay.className = "driver-active";
    toggleHelp();
    expect(toggle).not.toHaveBeenCalled();
    expect(document.querySelector(".driver-active")).toBe(overlay);

    // Remove all overlays
    overlay.className = "";

    toggleHelp();
    expect(helpModal.classList.contains("uk-open")).toBe(true);
    toggleHelp();
    expect(helpModal.classList.contains("uk-open")).toBe(false);
    expect(toggle).toHaveBeenCalledTimes(2);
  } finally {
    modal.mockRestore();
  }
});

// Verify that jogging works on arrow keydown and stops on keyup
it("jogs on arrow keydown, stops on keyup, and ignores keys when unbound", () => {
  const ctx = {
    $options: { name: "TestComponent" },
    invokeAction: vi.fn(),
    stageIsAvailable: vi.fn().mockReturnValue(true),
    autofocusIsAvailable: vi.fn().mockReturnValue(true),
  };

  bindMovementInputs(ctx);

  // ArrowRight (which: 39) -> jog +x
  dispatchKey("keydown", "ArrowRight", 39);
  expect(ctx.invokeAction).toHaveBeenCalledWith("stage", "jog", { x: 600, y: 0, z: 0 });

  // Release ArrowRight -> jogStop
  dispatchKey("keyup", "ArrowRight", 39);
  expect(ctx.invokeAction).toHaveBeenLastCalledWith("stage", "jog", { stop: true });

  const callsBeforeUnbind = ctx.invokeAction.mock.calls.length;
  unbindMovementInputs(ctx);

  dispatchKey("keydown", "ArrowRight", 39);
  expect(ctx.invokeAction).toHaveBeenCalledTimes(callsBeforeUnbind);
});
