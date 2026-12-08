/**
 * The page's numbers, formatted in one place and never typed into a sentence (Phase 1.5 IMPLEMENTATION doc section
 * 12.1). Everything is done on integers, by hand: `Intl` and `toLocaleString` give different output under different
 * runtime locale data, and a float `toFixed` can round a value like 0.8345 the wrong way.
 */

/** A whole number with a comma for thousands: 1015 is "1,015". */
export function formatCount(n: number): string {
  if (!Number.isSafeInteger(n) || n < 0) throw new Error(`formatCount: ${n} is not a non-negative integer`);
  const digits = String(n);
  let out = "";
  for (let i = 0; i < digits.length; i += 1) {
    if (i > 0 && (digits.length - i) % 3 === 0) out += ",";
    out += digits[i];
  }
  return out;
}

/**
 * A proportion as tenths of a percent, rounded half up: 0.872906 is 873. The file's values have six places, so the
 * value is first taken as exact millionths (an integer), and the rounding is done on that integer.
 */
export function percentTenths(value: number): number {
  if (!Number.isFinite(value) || value < 0 || value > 1)
    throw new Error(`percentTenths: ${value} is not a proportion between 0 and 1`);
  const millionths = Math.round(value * 1e6);
  return Math.floor((millionths + 500) / 1000);
}

/** A proportion as a percent to one decimal place: 0.872906 is "87.3%". */
export function formatPercent(value: number): string {
  const tenths = percentTenths(value);
  return `${Math.floor(tenths / 10)}.${tenths % 10}%`;
}

/**
 * The interval's confidence level as a percent, with no decimal when it is whole: 0.95 is "95%", 0.983 is "98.3%".
 * Added 2026-12-08 (Opus's review of step 5): the slot {level}, so the "95" in his gloss comes from the file.
 */
export function formatLevel(value: number): string {
  const tenths = percentTenths(value);
  return tenths % 10 === 0 ? `${tenths / 10}%` : formatPercent(value);
}

/** The interval's two ends, each to one decimal place: "83.4% to 90.7%". */
export function formatInterval(low: number, high: number): string {
  return `${formatPercent(low)} to ${formatPercent(high)}`;
}
