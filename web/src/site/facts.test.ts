// @vitest-environment node
// Every number taken from a record is still in that record, in the same words (Phase 6 Part B IMPLEMENTATION doc section 8 item 2).
import { readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import facts from "./facts.json";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const flat = (text: string) => text.replace(/\s+/g, " ");
/** The numbers that some records say in words. */
const SPELLED: Record<string, number> = { both: 2, three: 3, four: 4, five: 5, ten: 10, twenty: 20 };

describe("the facts", () => {
  it.each(Object.entries(facts))("%s is in its file, in the words it was taken from", (_name, one) => {
    expect(flat(readFileSync(join(ROOT, one.file), "utf8"))).toContain(flat(one.words));
    if (typeof one.value === "string") return expect(one.words).toContain(one.value);
    const numbers = [
      ...[...one.words.matchAll(/\d+(?:[.,]\d+)*/g)].map(([found]) => Number(found.replace(/,/g, ""))),
      ...one.words
        .toLowerCase()
        .split(/[^a-z]+/)
        .flatMap((word) => SPELLED[word] ?? []),
    ];
    expect(numbers).toContain(one.value);
  });
});
