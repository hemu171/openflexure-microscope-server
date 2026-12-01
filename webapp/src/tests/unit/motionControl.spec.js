import { bindHardwareInputs, unbindHardwareInputs } from "@/js_utils/keyboardAndMouseControls.js";
import { createPinia, setActivePinia } from "pinia";

/**
 * Test cases for keyboardAndMouseControls.js
 * 1. Verify that the keyboard manual modal opens when Shift+? is pressed and closes when unbound.
 * 2. Verify that jogging works on arrow keydown and stops on keyup, and that it ignores keys when unbound.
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

// Test 1: Verify that the keyboard manual modal opens when Shift+? is pressed and closes when unbound
it("loads and runs Mousetrap shortcuts when bound and stops when unbound", () => {
  const ctx = {
    toggleModalElement: vi.fn(),
    $refs: { keyboardManualModal: {} },
  };

  bindHardwareInputs(ctx);
  pressHelp();
  expect(ctx.toggleModalElement).toHaveBeenCalledTimes(1);

  unbindHardwareInputs(ctx);
  pressHelp();
  // if more than 1, then the unbind failed and the shortcut is still active
  // keep value at 1 to ensure the first call was made and the second was not
  expect(ctx.toggleModalElement).toHaveBeenCalledTimes(1);
});

// Test 2: Verify that jogging works on arrow keydown and stops on keyup
it("jogs on arrow keydown, stops on keyup, and ignores keys when unbound", () => {
  const ctx = {
    $options: { name: "TestComponent" },
    invokeAction: vi.fn(),
  };

  bindHardwareInputs(ctx);

  // ArrowRight (which: 39) -> jog +x
  dispatchKey("keydown", "ArrowRight", 39);
  expect(ctx.invokeAction).toHaveBeenCalledWith("stage", "jog", { x: 600, y: 0, z: 0 });

  // Release ArrowRight -> jogStop
  dispatchKey("keyup", "ArrowRight", 39);
  expect(ctx.invokeAction).toHaveBeenLastCalledWith("stage", "jog", { stop: true });

  const callsBeforeUnbind = ctx.invokeAction.mock.calls.length;
  unbindHardwareInputs(ctx);

  dispatchKey("keydown", "ArrowRight", 39);
  expect(ctx.invokeAction).toHaveBeenCalledTimes(callsBeforeUnbind);
});
