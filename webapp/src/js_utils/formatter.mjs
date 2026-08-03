// Generic functions for formatting

/**
 * Format a single number into a human-readable string.
 * Uses exponential notation for very large/small numbers.
 *
 * @param {number} num - The number to format.
 * @param {number} [maxDigits=4] - Maximum number of digits in of the formatted string.
 * @returns {string} - Formatted number as a string.
 */
export function formatNumber(num, maxDigits = 4) {
  if (typeof num !== "number" || isNaN(num)) return String(num);

  // First convert to just a number
  const normal = String(num);
  // Use toPrecision to handle rounding and turnign to exponential
  const rounded = num.toPrecision(maxDigits);

  // Return whichever string is shorter, preventing trailing zeros on decimals
  return rounded.length < normal.length ? rounded : normal;
}

/**
 * Recursively format numbers inside arrays or objects.
 *
 * @param {any} value - Value to format (number, array, object, or other).
 * @param {number} [maxDigits=4] - Maximum number of digits in each number of the formatted string.
 * @returns {string} - A formatted display string.
 */
export function formatValue(value, maxDigits = 4) {
  if (Array.isArray(value)) {
    const items = value.map((val) => formatValue(val, maxDigits));
    return `[${items.join(", ")}]`;
  }
  if (typeof value === "object" && value !== null) {
    const entries = Object.entries(value).map(([key, val]) => {
      return `${key}: ${formatValue(val, maxDigits)}`;
    });
    return `{${entries.join(", ")}}`;
  }

  // Attempt to coerce to number as numbers in input boxes may be represented as strings
  let asNum = Number(value);
  if (!Number.isNaN(asNum)) {
    return formatNumber(asNum, maxDigits);
  }
  // Only if the string will not coerce to a number do we output the value.
  return value;
}

/**
 * Format a date from a unix timestamp in s
 *
 * @param {number} - Unix timestamp in s
 * @returns {string} - A formatted date and time string.
 */
export function formatDate(timestamp) {
  // Multiply by 1000 as JS uses ms not s
  let d = new Date(timestamp * 1000);
  // Convert to a string in a very javascript way!
  let yyyy = d.getFullYear();
  let mm = d.getMonth() + 1;
  let dd = d.getDate();
  let HH = d.getHours().toString().padStart(2, "0");
  let MM = d.getMinutes().toString().padStart(2, "0");
  return `${HH}:${MM} ${dd}/${mm}/${yyyy}`;
}

/**
 * Format a duration given in seconds as "MM:SS", or "HH:MM:SS" once it
 * reaches an hour or more.
 *
 * Returns null if given null/undefined, so callers can decide how to
 * represent "no duration yet" rather than this function guessing.
 * @param {number} - Duration in seconds
 * @returns {string} - A formatted duration with hours, mins, and seconds
 */
export function formatDuration(duration) {
  if (duration == null || isNaN(duration)) return "Not known";

  const h = Math.floor(duration / 3600);
  const m = Math.floor((duration % 3600) / 60);
  const s = Math.floor(duration % 60);

  const m_pad = String(m).padStart(2, "0");
  const s_pad = String(s).padStart(2, "0");

  if (h > 0) return `${h}h ${m_pad}m ${s_pad}s`;
  if (m > 0) return `${m_pad}m ${s_pad}s`;
  return `${s_pad}s`;
}