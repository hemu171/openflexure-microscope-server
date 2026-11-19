import { afterEach, describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import WrappableText from "@/components/genericComponents/wrappableText.vue";

describe("WrappableText", () => {
  let wrapper;

  afterEach(() => {
    wrapper?.unmount();
  });

  it("adds break opportunities after hyphens and underscores without changing the text", () => {
    const text = "scan-name_0001";
    wrapper = mount(WrappableText, { props: { text } });

    // Linebreak opportunities should preserve the original name and follow each hyphen and underscore.
    expect(wrapper.text()).toBe(text);
    expect(wrapper.findAll("wbr")).toHaveLength(2);
    expect(wrapper.findAll("wbr").map((node) => node.element.previousSibling.textContent)).toEqual([
      "-",
      "_",
    ]);
  });

  it("updates when the text changes and leaves ordinary words unbroken", async () => {
    wrapper = mount(WrappableText, { props: { text: "scan_0001" } });

    expect(wrapper.text()).toBe("scan_0001");
    expect(wrapper.findAll("wbr")).toHaveLength(1);

    // Changing the name should remove break elements that are no longer needed.
    await wrapper.setProps({ text: "longscanname" });

    expect(wrapper.text()).toBe("longscanname");
    expect(wrapper.findAll("wbr")).toHaveLength(0);
  });

  it("only adds break opportunities for hyphens and underscores", () => {
    const text = "s/can-name_00#01";
    wrapper = mount(WrappableText, { props: { text } });

    // Break opportunities should preserve the original name and only follow each hyphen and underscore.
    expect(wrapper.text()).toBe(text);
    expect(wrapper.findAll("wbr")).toHaveLength(2);
    expect(wrapper.findAll("wbr").map((node) => node.element.previousSibling.textContent)).toEqual([
      "-",
      "_",
    ]);
  });
});
