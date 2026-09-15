import { describe, expect, it } from "vitest";
import { mount } from "@vue/test-utils";
import { expectLastConsoleError } from "@/tests/fixtures/console.js";
import { typeCharacter, triggerFocusOut } from "@/tests/fixtures/input.js";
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
  it("Raises an error if inputStyle is 'foobar' and has one input.", () => {
    const wrapper = mount(NumericalInput, {
      props: {
        modelValue: 42,
        inputStyle: "foobar",
      },
    });

    expect(wrapper.findAll("input")).toHaveLength(1);
    expectLastConsoleError("Numerical input style foobar is not recognised.");
  });
  it("It emits correctly (for default inputs).", async () => {
    const wrapper = mount(NumericalInput, {
      props: {
        modelValue: 42,
      },
    });
    const input = wrapper.find("input");
    const emitted = [];
    // input is a number, should be numeric
    await input.setValue("123");
    emitted.push([123]);
    await input.setValue("1e6");
    emitted.push([1e6]);
    await input.setValue("0.002");
    emitted.push([0.002]);
    await input.setValue("-64");
    emitted.push([-64]);

    // input is non numeric, sends an empty string. It is sent so parent component
    // knows it is updated, won't send the full string as the HTML type is numeric.
    await input.setValue("foobar");
    emitted.push([""]);

    // Check all emits were as expected
    expect(wrapper.emitted("update:modelValue")).toEqual(emitted);
  });
  it("It rejects non-number characters when in duration mode.", async () => {
    const wrapper = mount(NumericalInput, {
      props: {
        modelValue: 42,
        inputStyle: "DurationHMS",
      },
    });
    const hoursInput = wrapper.vm.$refs.hoursInput;
    const minutesInput = wrapper.vm.$refs.minutesInput;
    const secondsInput = wrapper.vm.$refs.secondsInput;

    // test that letters are ignored, but numbers before and after are recorded
    await typeCharacter(hoursInput, "1");
    await typeCharacter(hoursInput, "b");
    await typeCharacter(hoursInput, "a");
    await typeCharacter(hoursInput, "r");
    await typeCharacter(hoursInput, "2");
    expect(hoursInput.value).toBe("12");

    await typeCharacter(minutesInput, "2");
    await typeCharacter(minutesInput, "b");
    await typeCharacter(minutesInput, "a");
    await typeCharacter(minutesInput, "r");
    await typeCharacter(minutesInput, "7");
    expect(minutesInput.value).toBe("27");

    await typeCharacter(secondsInput, "5");
    await typeCharacter(secondsInput, "b");
    await typeCharacter(secondsInput, "a");
    await typeCharacter(secondsInput, "r");
    await typeCharacter(secondsInput, "4");
    expect(secondsInput.value).toBe("54");

    // 54+27*60+12*3600 = 44874
    expect(wrapper.emitted("update:modelValue")?.at(-1)).toEqual([44874]);
  });
  it("Only emits focus out when selecting outside the whole duration component.", async () => {
    const wrapper = mount(NumericalInput, {
      props: {
        modelValue: 42,
        inputStyle: "DurationHMS",
      },
    });
    const outside = document.createElement("input");
    document.body.appendChild(outside);

    const hoursInput = wrapper.vm.$refs.hoursInput;
    const minutesInput = wrapper.vm.$refs.minutesInput;
    const secondsInput = wrapper.vm.$refs.secondsInput;

    //hoursInput.focus()
    // shift focus from hours to minutes
    triggerFocusOut(hoursInput, minutesInput);
    // Nothing emitted at component level
    expect(wrapper.emitted("focusout")).toBeUndefined();

    // shift focus from minutes to seconds
    triggerFocusOut(minutesInput, secondsInput);
    // Nothing emitted at component level
    expect(wrapper.emitted("focusout")).toBeUndefined();

    // shift focus from seconds to outside
    triggerFocusOut(secondsInput, outside);
    // Now the focusout is emitted
    expect(wrapper.emitted("focusout")).toHaveLength(1);
  });
});
