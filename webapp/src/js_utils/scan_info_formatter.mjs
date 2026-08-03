// Functions for formatting live scan info into clear, front end style
import { formatValue } from "./formatter.mjs";

/**
 * Format a raw value for display.
 *
 * - Arrays are joined with " x ", e.g. [1024, 768] -> "1024 x 768"
 * - Booleans become "Yes" / "No"
 * - null/undefined become an em dash "—"
 * - Anything else is returned unchanged
 */
export function formatInfoValue(val) {
  if (Array.isArray(val)) return val.join(" x ");
  if (typeof val === "boolean") return val ? "Yes" : "No";
  if (val === null || val === undefined) return "—";
  return val;
}

/**
 * Format a snake_case key into Title Case with spaces.
 *
 * e.g. "autofocus_dz" -> "Autofocus Dz"
 */
export function formatKey(key) {
  return key
    .split("_")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

/**
 * Flatten a (possibly nested) settings object into a single flat
 * { label: value } map, formatting both keys and values along the way.
 *
 * Nested objects are flattened with their parent key's context preserved in
 * the label (joined by ": "), rather than being merged in together and
 * losing that context. For example:
 *
 *   flattenGroup({
 *     key1: { inner_key: "foo", other_key: "bar" },
 *     key2: "foobar",
 *   })
 *
 * returns:
 *
 *   {
 *     "Key1: Inner Key": "foo",
 *     "Key1: Other Key": "bar",
 *     "Key2": "foobar",
 *   }
 *
 * This nests to arbitrary depth, e.g. a value three levels deep would be
 * labelled "Key1: Key2: Key3".
 *
 * :param obj: The object to flatten.
 * :param prefix: The (already-formatted) label context to prepend to each
 *     key at this level. Leave unset when calling from the top level.
 */
export function flattenGroup(obj, prefix = "") {
  const items = {};
  Object.entries(obj).forEach(([key, value]) => {
    const label = prefix ? `${prefix}: ${formatKey(key)}` : formatKey(key);
    if (value !== null && typeof value === "object" && !Array.isArray(value)) {
      Object.assign(items, flattenGroup(value, label));
    } else {
      items[label] = formatValue(value);
    }
  });
  return items;
}

/**
 * Convert raw scan settings into grouped display sections.
 *
 * The scan returns settings in a few places:
 * - `settings`: general scan parameters
 * - `stitching_settings`: stitching/output settings
 * - `save_resolution`: resolution of captured images
 *
 * These are normalised into sections containing a title and display rows.
 * This matches the data structure expected by the settings modal.
 */
export function formatScanSettings(scanDetails) {
  if (!scanDetails) return null;

  // Each formatter returns a set of sections. Link them together so the
  // modal receives one consistent object regardless of where settings came from.
  const sections = {
    ...formatGeneralSettings(scanDetails.settings),
    ...formatOutputSettings(scanDetails),
  };

  // Avoid rendering an empty settings panel when no data was available.
  return Object.keys(sections).length ? sections : null;
}

/**
 * Format the general scan settings section.
 *
 * Simple values become normal key/value rows. Nested objects are kept separate
 * and flattened later so their parent context is preserved in the label.
 */
function formatGeneralSettings(settings) {
  if (!settings) return {};

  const general = {};
  const nested = {};

  Object.entries(settings).forEach(([key, value]) => {
    // Objects represent groups of settings (for example camera parameters),
    // simple values can immediately become display rows.
    const isObject = value !== null && typeof value === "object" && !Array.isArray(value);

    if (isObject) {
      nested[key] = value;
    } else {
      // Convert backend keys like "exposure_time" into readable labels.
      general[formatKey(key)] = formatInfoValue(value);
    }
  });

  const sections = {};

  if (Object.keys(general).length) {
    // Use a key so this section has a set place in the modal,
    // while the title controls what the user sees.
    sections.general = {
      title: "General Settings",
      items: general,
    };
  }

  Object.entries(nested).forEach(([key, value]) => {
    // Nested settings can be arbitrarily deep, so flatten them into rows such
    // as "Camera: Exposure Time" instead of rendering "[object Object]".
    sections[key] = {
      title: formatKey(key),
      items: flattenGroup(value),
    };
  });

  return sections;
}

/**
 * Format stitching and output related settings.
 *
 * Combines:
 * - stitching_settings
 * - save_resolution
 *
 * into a single display section.
 */
function formatOutputSettings(scanDetails) {
  const output = {};

  if (scanDetails.stitching_settings) {
    Object.entries(scanDetails.stitching_settings).forEach(([key, value]) => {
      const isObject = value !== null && typeof value === "object" && !Array.isArray(value);

      if (isObject) {
        // Merge flattened nested stitching settings into the output object so
        // they appear as normal rows alongside simple stitching values.
        Object.assign(output, flattenGroup(value, formatKey(key)));
      } else {
        // Prefix simple values to make it clear they belong to stitching.
        output[`Stitching ${formatKey(key)}`] = formatInfoValue(value);
      }
    });
  }

  if (scanDetails.save_resolution) {
    // Resolution is stored as a plain number, but the UI expects a meaningful
    // display value with units.
    output["Save Resolution"] = `${formatInfoValue(scanDetails.save_resolution)} px`;
  }

  if (!Object.keys(output).length) return {};

  return {
    // Key keeps this section separate from user-defined setting keys.
    output: {
      title: "Output & Stitching",
      items: output,
    },
  };
}
