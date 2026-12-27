/** How the trials for one story were chosen (`demo/selection/`) and which were drawn (`demo/sample/`). */
import { DataError, bool, field, int, list, object, schema, str } from "./shape";
import type { At } from "./shape";

export interface Site {
  facility: string;
  city: string;
  state: string;
  status: string;
}

export interface Reason {
  rule: number;
  words: string;
}

export interface Study {
  nct: string;
  briefTitle: string;
  passed: boolean;
  reasons: Reason[];
  usSites: Site[];
}

export interface Counts {
  fetched: number;
  passed: number;
  setAside: number;
  setAsideByRule: Record<"1" | "2" | "3" | "4", number>;
}

export interface Selection {
  storyId: string;
  snapshotDate: string;
  counts: Counts;
  studies: Study[];
}

export interface Sample {
  storyId: string;
  snapshotDate: string;
  passed: number;
  /** NCT numbers, in NCT order. */
  sampled: string[];
}

export function readByRule(value: unknown, at: At): Record<"1" | "2" | "3" | "4", number> {
  const o = object(value, ["1", "2", "3", "4"], at);
  return {
    "1": int(o["1"], field(at, "1")),
    "2": int(o["2"], field(at, "2")),
    "3": int(o["3"], field(at, "3")),
    "4": int(o["4"], field(at, "4")),
  };
}

function readStudy(value: unknown, at: At): Study {
  const o = object(value, ["brief_title", "nct_id", "passed", "reasons", "us_sites"], at);
  return {
    nct: str(o.nct_id, field(at, "nct_id")),
    briefTitle: str(o.brief_title, field(at, "brief_title")),
    passed: bool(o.passed, field(at, "passed")),
    reasons: list(
      o.reasons,
      (reason, where) => {
        const r = object(reason, ["rule", "words"], where);
        return { rule: int(r.rule, field(where, "rule")), words: str(r.words, field(where, "words")) };
      },
      field(at, "reasons"),
    ),
    usSites: list(
      o.us_sites,
      (site, where) => {
        const s = object(site, ["city", "facility", "state", "status"], where);
        return {
          city: str(s.city, field(where, "city")),
          facility: str(s.facility, field(where, "facility")),
          state: str(s.state, field(where, "state")),
          status: str(s.status, field(where, "status")),
        };
      },
      field(at, "us_sites"),
    ),
  };
}

export function readSelection(value: unknown, file: string): Selection {
  const at: At = { file };
  const o = object(
    value,
    ["counts", "rules_applied", "schema_version", "snapshot_date", "story_id", "studies"],
    at,
  );
  schema(o.schema_version, 1, at);
  list(o.rules_applied, int, field(at, "rules_applied"));
  const counts = object(
    o.counts,
    ["fetched", "passed", "set_aside", "set_aside_by_rule"],
    field(at, "counts"),
  );
  return {
    storyId: str(o.story_id, field(at, "story_id")),
    snapshotDate: str(o.snapshot_date, field(at, "snapshot_date")),
    counts: {
      fetched: int(counts.fetched, field(at, "counts.fetched")),
      passed: int(counts.passed, field(at, "counts.passed")),
      setAside: int(counts.set_aside, field(at, "counts.set_aside")),
      setAsideByRule: readByRule(counts.set_aside_by_rule, field(at, "counts.set_aside_by_rule")),
    },
    studies: list(o.studies, readStudy, field(at, "studies")),
  };
}

export function readSample(value: unknown, file: string): Sample {
  const at: At = { file };
  const o = object(
    value,
    [
      "counts",
      "development",
      "first_draw",
      "sampled",
      "schema_version",
      "seed",
      "snapshot_date",
      "story_id",
      "studies",
    ],
    at,
  );
  schema(o.schema_version, 2, at);
  // The corrected draw (Phase 6.5 IMPLEMENTATION doc, D6): what it kept and added is what is drawn, and a trial the
  // prompts were developed on, or one the first draw had and the rule sets aside, is on no page.
  const drawn = list(o.sampled, str, field(at, "sampled"));
  const first = object(o.first_draw, ["added", "kept", "left_out"], field(at, "first_draw"));
  const [added, kept, leftOut] = (["added", "kept", "left_out"] as const).map((key) =>
    list(first[key], str, field(at, `first_draw.${key}`)),
  ) as [string[], string[], string[]];
  if ([...added, ...kept].sort().join() !== [...drawn].sort().join())
    throw new DataError(field(at, "first_draw"), "what was kept and added is not what was drawn");
  const never = [...list(o.development, str, field(at, "development")), ...leftOut];
  if (never.some((nct) => drawn.includes(nct)))
    throw new DataError(field(at, "sampled"), "holds a trial that must not be shown");
  int(o.seed, field(at, "seed"));
  const counts = object(o.counts, ["passed", "sampled"], field(at, "counts"));
  list(
    o.studies,
    (study, where) => {
      const s = object(study, ["draw_value", "nct_id", "sampled"], where);
      str(s.draw_value, field(where, "draw_value"));
      str(s.nct_id, field(where, "nct_id"));
      bool(s.sampled, field(where, "sampled"));
      return null;
    },
    field(at, "studies"),
  );
  int(counts.sampled, field(at, "counts.sampled"));
  return {
    storyId: str(o.story_id, field(at, "story_id")),
    snapshotDate: str(o.snapshot_date, field(at, "snapshot_date")),
    passed: int(counts.passed, field(at, "counts.passed")),
    sampled: drawn,
  };
}
