// @vitest-environment node
// What the finder's reader refuses of `demo/finder/words/` (Phase 6.5 IMPLEMENTATION doc section 13.7): a page must never show
// plain words beside a rule they were not written for.
import { mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, expect, it } from "vitest";
import { loadFinder } from "./finder";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../../..");
const NCT = "NCT01050296";
interface Told {
  position: number;
  kind: string | null;
  means: string | null;
  ask: string | null;
  not_shown_because: string | null;
}
interface File {
  nct_id: string;
  trial_sha256: string;
  lines: Told[];
}

const made: string[] = [];
afterEach(() => {
  for (const folder of made.splice(0)) rmSync(folder, { recursive: true });
});

/** The repository's own files, but for one trial's words, which are the only ones. */
function load(change: (file: File) => void, name = NCT) {
  const root = mkdtempSync(join(tmpdir(), "finder-"));
  made.push(root);
  mkdirSync(join(root, "demo/finder/words"), { recursive: true });
  for (const kept of ["trials", "snapshot", "cancers.json", "stage.json"])
    symlinkSync(join(ROOT, "demo/finder", kept), join(root, "demo/finder", kept));
  const file = JSON.parse(readFileSync(join(ROOT, `demo/finder/words/${NCT}.json`), "utf8")) as File;
  change(file);
  writeFileSync(join(root, `demo/finder/words/${name}.json`), JSON.stringify(file));
  return loadFinder(root);
}
const shown = (file: File) => file.lines.find(({ means }) => means !== null)!;
const hidden = (file: File) => file.lines.find(({ means }) => means === null)!;

it("takes the words of a trial, and knows which trials have none", () => {
  const { trials } = load(() => {});
  expect(trials.filter(({ explained }) => explained).map(({ study }) => study.nct)).toEqual([NCT]);
  const { lines } = trials.find(({ study }) => study.nct === NCT)!.rules!;
  expect(lines.find(({ position }) => position === 2)).toMatchObject({
    explanation: null,
    notShownBecause: "a reader found something serious",
  });
  expect(lines.find(({ position }) => position === 5)!.explanation!.ask).toBe(
    "Which hospital is your child being seen at right now?",
  );
});

it.each<[string, (file: File) => void, RegExp]>([
  ["written for another version of the trial", (f) => (f.trial_sha256 = "0".repeat(64)), /written for/],
  ["that miss a rule", (f) => f.lines.pop(), /is not as/],
  ["for a line that is no rule", (f) => f.lines.push({ ...hidden(f), position: 1 }), /is no rule here/],
  ["for a rule twice", (f) => f.lines.push(shown(f)), /has a line twice/],
  [
    "that were held back, and are there",
    (f) => (shown(f).not_shown_because = "it was not read"),
    /or a reason/,
  ],
  ["with no question", (f) => (shown(f).ask = null), /or a reason/],
  ["with an empty question", (f) => (shown(f).ask = ""), /or a reason/],
  ["missing with no reason", (f) => (hidden(f).not_shown_because = null), /or a reason/],
  ["missing for a reason it doesn't know", (f) => (hidden(f).not_shown_because = "none"), /values the code/],
  ["that name another trial", (f) => (f.nct_id = "NCT01106794"), /does not name its file/],
])("refuses plain words %s", (_, change, message) => {
  expect(() => load(change)).toThrow(message);
});

it("refuses plain words for a trial it has no rules of", () => {
  expect(() => load((f) => (f.nct_id = "NCT00000001"), "NCT00000001")).toThrow(/no rules in two lists/);
});
