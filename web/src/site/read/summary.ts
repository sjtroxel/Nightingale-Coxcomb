/**
 * The demo's summary (`demo/summary.json`): the snapshot, the selection rule in words, each story's counts, and the
 * scores of the code that cuts a trial's rules apart, which the page on how the site was made gives.
 */
import { DataError, field, int, num, object, schema, str } from "./shape";
import type { At } from "./shape";
import { readByRule } from "./selection";

export interface StoryCounts {
  fetched: number;
  passed: number;
  sampled: number;
  setAside: number;
  setAsideByRule: Record<"1" | "2" | "3" | "4", number>;
}

/** One scoring of the splitter against NIH's file. */
export interface SplitterScore {
  /** Paragraphs on the list where NIH's file has them, with the 95% interval the file gives. */
  count: number;
  of: number;
  share: number;
  low: number;
  high: number;
  studies: number;
  /** The disagreements: refused, because no heading could be read, and placed on the other list. */
  unplaced: number;
  wrongSection: number;
}

export interface Summary {
  snapshot: { date: string; dataTimestamp: string; apiVersion: string };
  /** The half it was developed on, and the other half: the first scoring, the second, and the one in use. */
  splitter: { practice: SplitterScore; first: SplitterScore; second: SplitterScore; inUse: SplitterScore };
  selectionRule: string;
  stories: Record<string, StoryCounts>;
}

function readShare(value: unknown, keys: readonly string[], at: At): void {
  const o = object(value, keys, at);
  int(o["count"], field(at, "count"));
  int(o["of"], field(at, "of"));
  num(o["share"], field(at, "share"));
  for (const key of keys.slice(3)) num(o[key], field(at, key));
}

function readScore(value: unknown, at: At): SplitterScore {
  const o = object(
    value,
    ["agreement", "boundary", "disagreements_by_kind", "paragraphs", "studies", "trials_all_agree"],
    at,
  );
  readShare(o.agreement, ["count", "of", "share", "wilson_high", "wilson_low"], field(at, "agreement"));
  readShare(o.boundary, ["count", "of", "share"], field(at, "boundary"));
  readShare(o.trials_all_agree, ["count", "of", "share"], field(at, "trials_all_agree"));
  const kinds = object(
    o.disagreements_by_kind,
    ["unplaced", "wrong_section"],
    field(at, "disagreements_by_kind"),
  );
  const agreement = o.agreement as Record<"count" | "of" | "share" | "wilson_high" | "wilson_low", number>;
  const score = {
    count: agreement.count,
    of: agreement.of,
    share: agreement.share,
    low: agreement.wilson_low,
    high: agreement.wilson_high,
    studies: int(o.studies, field(at, "studies")),
    unplaced: int(kinds.unplaced, field(at, "disagreements_by_kind.unplaced")),
    wrongSection: int(kinds.wrong_section, field(at, "disagreements_by_kind.wrong_section")),
  };
  if (
    int(o.paragraphs, field(at, "paragraphs")) !== score.of ||
    score.count + score.unplaced + score.wrongSection !== score.of
  )
    throw new DataError(at, "has paragraphs that are neither in agreement nor in disagreement");
  return score;
}

function readSplitter(value: unknown, at: At): Summary["splitter"] {
  const o = object(
    value,
    ["dev_half", "earlier_test_halves", "failures_over_snapshot", "sha256", "test_half", "version"],
    at,
  );
  const practice = readScore(o.dev_half, field(at, "dev_half"));
  const inUse = readScore(o.test_half, field(at, "test_half"));
  const earlier = object(o.earlier_test_halves, ["v1", "v2"], field(at, "earlier_test_halves"));
  const first = readScore(earlier.v1, field(at, "earlier_test_halves.v1"));
  const second = readScore(earlier.v2, field(at, "earlier_test_halves.v2"));
  const failures = object(
    o.failures_over_snapshot,
    ["empty_section", "glued_heading", "open_list", "unplaced_rule"],
    field(at, "failures_over_snapshot"),
  );
  for (const [key, count] of Object.entries(failures)) int(count, field(at, `failures_over_snapshot.${key}`));
  str(o.sha256, field(at, "sha256"));
  str(o.version, field(at, "version"));
  return { practice, first, second, inUse };
}

export function readSummary(value: unknown, file: string, storyIds: readonly string[]): Summary {
  const at: At = { file };
  const o = object(
    value,
    ["schema_version", "seeds", "selection_rule", "snapshot", "splitter", "stories"],
    at,
  );
  schema(o.schema_version, 1, at);
  const seeds = object(o.seeds, ["sample", "splitter"], field(at, "seeds"));
  int(seeds.sample, field(at, "seeds.sample"));
  int(seeds.splitter, field(at, "seeds.splitter"));
  const splitter = readSplitter(o.splitter, field(at, "splitter"));
  const snapshot = object(o.snapshot, ["api_version", "data_timestamp", "date"], field(at, "snapshot"));
  const stories = object(o.stories, storyIds, field(at, "stories"));
  const out: Record<string, StoryCounts> = {};
  for (const id of storyIds) {
    const where = field(at, `stories.${id}`);
    const story = object(
      stories[id],
      ["fetched", "passed", "sampled", "set_aside", "set_aside_by_rule"],
      where,
    );
    out[id] = {
      fetched: int(story.fetched, field(where, "fetched")),
      passed: int(story.passed, field(where, "passed")),
      sampled: int(story.sampled, field(where, "sampled")),
      setAside: int(story.set_aside, field(where, "set_aside")),
      setAsideByRule: readByRule(story.set_aside_by_rule, field(where, "set_aside_by_rule")),
    };
  }
  return {
    snapshot: {
      date: str(snapshot.date, field(at, "snapshot.date")),
      dataTimestamp: str(snapshot.data_timestamp, field(at, "snapshot.data_timestamp")),
      apiVersion: str(snapshot.api_version, field(at, "snapshot.api_version")),
    },
    splitter,
    selectionRule: str(o.selection_rule, field(at, "selection_rule")),
    stories: out,
  };
}
