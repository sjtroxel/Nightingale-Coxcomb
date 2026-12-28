/** What a page says of a trial's ages and its kind, by what the record itself says. Keys and values for the site's copy. */
import type { Study } from "./rules";

/** "365 Days" is a year, and so is "12 Months"; anything that is not a whole number of years keeps its own unit. */
function age(limit: string | null): { count: number; years: boolean; words: string } | null {
  const found = /^(\d+) ([A-Z][a-z]+?)s?$/.exec(limit ?? "");
  if (found === null) return null;
  const [count, unit] = [Number(found[1]), found[2]!.toLowerCase()];
  const inYear: Record<string, number> = { year: 1, month: 12, day: 365 };
  const years = count / (inYear[unit] ?? Number.NaN);
  if (count === 0 || Number.isInteger(years)) {
    const whole = count === 0 ? 0 : years;
    return { count: whole, years: true, words: `${whole} ${whole === 1 ? "year" : "years"}` };
  }
  return { count, years: false, words: `${count} ${unit}${count === 1 ? "" : "s"}` };
}

export function agesOf(study: Pick<Study, "minimumAge" | "maximumAge">): [string, Record<string, string>] {
  const from = age(study.minimumAge);
  const to = age(study.maximumAge);
  if (from !== null && to !== null)
    return ["ages-range", { from: from.years && to.years ? String(from.count) : from.words, to: to.words }];
  if (from !== null) return ["ages-from", { from: from.words }];
  if (to !== null) return ["ages-to", { to: to.words }];
  return ["ages-any", {}];
}

export function kindOf(study: Pick<Study, "type" | "purpose">): string {
  if (study.purpose === "TREATMENT") return "kind-treats";
  return study.type === "OBSERVATIONAL" ? "kind-watches" : "kind-other";
}
