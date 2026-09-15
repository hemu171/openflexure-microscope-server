/**
 * Simulate typing character by character
 */
export async function typeCharacter(input, char) {
  const event = new InputEvent("beforeinput", {
    bubbles: true,
    cancelable: true,
    inputType: "insertText",
    data: char,
  });

  input.dispatchEvent(event);

  if (!event.defaultPrevented) {
    input.value += char;
    input.dispatchEvent(new Event("input", { bubbles: true }));
  }
}

/**
 * happy-dom does not reliably propagate focusout events when focus is moved
 * between elements using .focus(). This simulates full browser bubbling as
 * specified: https://developer.mozilla.org/en-US/docs/Web/API/Element/focusout_event
 */
export function triggerFocusOut(currentFocus, newFocus) {
  const event = new FocusEvent("focusout", {
    bubbles: true,
    cancelable: true,
    relatedTarget: newFocus,
  });

  currentFocus.dispatchEvent(event);
}
