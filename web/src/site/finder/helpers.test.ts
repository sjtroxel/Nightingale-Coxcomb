// @vitest-environment node
// What a finder trial's page says of ages, kinds and changes (Phase 6.5 IMPLEMENTATION doc sections 6 and 8).
import { describe, expect, it } from "vitest";
import { agesOf, kindOf } from "./facts";
import { linesOf, sumOf } from "./text";
import { sayFrom } from "../words";

const say = sayFrom();
const ages = (minimumAge: string | null, maximumAge: string | null) =>
  say(...agesOf({ minimumAge, maximumAge }));

describe("a trial's ages in words", () => {
  it.each([
    ["1 Year", "21 Years", "1 to 21 years"],
    ["365 Days", "30 Years", "1 to 30 years"],
    ["12 Months", "18 Years", "1 to 18 years"],
    ["6 Months", "21 Years", "6 months to 21 years"],
    ["18 Months", null, "18 months and older"],
    ["12 Years", null, "12 years and older"],
    ["0 Days", "18 Years", "0 to 18 years"],
    [null, "1 Year", "Up to 1 year"],
    [null, "1 Month", "Up to 1 month"],
    [null, null, "Any age"],
    ["N/A", "N/A", "Any age"],
  ])("%s, %s: %s", (from, to, words) => {
    expect(ages(from, to)).toBe(words);
  });
});

it("says a trial's kind by what its record says", () => {
  expect(kindOf({ type: "INTERVENTIONAL", purpose: "TREATMENT" })).toBe("kind-treats");
  expect(kindOf({ type: "OBSERVATIONAL", purpose: null })).toBe("kind-watches");
  expect(kindOf({ type: "INTERVENTIONAL", purpose: "SUPPORTIVE_CARE" })).toBe("kind-other");
  expect(kindOf({ type: null, purpose: null })).toBe("kind-other");
});

describe("the sum that notices a change", () => {
  it("is the known one for a known text, with the text's length", () => {
    expect(sumOf("")).toBe("0-811c9dc5");
    expect(sumOf("foobar")).toBe("6-bf9cf968"); // FNV-1a's published test value
  });
  it("differs for a sign, a space and two words that trade places", () => {
    const all = ["Age < 18", "Age > 18", "Age  < 18", "18 < Age"].map(sumOf);
    expect(new Set(all).size).toBe(4);
  });
});

it("shows a text's lines without the format's marks, and keeps what is under what", () => {
  expect(
    linesOf("Inclusion:\r\n\n* Age \\>= 2 \n  * CrCl \\&lt; 60\n\n<!-- -->\n\n1\\. 5 \\* 10\\^9 & \\\\ up"),
  ).toEqual(["Inclusion:", "* Age >= 2", "  * CrCl < 60", "1. 5 * 10^9 & \\ up"]);
});
