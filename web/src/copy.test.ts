import { describe, expect, it } from "vitest";
import { CopyError, copy, entriesOf, entryOf, fillSlots, isPlaceholder, readCopy, slotsIn } from "./copy";

/** A page of the made-up files below. */
const PAGE = "skeleton";

/** One valid entry, with anything in `over` changed. */
function entry(over: Record<string, unknown> = {}): Record<string, unknown> {
  return { key: "one", voice: "own", text: "Some words.", ...over };
}

/** A file holding a single page of these entries. */
function file(...entries: Record<string, unknown>[]): unknown {
  return { pages: { [PAGE]: { entries } } };
}

const everyEntry = Object.entries(copy).flatMap(([page, entries]) =>
  entries.map((one) => ({ page, ...one })),
);

describe("the copy file", () => {
  // This test fails while any entry still holds a `[his: ...]` placeholder. It is the gate that keeps a page from
  // landing without his words (Phase 1.5 IMPLEMENTATION doc section 12.3). Since 2027-01-01 it reads every page's.
  it("his words are written", () => {
    const unwritten = everyEntry.filter((e) => isPlaceholder(e.text)).map((e) => `${e.page}/${e.key}`);
    expect(unwritten).toEqual([]);
  });

  it("quotes the five papers NIH asks to have cited and ClinicalTrials.gov twice, each with its source, and nothing else", () => {
    const quoted = everyEntry.filter((e) => e.voice === "quoted");
    expect(quoted.map((e) => `${e.page}/${e.key}`)).toEqual([
      "site/source-disclaimer",
      "methods/citation",
      "methods/cited-sigir-1",
      "methods/cited-sigir-2",
      "methods/cited-sigir-3",
      "methods/cited-trec",
      "site-methods/asked-linking",
    ]);
    for (const entry of quoted) expect(entry.source).toBeTruthy();
  });
});

describe("isPlaceholder", () => {
  it("knows the marker anywhere in a text", () => {
    expect(isPlaceholder("[his: a sentence]")).toBe(true);
    expect(isPlaceholder("Some words. [his: more]")).toBe(true);
    expect(isPlaceholder("A sentence he wrote.")).toBe(false);
    expect(isPlaceholder("")).toBe(false);
  });
});

describe("readCopy", () => {
  it("reads a valid file", () => {
    const read = readCopy(
      file(
        entry(),
        entry({ key: "two", text: "{a} and {b}", slots: ["a", "b"] }),
        entry({ key: "three", voice: "quoted", source: "somewhere", text: "Quoted." }),
        entry({ key: "four", allow: [{ term: "hope", reason: "a name" }] }),
      ),
    );
    expect(entriesOf(read, PAGE).map((e) => e.key)).toEqual(["one", "two", "three", "four"]);
    expect(entryOf(read, PAGE, "four").allow).toEqual([{ term: "hope", reason: "a name" }]);
    expect(entryOf(read, PAGE, "three").source).toBe("somewhere");
    expect(entryOf(read, PAGE, "one").source).toBeNull();
  });

  // Each refusal names the key (or the position) it is about.
  it.each([
    ["a file that is not an object", [], "the file must be an object"],
    ["an unknown top-level key", { pages: {}, extra: 1 }, 'the file: unknown key "extra"'],
    ["no pages", { pages: {} }, '"pages" must name at least one page'],
    ["a page that is not an object", { pages: { skeleton: [] } }, 'page "skeleton": must be an object'],
    [
      "an unknown page key",
      { pages: { skeleton: { entries: [entry()], extra: 1 } } },
      'page "skeleton": unknown key "extra"',
    ],
    ["a page with no entries", { pages: { skeleton: { entries: [] } } }, 'page "skeleton": "entries"'],
    [
      "an entry that is not an object",
      file("text" as unknown as Record<string, unknown>),
      "entry #1: must be an object",
    ],
    ["an entry with no key", file({ voice: "own", text: "x" }), 'entry #1: "key" must be'],
    ["an unknown entry key", file(entry({ extra: 1 })), 'entry "one": unknown key "extra"'],
    ["a missing voice", file({ key: "one", text: "x" }), 'entry "one": "voice" must be'],
    ["a voice that is neither", file(entry({ voice: "his" })), 'entry "one": "voice" must be'],
    ["a missing text", file({ key: "one", voice: "own" }), 'entry "one": "text" must be a string'],
    ["a text that is not a string", file(entry({ text: 3 })), 'entry "one": "text" must be a string'],
    ["a duplicate key", file(entry(), entry()), 'entry "one": duplicate key'],
    [
      "a quoted entry with no source",
      file(entry({ voice: "quoted" })),
      'entry "one": a quoted entry needs a "source"',
    ],
    ["an empty source", file(entry({ source: " " })), 'entry "one": "source" must be a non-empty string'],
    [
      "a slot in the text that is not declared",
      file(entry({ text: "{a}" })),
      'entry "one": the text uses {a}, which "slots" does not declare',
    ],
    [
      "a declared slot that is not in the text",
      file(entry({ slots: ["a"] })),
      'entry "one": "slots" declares {a}, which the text does not use',
    ],
    [
      "a slot named twice",
      file(entry({ text: "{a}", slots: ["a", "a"] })),
      'entry "one": "slots" names a slot twice',
    ],
    ["slots that are not a list", file(entry({ slots: "a" })), 'entry "one": "slots" must be a list'],
    ["an allow that is not a list", file(entry({ allow: "hope" })), 'entry "one": "allow" must be a list'],
    ["an allow item with no reason", file(entry({ allow: [{ term: "hope" }] })), 'allow #1: "reason"'],
    ["an allow item with no term", file(entry({ allow: [{ reason: "x" }] })), 'allow #1: "term"'],
    [
      "an unknown key in an allow item",
      file(entry({ allow: [{ term: "hope", reason: "x", more: 1 }] })),
      'allow #1: unknown key "more"',
    ],
  ])("refuses %s", (_name, value, message) => {
    expect(() => readCopy(value)).toThrow(CopyError);
    expect(() => readCopy(value)).toThrow(message);
  });
});

describe("slots", () => {
  it("finds each name once, in order", () => {
    expect(slotsIn("{a} of {b}, {a} again")).toEqual(["a", "b"]);
    expect(slotsIn("no slots, and a lone { brace } is not one")).toEqual([]);
  });

  it("fills every slot from the values it is given", () => {
    const read = readCopy(file(entry({ text: "{x} of {y} ({x})", slots: ["x", "y"] })));
    expect(fillSlots(entryOf(read, PAGE, "one"), { x: "1", y: "2" })).toBe("1 of 2 (1)");
  });

  it("refuses a slot with no value, naming it", () => {
    const read = readCopy(file(entry({ text: "{x} of {y}", slots: ["x", "y"] })));
    expect(() => fillSlots(entryOf(read, PAGE, "one"), { x: "1" })).toThrow("no value for the slot {y}");
  });
});

describe("entryOf", () => {
  it("refuses a key the page does not have, naming it, and a page the file does not have", () => {
    expect(() => entryOf(copy, "site", "no-such-entry")).toThrow('no entry "no-such-entry"');
    expect(() => entryOf(copy, "elsewhere", "figure")).toThrow('no page "elsewhere"');
  });
});
