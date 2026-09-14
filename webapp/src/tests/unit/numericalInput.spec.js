import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import { expectLastConsoleError } from "@/tests/fixtures/console.js";
import NumericalInput from "@/components/labThingsComponents/numericalInput.vue";

describe("NumericalInput", () => {
  it("Has a single input if inputStyle is not specified.", () => {
    const wrapper = mount(NumericalInput, {
      props: {
        modelValue: 42,
      },
    });

    expect(wrapper.findAll("input")).toHaveLength(1);
  });
  it("Has three inputs if inputStyle is DurationHMS.", () => {
    const wrapper = mount(NumericalInput, {
      props: {
        modelValue: 42,
        inputStyle: "DurationHMS",
      },
    });

    expect(wrapper.findAll("input")).toHaveLength(3);
  });
  it("Raises an error inputStyle is 'foobar' and has one input.", () => {
    const wrapper = mount(NumericalInput, {
      props: {
        modelValue: 42,
        inputStyle: "foobar",
      },
    });

    expect(wrapper.findAll("input")).toHaveLength(1);
    expectLastConsoleError("Numerical input style foobar is not recognised.");
  });
});
