import { expect, it, vi } from "vitest";
import ActionButton from "@/components/labThingsComponents/actionButton.vue";

it("clears the previous action display before submitting a new run", async () => {
  const button = {
    log: [{ message: "Previous run failed" }],
    taskStatus: "error",
    progress: 0.5,
    invokeAction: async () => ({ data: { id: "retry", href: "/actions/retry" } }),
    startPollingTask: vi.fn(),
    $emit: vi.fn((event) => {
      if (event === "submit") {
        expect(button.log).toEqual([]);
        expect(button.taskStatus).toBe("");
        expect(button.progress).toBeNull();
      }
    }),
  };

  await ActionButton.methods.startTask.call(button);
  expect(button.$emit).toHaveBeenCalledWith("submit", undefined);
});
