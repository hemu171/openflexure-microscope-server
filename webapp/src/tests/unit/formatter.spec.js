import { describe, expect, it } from "vitest";
import { flattenGroup, formatValue } from "../../js_utils/formatter.mjs";

describe("formatValue", () => {
  it.each([true, false, null, undefined, "", "  ", "Auto"])("preserves %j as text", (value) => {
    expect(formatValue(value)).toBe(String(value));
  });

  it("rounds numbers and numeric strings with the requested precision", () => {
    expect(formatValue(1.23456, 3)).toBe("1.23");
    expect(formatValue(" 1.23456 ", 3)).toBe("1.23");
    expect(formatValue("0")).toBe("0");
  });

  it("preserves the meaning of nested settings", () => {
    expect(formatValue([false, { mode: null, offset: 0 }])).toBe(
      "[false, {mode: null, offset: 0}]",
    );
    expect(flattenGroup({ camera: { auto_gain: false, exposure: null } })).toEqual({
      "Camera: Auto Gain": "false",
      "Camera: Exposure": "null",
    });
  });
});
