// @vitest-environment node
import { describe, expect, it } from "vitest";
import { MAX_CHARACTERS, MAX_SENTENCES, REASONS, readAnswer, readAsked } from "./contract";

const asked = {
  version: 1,
  nct: "NCT05645718",
  sum: "5769-3f07e50",
  sentences: ["He is seven.", "It came back."],
  consent: true,
};

describe("what the page may send", () => {
  it("is read as it is", () => {
    expect(readAsked(structuredClone(asked))).toEqual(asked);
  });

  it("may fill the box, and no more", () => {
    const half = "x".repeat(MAX_CHARACTERS / 2);
    expect(readAsked({ ...asked, sentences: [half, half] })).not.toBeNull();
    expect(readAsked({ ...asked, sentences: [half, `${half}x`] })).toBeNull();
    expect(readAsked({ ...asked, sentences: Array(MAX_SENTENCES).fill("a") })).not.toBeNull();
    expect(readAsked({ ...asked, sentences: Array(MAX_SENTENCES + 1).fill("a") })).toBeNull();
  });

  it.each([
    ["no consent", { ...asked, consent: false }],
    ["consent in words", { ...asked, consent: "true" }],
    ["one thing more", { ...asked, name: "someone" }],
    ["one thing less", { version: 1, nct: asked.nct, sum: asked.sum, sentences: asked.sentences }],
    ["another version", { ...asked, version: 2 }],
    ["no trial's number", { ...asked, nct: "../../etc/passwd" }],
    ["a number with more after it", { ...asked, nct: "NCT05645718\n" }],
    ["no sum", { ...asked, sum: "" }],
    ["no sentence", { ...asked, sentences: [] }],
    ["an empty sentence", { ...asked, sentences: ["He is seven.", "  "] }],
    ["a sentence that is no text", { ...asked, sentences: [7] }],
    ["one text", { ...asked, sentences: "He is seven." }],
    ["a list", [asked]],
    ["null", null],
  ])("is refused with %s", (_, value) => {
    expect(readAsked(value)).toBeNull();
  });
});

describe("what the page may use of the answer", () => {
  const rules = new Set([2, 3]);
  it("is each reason it knows, and no other", () => {
    for (const reason of REASONS) expect(readAnswer({ version: 1, reason }, rules, 2)).toEqual({ reason });
    expect(readAnswer({ version: 1, reason: "He may not qualify" }, rules, 2)).toEqual({
      reason: "unreadable",
    });
  });

  it.each([
    ["words", { version: 1, beside: "none" }],
    ["a rule that is not on the page", { version: 1, beside: [[4, [1]]] }],
    [
      "a rule twice",
      {
        version: 1,
        beside: [
          [2, [1]],
          [2, [2]],
        ],
      },
    ],
    ["a sentence nobody wrote", { version: 1, beside: [[2, [5]]] }],
    ["four sentences", { version: 1, beside: [[2, [1, 2, 3, 4]]] }],
    ["a sentence twice", { version: 1, beside: [[2, [1, 1]]] }],
    ["a rule with nothing", { version: 1, beside: [[2, []]] }],
    ["words beside a rule", { version: 1, beside: [[2, ["<b>"]]] }],
    ["both an answer and a reason", { version: 1, beside: [], reason: "day" }],
    ["another version", { version: 2, beside: [] }],
    ["an error page", "<!doctype html>"],
  ])("is nothing at all with %s", (_, value) => {
    expect(readAnswer(value, rules, 4)).toEqual({ reason: "unreadable" });
  });
});
