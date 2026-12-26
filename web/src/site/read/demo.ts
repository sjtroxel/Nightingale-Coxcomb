/**
 * Reads everything the site is built from and holds the files to each other (Phase 6 Part A IMPLEMENTATION doc section
 * 4): every record is of the story and the split it names, every sampled trial has a record and every record was
 * sampled, and one snapshot date runs through all of them. Any break stops the build.
 */
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { readRecord } from "./records";
import type { TrialRecord } from "./records";
import { readSample, readSelection } from "./selection";
import type { Sample, Selection } from "./selection";
import { DataError, field, isRecord, readJson, sha256, str } from "./shape";
import { readSplit } from "./split";
import { readStory } from "./stories";
import type { Story } from "./stories";
import { readSummary } from "./summary";
import type { Summary } from "./summary";

export interface Demo {
  summary: Summary;
  stories: ReadonlyMap<string, Story>;
  selections: ReadonlyMap<string, Selection>;
  samples: ReadonlyMap<string, Sample>;
  /** By NCT number. */
  records: ReadonlyMap<string, TrialRecord>;
}

function names(root: string, folder: string): string[] {
  try {
    return readdirSync(join(root, folder))
      .filter((name) => name.endsWith(".json"))
      .sort();
  } catch {
    throw new DataError({ file: folder }, "cannot be read");
  }
}

/** `root` is the repository's root; `storyIds` are the stories the site has pages for, in its order. */
export function loadDemo(root: string, storyIds: readonly string[]): Demo {
  const summaryFile = "demo/summary.json";
  const summary = readSummary(readJson(root, summaryFile).value, summaryFile, storyIds);
  const date = summary.snapshot.date;
  const sameDate = (value: string, file: string) => {
    if (value !== date)
      throw new DataError({ file, field: "snapshot_date" }, `differs from ${summaryFile}'s`);
  };

  const stories = new Map<string, Story>();
  const storyHashes = new Map<string, string>();
  const selections = new Map<string, Selection>();
  const samples = new Map<string, Sample>();
  const sampledBy = new Map<string, string>();
  for (const id of storyIds) {
    const storyFile = `demo/stories/${id}/story-v1.json`;
    const read = readJson(root, storyFile);
    const story = readStory(read.value, storyFile);
    if (story.id !== id) throw new DataError({ file: storyFile, field: "id" }, "does not name its folder");
    stories.set(id, story);
    storyHashes.set(id, sha256(read.bytes));

    const selectionFile = `demo/selection/${id}.json`;
    const selection = readSelection(readJson(root, selectionFile).value, selectionFile);
    const sampleFile = `demo/sample/${id}.json`;
    const sample = readSample(readJson(root, sampleFile).value, sampleFile);
    for (const [file, storyId, snapshot] of [
      [selectionFile, selection.storyId, selection.snapshotDate],
      [sampleFile, sample.storyId, sample.snapshotDate],
    ] as const) {
      if (storyId !== id) throw new DataError({ file, field: "story_id" }, "does not name its file");
      sameDate(snapshot, file);
    }
    selections.set(id, selection);
    samples.set(id, sample);
    for (const nct of sample.sampled) {
      if (sampledBy.has(nct)) throw new DataError({ file: sampleFile, trial: nct }, "is sampled twice");
      sampledBy.set(nct, id);
    }
  }

  const records = new Map<string, TrialRecord>();
  for (const name of names(root, "demo/records")) {
    const recordFile = `demo/records/${name}`;
    const { value } = readJson(root, recordFile);
    // The split is read first, for the words of the headings; the record names it by the trial.
    if (!isRecord(value)) throw new DataError({ file: recordFile }, "must be an object");
    const nct = str(value["nct_id"], field({ file: recordFile }, "nct_id"));
    if (`${nct}.json` !== name)
      throw new DataError({ file: recordFile, field: "nct_id" }, "does not name its file");
    const id = sampledBy.get(nct);
    if (id === undefined) throw new DataError({ file: recordFile, trial: nct }, "no sample drew this trial");

    const splitFile = `demo/split/${name}`;
    const splitRead = readJson(root, splitFile);
    const split = readSplit(splitRead.value, splitFile);
    if (split.nct !== nct)
      throw new DataError({ file: splitFile, field: "nct_id" }, "does not name its file");
    sameDate(split.snapshotDate, splitFile);

    const record = readRecord(value, recordFile, split.units);
    sameDate(record.snapshotDate, recordFile);
    const at = { file: recordFile, trial: nct };
    if (record.story.id !== id)
      throw new DataError(field(at, "story.id"), "is not the story whose sample drew it");
    if (record.story.sha256 !== storyHashes.get(id))
      throw new DataError(field(at, "story.sha256"), "is not the hash of the story file");
    if (record.splitSha256 !== sha256(splitRead.bytes))
      throw new DataError(field(at, "split_sha256"), "is not the hash of the split file");
    // A page lights the sentences a label rests on, so each must be a sentence of the story.
    const count = stories.get(id)!.sentences.length;
    for (const { position, sentences } of record.lines) {
      if (sentences.some((sentence) => sentence < 0 || sentence >= count))
        throw new DataError(
          { ...at, position, field: "judgment.sentences" },
          "is not a sentence of the story",
        );
    }
    records.set(nct, record);
  }
  for (const [nct, id] of sampledBy) {
    if (!records.has(nct))
      throw new DataError({ file: `demo/sample/${id}.json`, trial: nct }, "was sampled and has no record");
  }
  return { summary, stories, selections, samples, records };
}
