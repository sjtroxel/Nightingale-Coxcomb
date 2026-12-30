// @vitest-environment node
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MAX_CHARACTERS, MAX_SENTENCES, readAsked } from "./contract";
import { MAX_PIECE, cut } from "./cut";

const ROOT = resolve(fileURLToPath(new URL(".", import.meta.url)), "../../..");
const json = (file: string) => JSON.parse(readFileSync(resolve(ROOT, file), "utf8")) as unknown;
const STORIES = ["all", "medullo", "nb", "osteo"].map(
  (id) => json(`demo/stories/${id}/story-v1.json`) as { text: string; sentences: string[] },
);
const CASES = ["development", "b", "reserve"].flatMap(
  (set) => (json(`demo/situation/cases/${set}.json`) as { cases: { id: string; text: string }[] }).cases,
);
const trimmed = (text: string) => cut(text).map((piece) => piece.trim());

afterEach(() => vi.unstubAllGlobals());

describe("what a parent wrote, cut into sentences", () => {
  it("cuts the four stories as their records do", () => {
    for (const { text, sentences } of STORIES) expect(trimmed(text)).toEqual(sentences);
    expect(STORIES.flatMap(({ sentences }) => sentences)).toHaveLength(57);
  });

  const odd = [
    "",
    " \n\n ",
    "\n\n  He is six.\n\n\nIt came back.  \n",
    "no full stops ".repeat(200),
    "x".repeat(MAX_CHARACTERS),
    "🙂".repeat(MAX_CHARACTERS / 2),
    `${"a b\n".repeat(400)}end`,
    "He is six.\r\nIt came back.\r\n",
    `${"word ".repeat(70)}, ${"word ".repeat(70)}`,
  ];
  it("loses nothing: the pieces joined together are the text", () => {
    for (const text of [...odd.filter((text) => text.trim() !== ""), ...CASES.map(({ text }) => text)]) {
      const pieces = cut(text);
      expect(pieces.join("")).toBe(text);
      expect(pieces.length).toBeLessThanOrEqual(MAX_SENTENCES);
      for (const piece of pieces) expect(piece.trim()).not.toBe("");
      // What the page cuts, the function takes.
      const asked = { version: 1, nct: "NCT05645718", sum: "1-a", sentences: pieces, consent: true };
      expect(readAsked(asked)).not.toBeNull();
    }
  });

  it("finds nothing in an empty box", () => {
    expect(cut("")).toEqual([]);
    expect(cut(" \n\t\n ")).toEqual([]);
  });

  it("does not end a sentence at a short form", () => {
    const text = "We saw Dr. Smith at St. Jude. Mrs. Lee drove us, it was him vs. The clock.";
    expect(trimmed(text)).toEqual([
      "We saw Dr. Smith at St. Jude.",
      "Mrs. Lee drove us, it was him vs. The clock.",
    ]);
    // Words that only end like one.
    expect(trimmed("It is in her chest. The scan showed it.")).toHaveLength(2);
  });

  it("takes each line of a list as its own", () => {
    expect(trimmed("Age 6\nStage 3\n\nNo transplant")).toEqual(["Age 6", "Stage 3", "No transplant"]);
  });

  it("cuts a long piece at a comma or an 'and', or else at a space", () => {
    const words = (count: number) => "word ".repeat(count);
    const comma = cut(`${words(40).trim()}, ${words(40)}`);
    expect(comma[0]).toBe(`${words(40).trim()}, `);
    expect(cut(`${words(40)}and ${words(40)}`)[1]!.startsWith("and word")).toBe(true);
    for (const piece of cut(words(300))) expect(piece.trim().length).toBeLessThanOrEqual(MAX_PIECE);
    expect(cut(words(300))[0]!.endsWith("word ")).toBe(true);
    // A number is not cut in two at its comma.
    expect(cut(`${words(40)}platelets 150,000 ${words(40)}`).some((piece) => piece.endsWith("150,"))).toBe(
      false,
    );
  });

  it("never cuts one character in two", () => {
    // After one letter, the place to cut falls in the middle of a face.
    for (const text of ["🙂".repeat(400), `a${"🙂".repeat(400)}`])
      for (const piece of cut(text)) expect(piece).toMatch(/^a?(?:🙂)+$/u);
  });

  it("works in a browser that doesn't know sentences", () => {
    vi.stubGlobal("Intl", {});
    const text = "He is six. It came back!\nWe saw Dr. Smith. Is it bad? He said “no.” Then we left";
    expect(cut(text).join("")).toBe(text);
    expect(trimmed(text)).toEqual([
      "He is six.",
      "It came back!",
      "We saw Dr. Smith.",
      "Is it bad?",
      "He said “no.”",
      "Then we left",
    ]);
  });
});
