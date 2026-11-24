import { mount, flushPromises } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import axios from "axios";
import ActionTab from "@/components/tabContentComponents/actionTab.vue";
import ActionButton from "@/components/labThingsComponents/actionButton.vue";
import labThingsMixins from "@/mixins/labThingsMixins.js";

vi.mock("axios", () => ({ default: { get: vi.fn() } }));
vi.mock("@vueuse/core", () => ({
  useIntersectionObserver: () => ({ stop: vi.fn() }),
}));

describe("ActionTab", () => {
  it("shows the final error log after removing the finished action button", async () => {
    const message = "Camera Stage Mapping is not calibrated.";
    axios.get.mockResolvedValue({
      data: { status: "error", log: [{ levelname: "ERROR", message }] },
    });
    const wrapper = mount(ActionTab, {
      props: {
        thing: "smart_scan",
        action: "sample_scan",
        taskId: "failed-scan",
        taskUrl: "/api/v3/action_invocations/failed-scan",
      },
      global: {
        mixins: [
          {
            data: () => ({ pollTimers: {}, baseUri: "http://localhost:5000" }),
            methods: { pollUntilComplete: labThingsMixins.methods.pollUntilComplete },
          },
        ],
        stubs: { MiniStreamDisplay: true, ActionProgressBar: true, ActionStatusModal: true },
      },
    });
    try {
      expect(wrapper.findComponent(ActionButton).exists()).toBe(true);
      await flushPromises();

      expect(axios.get).toHaveBeenCalledWith("/api/v3/action_invocations/failed-scan", {
        baseURL: "http://localhost:5000",
      });
      expect(wrapper.findComponent(ActionButton).exists()).toBe(false);
      expect(wrapper.get("#log-display").text()).toContain(message);
      expect(wrapper.get("#log-display").text()).not.toContain("Unexpected error");
    } finally {
      wrapper.unmount();
      vi.clearAllMocks();
    }
  });
});
