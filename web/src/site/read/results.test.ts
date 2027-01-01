// @vitest-environment node
// The results reader on the committed files, and on copies with one thing wrong (Phase 6 Part B IMPLEMENTATION doc section 4).
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterAll, describe, expect, it } from "vitest";
import { SETUPS, loadResults } from "./results";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../..");
const MAIN = "benchmark/results/eval-v1-arm5.json";
const EXTRAS = "benchmark/results/eval-v1-extras.json";
const FILES = [
  MAIN,
  EXTRAS,
  "benchmark/results/eval-v1-arm5-extras.json",
  ...["haiku", "sonnet", "opus", "base", "fine"].map(
    (run) => `benchmark/runs/official/eval-v1-${run}/run.json`,
  ),
];
const made: string[] = [];
afterAll(() => made.forEach((folder) => rmSync(folder, { recursive: true })));

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Json = any;

function withChange(file: string, change: (value: Json) => void): string {
  const root = mkdtempSync(join(tmpdir(), "nc-results-"));
  made.push(root);
  for (const name of FILES) {
    const value = JSON.parse(readFileSync(join(ROOT, name), "utf8")) as Json;
    if (name === file) change(value);
    mkdirSync(dirname(join(root, name)), { recursive: true });
    writeFileSync(join(root, name), JSON.stringify(value));
  }
  return root;
}

describe("the results as committed", () => {
  const results = loadResults(ROOT);

  it("hold the five setups' counts of the same 959 judgments, and what always answering the same would get", () => {
    expect(SETUPS.map((id) => results.scored[id].accuracy.count)).toEqual([759, 742, 710, 678, 563]);
    for (const id of SETUPS) expect(results.scored[id].accuracy.of).toBe(959);
    expect([results.floor.count, results.floor.of, results.patients]).toEqual([624, 959, 53]);
  });

  it("hold the three comparisons, in order, with the rule's own words", () => {
    expect(results.primaries.map((p) => [p.name, p.a, p.b, p.countA - p.countB])).toEqual([
      ["P1", "open-base", "claude-haiku-5-5", -147],
      ["P2", "open-fine-tuned", "open-base", 115],
      ["P3", "claude-opus-5-5", "claude-haiku-5-5", 49],
    ]);
    for (const p of results.primaries) expect(p.wording).toBe("distinguishable on this benchmark");
    expect(results.secondaries).toHaveLength(13);
    expect([results.teacherRule.a, results.teacherRule.b, results.teacherRule.holds]).toEqual([
      "teacher",
      "open-base",
      true,
    ]);
  });

  it("hold what the page sets beside a score", () => {
    expect(SETUPS.map((id) => results.scored[id].notEnough.count)).toEqual([141, 120, 102, 72, 171]);
    expect(SETUPS.map((id) => results.scored[id].notEnoughSaid)).toEqual([163, 143, 125, 86, 363]);
    expect(results.days).toEqual({ first: "2026-12-16", fine: "2026-12-20" });
    expect(SETUPS.map((id) => results.scored[id].keptOutFound.count)).toEqual([25, 27, 28, 24, 15]);
    expect(SETUPS.map((id) => results.scored[id].unusableCount)).toEqual([0, 2, 13, 32, 83]);
    expect(results.haikuRuns.map((run) => run.count)).toEqual([710, 733, 706, 693, 717]);
    expect(results.pricesRead).toBe("2026-12-10");
    expect(results.scored["open-fine-tuned"].oneTimeUsd).toBe("3.56");
    expect(results.excluded).toHaveLength(56);
    expect(results.tokens["open-base"].thinking).toBeNull();
  });
});

describe("a file with something wrong is refused, and the message says where", () => {
  const opus = "claude-opus-5-5";
  it.each<[string, string, (value: Json) => void, RegExp]>([
    ["another schema", MAIN, (v) => (v.schema = "x"), /schema/],
    ["a key it does not know", MAIN, (v) => (v.more = 1), /unknown key "more"/],
    ["a setup gone", MAIN, (v) => delete v.results[opus], /missing key "claude-opus-5-5"/],
    [
      "a count that is not its share",
      MAIN,
      (v) => (v.results[opus].figures.accuracy.count = 760),
      /accuracy: is not its count over its total/,
    ],
    [
      "answers that do not add up",
      MAIN,
      (v) => Object.assign(v.results[opus].figures.rates["wrong label"], { count: 199, value: 199 / 959 }),
      /do not add up/,
    ],
    [
      "an interval the wrong way round",
      MAIN,
      (v) => (v.results[opus].figures.accuracy.interval.low = 0.9),
      /the wrong way round/,
    ],
    [
      "words that are not the interval's",
      MAIN,
      (v) => (v.comparisons.primaries[2].result.wording = "not distinguishable on this benchmark"),
      /words that are not its interval's/,
    ],
    [
      "a difference of other counts",
      MAIN,
      (v) => (v.comparisons.primaries[1].result.comparison.difference.numerator_a = 679),
      /not the difference of the two setups' own counts/,
    ],
    [
      "a teacher rule that its interval does not bear out",
      MAIN,
      (v) => (v.comparisons.teacher_rule.holds = false),
      /does not follow from its interval/,
    ],
    ["the comparisons in another order", MAIN, (v) => v.comparisons.primaries.reverse(), /in order/],
    [
      "a first run that is not the official one",
      EXTRAS,
      (v) => v.haiku_runs.runs.reverse(),
      /not the official one/,
    ],
    [
      "prices of two days",
      EXTRAS,
      (v) => (v.runs["eval-v1-opus"].prices.date_read = "2026-12-11"),
      /more than one day/,
    ],
  ])("%s", (_name, file, change, message) => {
    expect(() => loadResults(withChange(file, change))).toThrow(message);
  });
});
