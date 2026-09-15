import { expect } from "vitest";

/**
 * Check the last console error has the expected message then clear it.
 */
export function expectLastConsoleError(message) {
  expect(console.error).toHaveBeenLastCalledWith(message);
  console.error.mock.calls.pop();
}
