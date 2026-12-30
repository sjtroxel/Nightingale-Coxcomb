// @vitest-environment node
import { describe, expect, it } from "vitest";
import { checkAnswer } from "./check";
import { readAnswer } from "./contract";

const RULES = [2, 3, 5, 9];
const whole = (sentences: Record<number, unknown> = {}) => ({
  rules: RULES.map((rule) => ({ rule, sentences: sentences[rule] ?? [] })),
});
const check = (value: unknown, sentences = 4) =>
  checkAnswer(typeof value === "string" ? value : JSON.stringify(value), RULES, sentences);

describe("the check on the model's answer", () => {
  it("lets through the rules that have a sentence, in the trial's order", () => {
    expect(check(whole({ 9: [4], 3: [2, 1] }))).toEqual([
      [3, [1, 2]],
      [9, [4]],
    ]);
    const { rules } = whole({ 5: [1] });
    expect(check({ rules: [...rules].reverse() })).toEqual([[5, [1]]]);
  });

  it("takes an answer with nothing beside any rule as an answer", () => {
    expect(check(whole())).toEqual([]);
  });

  it("drops repeats and keeps three sentences at most", () => {
    expect(check(whole({ 2: [4, 4, 1, 1] }))).toEqual([[2, [1, 4]]]);
    expect(check(whole({ 2: [1, 2, 3, 4] }))).toEqual([[2, [1, 2, 3]]]);
  });

  const { rules } = whole({ 3: [1] });
  const bad: [string, unknown][] = [
    ["words", "Your child can't take part in this trial."],
    ["words around it", `Here you are: ${JSON.stringify(whole())}`],
    ["words after it", `${JSON.stringify(whole())} I hope this helps.`],
    ["nothing", ""],
    ["half of it", JSON.stringify(whole()).slice(0, -9)],
    ["a list", []],
    ["null", null],
    ["a number", 3],
    ["another key", { ...whole(), note: "He may not qualify." }],
    ["another name", { answers: rules }],
    ["no rules", { rules: [] }],
    ["rules that are not a list", { rules: { 2: [1] } }],
    ["a rule left out", { rules: rules.slice(1) }],
    ["a rule twice", { rules: [...rules, rules[1]] }],
    ["a rule too many", { rules: [...rules, { rule: 4, sentences: [] }] }],
    ["another rule in its place", { rules: [...rules.slice(1), { rule: 4, sentences: [] }] }],
    ["a rule by name", { rules: [{ rule: "2", sentences: [] }, ...rules.slice(1)] }],
    ["a rule with a reason", { rules: [{ ...rules[0], reason: "seizure" }, ...rules.slice(1)] }],
    ["a rule without sentences", { rules: [{ rule: 2 }, ...rules.slice(1)] }],
    ["a null rule", { rules: [null, ...rules.slice(1)] }],
    ["a sentence that is not there", whole({ 3: [5] })],
    ["sentence 0", whole({ 3: [0] })],
    ["a sentence below 0", whole({ 3: [-1] })],
    ["half a sentence", whole({ 3: [1.5] })],
    ["a sentence in words", whole({ 3: ["1"] })],
    ["HTML for a sentence", whole({ 3: ["<img src=x onerror=alert(1)>"] })],
    ["a list in a list", whole({ 3: [[1]] })],
    ["null for a sentence", whole({ 3: [null] })],
    ["one sentence and no list", whole({ 3: 1 })],
    ["a number past all numbers", JSON.stringify(whole({ 3: [1] })).replace("[1]", "[1e999]")],
  ];
  it.each(bad)("throws the whole answer away for %s", (_, value) => {
    expect(check(value)).toBeNull();
  });

  // Whatever is put in place of any part of a good answer, what comes out is null or whole numbers in range.
  it("lets nothing but numbers through, whichever part is something else", () => {
    const good = whole({ 2: [1, 2], 3: [1], 5: [4], 9: [2, 3, 4] });
    const others = ["x", "<b>", "", -1, 0, 1, 2.5, 5, 1e21, true, null, [], [1], {}, { rule: 2 }, "2"];
    const spots: (string | number)[][] = [];
    const walk = (value: unknown, path: (string | number)[]) => {
      spots.push(path);
      if (typeof value === "object" && value !== null)
        for (const key of Object.keys(value))
          walk((value as Record<string, unknown>)[key], [...path, Array.isArray(value) ? Number(key) : key]);
    };
    walk(good, []);
    let tried = 0;
    for (const path of spots)
      for (const other of others) {
        const copy = { all: structuredClone(good) as unknown };
        let at = copy as unknown as Record<string | number, unknown>;
        const keys = ["all", ...path];
        for (const key of keys.slice(0, -1)) at = at[key] as Record<string | number, unknown>;
        at[keys.at(-1)!] = other;
        tried += 1;
        const out = check(copy.all as object);
        if (out === null) continue;
        expect(JSON.stringify(out)).toMatch(/^[[\],\d]*$/);
        for (const [rule, own] of out) {
          expect(RULES).toContain(rule);
          for (const n of own) expect([1, 2, 3, 4]).toContain(n);
        }
        // And the page's own reading of it agrees.
        expect(readAnswer({ version: 1, beside: out }, new Set(RULES), 4)).toEqual({ beside: out });
      }
    expect(tried).toBeGreaterThan(300);
  });
});
