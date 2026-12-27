// @vitest-environment node
// The readers, over small made-up files in a temporary folder, and once over the committed ones.
import { createHash } from "node:crypto";
import { mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, describe, expect, it } from "vitest";
import { STORIES } from "../routes";
import { loadDemo } from "./demo";
import type { Demo } from "./demo";
import { DataError } from "./shape";

const REPO = resolve(dirname(fileURLToPath(import.meta.url)), "../../../..");
const NCT = "NCT00000001";
const DATE = "2026-01-02";
// Made-up words that must never show up in a message, and sentinels for what the reader must drop.
const SECRET = "SECRETTRIALWORDS";
const REASON = "SENTINELREASON";
const MODEL_LABEL = "SENTINELMODELLABEL";

const sha = (bytes: Buffer) => createHash("sha256").update(bytes).digest("hex");

/** A made-up demo of one story and one trial, as plain objects; `change` edits them before they are written. */
function madeUp() {
  const share = { count: 1, of: 2, share: 0.5 };
  const score = {
    agreement: { ...share, wilson_high: 0.6, wilson_low: 0.4 },
    boundary: share,
    disagreements_by_kind: { unplaced: 0, wrong_section: 1 },
    paragraphs: 2,
    studies: 1,
    trials_all_agree: share,
  };
  return {
    summary: {
      schema_version: 1,
      seeds: { sample: 1, splitter: 2 },
      selection_rule: "A made-up rule.",
      snapshot: { api_version: "0", data_timestamp: `${DATE}T00:00:00`, date: DATE },
      splitter: {
        dev_half: score,
        earlier_test_halves: { v1: score, v2: score },
        failures_over_snapshot: { empty_section: 0, glued_heading: 0, open_list: 0, unplaced_rule: 0 },
        sha256: "x",
        test_half: score,
        version: "v0",
      },
      stories: {
        all: {
          fetched: 1,
          passed: 1,
          sampled: 1,
          set_aside: 0,
          set_aside_by_rule: { "1": 0, "2": 0, "3": 0, "4": 0 },
        },
      },
    },
    story: {
      id: "all",
      numbering: "n",
      punkt_sha256: "x",
      schema_version: 1,
      sentences: ["One made-up sentence."],
      sha256: "x",
      text: "One made-up sentence.",
      version: "v1",
    },
    selection: {
      counts: { fetched: 1, passed: 1, set_aside: 0, set_aside_by_rule: { "1": 0, "2": 0, "3": 0, "4": 0 } },
      rules_applied: [1],
      schema_version: 1,
      snapshot_date: DATE,
      story_id: "all",
      studies: [
        {
          brief_title: "A made-up trial",
          nct_id: NCT,
          passed: true,
          reasons: [],
          us_sites: [{ city: "C", facility: "F", state: "S", status: "RECRUITING" }],
        },
      ],
    },
    sample: {
      counts: { passed: 1, sampled: 1 },
      development: ["NCT00000099"],
      first_draw: { added: [], kept: [NCT], left_out: ["NCT00000098"] },
      sampled: [NCT],
      schema_version: 2,
      seed: 1,
      snapshot_date: DATE,
      story_id: "all",
      studies: [{ draw_value: "x", nct_id: NCT, sampled: true }],
    },
    split: {
      failures: [{ kind: "open_list", position: 2 }],
      nct_id: NCT,
      schema_version: 1,
      snapshot_date: DATE,
      splitter_sha256: "x",
      splitter_version: "v0",
      units: [
        unit(1, "section_heading", "Inclusion Criteria:"),
        unit(2, "lead_in", `${SECRET} lead-in:`),
        unit(3, "rule", `${SECRET} rule.`),
      ],
    },
    record: {
      lines: [line()],
      model: "m",
      nct_id: NCT,
      prompts: { explanation: { sha256: "x", version: "v1" }, judgment: { sha256: "x", version: "v1" } },
      reads: { explanations: 1, models: [{ date: DATE, explanations: 1, name: "M" }], person_read: 0 },
      roles_sha256: "x",
      run_id: "r",
      schema_version: 1,
      snapshot_date: DATE,
      split_sha256: "" as string,
      story: { id: "all", sha256: "" as string, version: "v1" },
      title: "A made-up trial",
    },
  };
}

function unit(position: number, kind: string, text: string) {
  return {
    end: 1,
    headings: [],
    kind,
    lead_ins: [],
    position,
    section: "inclusion",
    start: 0,
    text,
    text_as_served: text,
  };
}

function line() {
  return {
    checks: { explanation: "passed", judgment: "passed" },
    explanation: { ask: "Ask?", means: "Means.", story: "Story." } as Record<string, string> | null,
    headings: [1],
    judgment: {
      changed: false,
      decided_by: "model",
      label: "May stand in the way" as string | null,
      model_label: MODEL_LABEL as string | null,
      reason: REASON as string | null,
      sentences: [0],
      timing: false,
    } as Record<string, unknown> | null,
    kind: "rule",
    label_shown: true,
    lead_ins: [2],
    list: "inclusion",
    not_shown_because: null as string | null,
    position: 3,
    read_by: ["M"],
    reading_grade: 1.5,
    role: "rule",
    shown: true,
    text: `${SECRET} rule.`,
    warnings: [],
  };
}

type Files = ReturnType<typeof madeUp>;
const folders: string[] = [];
afterEach(() => {
  for (const folder of folders.splice(0)) rmSync(folder, { recursive: true });
});

/** Writes the made-up demo, hashing the story and split into the record unless `after` changes them. */
function write(
  change: (files: Files) => void = () => {},
  after: (files: Files, root: string) => void = () => {},
) {
  const root = mkdtempSync(join(tmpdir(), "demo-"));
  folders.push(root);
  const files = madeUp();
  change(files);
  const put = (path: string, value: unknown): Buffer => {
    const bytes = Buffer.from(JSON.stringify(value));
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), bytes);
    return bytes;
  };
  put("demo/summary.json", files.summary);
  const story = put("demo/stories/all/story-v1.json", files.story);
  put("demo/selection/all.json", files.selection);
  put("demo/sample/all.json", files.sample);
  const split = put(`demo/split/${NCT}.json`, files.split);
  files.record.story.sha256 ||= sha(story);
  files.record.split_sha256 ||= sha(split);
  put(`demo/records/${NCT}.json`, files.record);
  after(files, root);
  return root;
}

const load = (root: string) => loadDemo(root, ["all"]);
const refusal = (root: string): string => {
  try {
    load(root);
  } catch (error) {
    expect(error).toBeInstanceOf(DataError);
    const { message } = error as Error;
    expect(message).not.toContain(SECRET);
    return message;
  }
  throw new Error("nothing was refused");
};
const lineOf = (files: Files) => files.record.lines[0]!;

describe("the readers", () => {
  it("read a made-up demo, with headings and lead-ins as their words", () => {
    const demo = load(write());
    const only = demo.records.get(NCT)!.lines[0]!;
    expect(only.headings).toEqual([{ position: 1, text: "Inclusion Criteria:" }]);
    expect(only.section).toEqual({ position: 1, text: "Inclusion Criteria:" });
    expect(only.leadIns).toEqual([{ position: 2, text: `${SECRET} lead-in:` }]);
    expect(only.label).toBe("May stand in the way");
    expect(only.explanation?.means).toBe("Means.");
    expect(demo.samples.get("all")!.sampled).toEqual([NCT]);
    expect(demo.stories.get("all")!.sentences).toHaveLength(1);
  });

  it("never return the judgment's reason or the model's own label", () => {
    const returned = JSON.stringify([...load(write()).records.values()]);
    expect(returned).not.toContain(REASON);
    expect(returned).not.toContain(MODEL_LABEL);
    expect(returned).not.toMatch(/"(reason|model_label|modelLabel)"/);
  });

  it("give no label where the record does not show one, and no explanation where it does not", () => {
    const demo = load(
      write((f) => {
        lineOf(f).label_shown = false;
        lineOf(f).shown = false;
      }),
    );
    const only = demo.records.get(NCT)!.lines[0]!;
    expect([only.label, only.explanation, only.sentences]).toEqual([null, null, []]);
  });

  it.each([
    ["a record", (f: Files) => (f.record.schema_version = 2)],
    ["a split", (f: Files) => (f.split.schema_version = 2)],
    ["a story", (f: Files) => (f.story.schema_version = 2)],
    ["a selection", (f: Files) => (f.selection.schema_version = 2)],
    ["a sample", (f: Files) => (f.sample.schema_version = 1)],
    ["the summary", (f: Files) => (f.summary.schema_version = 2)],
  ])("refuse a schema_version they do not know, in %s", (_name, change) => {
    expect(refusal(write(change))).toContain("schema_version");
  });

  it.each([
    ["a record", (f: Files) => (f.record.snapshot_date = "2000-01-01")],
    ["a split", (f: Files) => (f.split.snapshot_date = "2000-01-01")],
    ["a selection", (f: Files) => (f.selection.snapshot_date = "2000-01-01")],
    ["a sample", (f: Files) => (f.sample.snapshot_date = "2000-01-01")],
  ])("refuse a snapshot date that differs, in %s", (_name, change) => {
    expect(refusal(write(change))).toContain("snapshot_date");
  });

  it("refuse a record of another story file or split file", () => {
    const story = write(undefined, (_f, root) =>
      writeFileSync(join(root, "demo/stories/all/story-v1.json"), JSON.stringify(madeUp().story, null, 1)),
    );
    expect(refusal(story)).toContain("story.sha256");
    const split = write(undefined, (f, root) =>
      writeFileSync(join(root, `demo/split/${NCT}.json`), JSON.stringify(f.split, null, 1)),
    );
    expect(refusal(split)).toContain("split_sha256");
  });

  it("refuse a sampled trial with no record", () => {
    const root = write(undefined, (_f, at) => rmSync(join(at, `demo/records/${NCT}.json`)));
    expect(refusal(root)).toContain("has no record");
  });

  it("refuse a record nobody sampled", () => {
    const nobody = write((f) => {
      f.sample.sampled = [];
      f.sample.first_draw.kept = [];
    });
    expect(refusal(nobody)).toContain("no sample drew");
  });

  it.each([
    ["was left out of the first draw", (f: Files) => (f.sample.first_draw.left_out = [NCT])],
    ["the prompts were developed on", (f: Files) => (f.sample.development = [NCT])],
  ])("refuse a drawn trial that %s", (_name, change) => {
    expect(refusal(write(change))).toContain("must not be shown");
  });

  it("refuse a draw that is not what was kept and added", () => {
    expect(refusal(write((f) => (f.sample.first_draw.kept = [])))).toContain("is not what was drawn");
  });

  it("refuse a record of a story that did not draw it", () => {
    expect(refusal(write((f) => (f.record.story.id = "nb")))).toContain("story.id");
  });

  it.each([
    ["headings", (f: Files) => (lineOf(f).headings = [9])],
    ["headings", (f: Files) => (lineOf(f).headings = [3])], // a rule is not a heading
    ["lead_ins", (f: Files) => (lineOf(f).lead_ins = [9])],
    ["lead_ins", (f: Files) => (lineOf(f).lead_ins = [1])],
    ["position", (f: Files) => (lineOf(f).position = 9)],
  ])("refuse a %s position that is not there", (name, change) => {
    expect(refusal(write(change))).toContain(name === "position" ? "not a position" : name);
  });

  it.each([1, -1])("refuse a cited sentence the story does not have (%d of one sentence)", (sentence) => {
    const root = write((f) => (lineOf(f).judgment!["sentences"] = [sentence]));
    expect(refusal(root)).toContain(`trial ${NCT}, position 3, field judgment.sentences`);
  });

  it("refuse a label that is not one of the four", () => {
    const root = write((f) => (lineOf(f).judgment!["label"] = "Looks like a fit"));
    expect(refusal(root)).toContain(`trial ${NCT}, position 3, field judgment.label`);
  });

  it("refuse a shown explanation or label that is missing", () => {
    expect(refusal(write((f) => (lineOf(f).explanation = null)))).toContain("explanation");
    expect(refusal(write((f) => (lineOf(f).judgment!["label"] = null)))).toContain("label");
    expect(refusal(write((f) => (lineOf(f).judgment = null)))).toContain("label");
  });

  it("refuse an unknown key and a missing one, naming file, trial, position and field", () => {
    const unknown = write((f) => Object.assign(lineOf(f), { extra: 1 }));
    expect(refusal(unknown)).toContain(`demo/records/${NCT}.json, trial ${NCT}`);
    expect(refusal(unknown)).toContain('unknown key "extra"');
    const missing = write((f) => delete (lineOf(f) as Partial<ReturnType<typeof line>>).role);
    expect(refusal(missing)).toContain('missing key "role"');
    const deep = write((f) => (lineOf(f).judgment!["timing"] = "yes"));
    expect(refusal(deep)).toContain(`trial ${NCT}, position 3, field judgment.timing`);
  });

  it("refuse a file that is not JSON without quoting it", () => {
    const root = write(undefined, (_f, at) =>
      writeFileSync(join(at, `demo/records/${NCT}.json`), `{"a": ${SECRET}`),
    );
    expect(refusal(root)).toContain("is not valid JSON");
  });
});

describe("the committed demo", () => {
  const demo: Demo = loadDemo(
    REPO,
    STORIES.map((story) => story.id),
  );
  const lines = [...demo.records.values()].flatMap((record) => record.lines);

  it("holds 32 records and 1,048 lines: 863 with a label and 818 with an explanation", () => {
    expect(demo.records.size).toBe(32);
    expect(lines).toHaveLength(1048);
    expect(lines.filter((l) => l.label !== null)).toHaveLength(863);
    expect(lines.filter((l) => l.explanation !== null)).toHaveLength(818);
  });

  it("returns no judgment reason: no reason's text is in what the reader gives back", () => {
    const folder = join(REPO, "demo/records");
    const reasons = readdirSync(folder).flatMap((name) =>
      (
        JSON.parse(readFileSync(join(folder, name), "utf8")) as {
          lines: { judgment: { reason: string | null } | null }[];
        }
      ).lines
        .map((l) => l.judgment?.reason ?? "")
        .filter((reason) => reason !== ""),
    );
    expect(reasons.length).toBeGreaterThan(800);
    // Compared inside one string, as written in JSON, so that quotes are escaped the same way on both sides.
    const returned = JSON.stringify([...demo.records.values()]);
    expect(reasons.filter((reason) => returned.includes(JSON.stringify(reason).slice(1, -1)))).toEqual([]);
  });

  it("returns no key for the reason or the model's own label", () => {
    expect(JSON.stringify([...demo.records.values()])).not.toMatch(/"(reason|model_label|modelLabel)"/);
  });
});
