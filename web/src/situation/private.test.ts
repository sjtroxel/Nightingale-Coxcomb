// @vitest-environment node
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { lookFor } from "./private";

const ROOT = resolve(fileURLToPath(new URL(".", import.meta.url)), "../../..");
const kinds = (text: string) => lookFor(text).map(({ kind, words }) => [kind, words]);

describe("what the page looks for before anything is sent", () => {
  const found: [string, string, string][] = [
    ["date", "He was born on 3/14/2019 here", "3/14/2019"],
    ["date", "born 14-3-19, a boy", "14-3-19"],
    ["date", "born 2019-03-14", "2019-03-14"],
    ["date", "born March 14, 2019 at home", "March 14, 2019"],
    ["date", "born march 14th 2019", "march 14th 2019"],
    ["date", "born Sept. 4 '19", "Sept. 4 '19"],
    ["date", "the 14th of March, 2019", "14th of March, 2019"],
    ["phone", "call me at (555) 555-0100 please", "(555) 555-0100"],
    ["phone", "call 555-555-0100", "555-555-0100"],
    ["email", "write to someone@example.com.", "someone@example.com"],
    ["phone", "Call me at 555-0142 or", "555-0142"],
    ["number", "Her chart is 44-81-2093.", "44-81-2093"],
    ["number", "Her record number is MRN 88213 at", "MRN 88213"],
    ["number", "it says mrn: 4471", "mrn: 4471"],
    ["number", "patient ID 30912", "patient ID 30912"],
    ["number", "his record number is A4471-B", "record number is A4471-B"],
    ["number", "his record is 00482913", "00482913"],
    ["number", "his number is 123-45-6789", "123-45-6789"],
  ];
  it.each(found)("finds a %s in %j", (kind, text, words) => {
    expect(kinds(text)).toEqual([[kind, words]]);
    const [one] = lookFor(text);
    expect(text.slice(one!.at, one!.at + words.length)).toBe(words);
  });

  const fine = [
    "She was diagnosed in March 2019.",
    "Going in on January 19.",
    "Her platelets were 150,000 and her counts 0.5.",
    "He is 6 1/2 and takes 2 mg every 12 hours.",
    "It grew 1.2 x 3.4 x 5.6 cm in 2-3 weeks.",
    "The mutation is H3 K27M and BRAF V600E.",
    "The study is NCT0564.",
    "We may 1 day go home. In May 20 of us went.",
    "NCI's line is 1-800-422-6237.",
    "He was on ACNS0831 and AALL-1731, cycles 1-2-3.",
    "Her record was good and the chart has 4 pages. The patient is 7.",
    "Between 100-150 a day, from 2024-2025.",
    "They said to call 1-800-555-0100 and he is six.",
  ];
  it.each(fine)("finds nothing in %j", (text) => {
    expect(lookFor(text)).toEqual([]);
  });

  it("finds each of several, in the order they stand, and none twice", () => {
    const text = "Born 3/14/2019. Call 555-555-0100 or 555-555-0100, or a@example.com. Record 1234567890.";
    expect(kinds(text)).toEqual([
      ["date", "3/14/2019"],
      ["phone", "555-555-0100"],
      ["phone", "555-555-0100"],
      ["email", "a@example.com"],
      ["number", "1234567890"],
    ]);
    expect(new Set(lookFor(text).map(({ at }) => at)).size).toBe(5);
  });

  it("says once what two patterns find", () => {
    expect(kinds("write to a5555550100@example.com")).toEqual([["email", "a5555550100@example.com"]]);
  });

  it("finds nothing in a made-up situation, which hold no such thing", () => {
    for (const set of ["development", "b", "reserve"]) {
      const file = resolve(ROOT, `demo/situation/cases/${set}.json`);
      const { cases } = JSON.parse(readFileSync(file, "utf8")) as { cases: { text: string }[] };
      for (const { text } of cases) expect(kinds(text)).toEqual([]);
    }
  });
});
