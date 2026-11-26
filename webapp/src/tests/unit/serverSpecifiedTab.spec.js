import { afterEach, describe, expect, it, vi } from "vitest";
import { flushPromises, shallowMount } from "@vue/test-utils";
import ServerSpecifiedTab from "@/components/labThingsComponents/serverSpecifiedTab.vue";

describe("ServerSpecifiedTab", () => {
  let wrapper;
  let getThingEndpoint;

  afterEach(() => wrapper?.unmount());

  async function renderTab(response) {
    getThingEndpoint = vi.fn().mockResolvedValue(response);
    wrapper = shallowMount(ServerSpecifiedTab, {
      props: { thing: "dummy" },
      global: {
        mixins: [
          {
            computed: { baseUri: () => "http://microscope.test/api/v3" },
            methods: { getThingEndpoint },
          },
        ],
      },
    });
    await flushPromises();
    expect(getThingEndpoint).toHaveBeenCalledWith("dummy", "tab_ui");
    return wrapper;
  }

  it("shows sidebar controls beside an iframe", async () => {
    const elements = [{ element_type: "text_block", text: "Demo" }];
    await renderTab({ elements, iframe_url: "https://example.org/demo" });
    expect(wrapper.find(".control-component").exists()).toBe(true);
    expect(wrapper.findComponent({ name: "ServerSpecifiedInterface" }).props("elements")).toEqual(
      elements,
    );
    expect(wrapper.get("iframe").attributes("src")).toBe("https://example.org/demo");
    expect(wrapper.find("stream-display-stub").exists()).toBe(false);
  });

  it("hides an empty sidebar and resolves iframe URLs against the API server", async () => {
    await renderTab({ elements: [], iframe_url: "/demo" });
    expect(wrapper.find(".control-component").exists()).toBe(false);
    expect(wrapper.get("iframe").attributes("src")).toBe("http://microscope.test/demo");
  });

  it("uses the stream when no iframe is specified", async () => {
    await renderTab({ elements: [] });
    expect(wrapper.find("iframe").exists()).toBe(false);
    expect(wrapper.find("stream-display-stub").exists()).toBe(true);
  });

  it("accepts legacy element arrays", async () => {
    await renderTab([{ element_type: "text_block", text: "Legacy" }]);
    expect(wrapper.find(".control-component").exists()).toBe(true);
    expect(wrapper.find("stream-display-stub").exists()).toBe(true);
  });

  it("clears an iframe when switching to a stream tab", async () => {
    await renderTab({ elements: [], iframe_url: "/demo" });
    getThingEndpoint.mockResolvedValue({ elements: [], iframe_url: null });
    await wrapper.setProps({ thing: "timelapse" });
    await flushPromises();
    expect(wrapper.find("iframe").exists()).toBe(false);
    expect(wrapper.find("stream-display-stub").exists()).toBe(true);
  });

  it("handles a failed UI fetch without leaving stale content", async () => {
    await renderTab(undefined);
    expect(wrapper.find(".control-component").exists()).toBe(false);
    expect(wrapper.vm.error).toBeInstanceOf(Error);
    expect(wrapper.vm.loading).toBe(false);
  });
});
