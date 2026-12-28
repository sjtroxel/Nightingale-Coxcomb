/**
 * The demo's records (`demo/records/`), one trial each. The reader is where the site's promises about the model's words
 * are kept, so that a page cannot show what it was never given:
 *
 * - the judgment's `reason` and the model's own `model_label` are checked for shape and then dropped, because no check
 *   verified them (Phase 5 Part B doc sections 5.3 and 7; Part A doc section 7). No type here has a field for them.
 * - a label comes out only when `label_shown` is true, and an explanation only when `shown` is true.
 */
import { DataError, bool, field, int, list, nullable, num, object, oneOf, schema, str } from "./shape";
import type { At } from "./shape";
import type { Unit } from "./split";
import type { Loose } from "../trial";
import { looseOf } from "./loose";

export const LABELS = [
  "Doesn't seem to stand in the way",
  "May stand in the way",
  "The story doesn't say. Ask the care team.",
  "Doesn't seem to apply to this story",
] as const;
export type Label = (typeof LABELS)[number];

export const LISTS = ["inclusion", "exclusion"] as const;
export type List = (typeof LISTS)[number];

export const KINDS = ["rule", "lead_in"] as const;
export type Kind = (typeof KINDS)[number];

export const ROLES = [
  "rule",
  "introduction",
  "requirement",
  "note",
  "against_list",
  "unclear",
  "none",
] as const;
export type Role = (typeof ROLES)[number];

export interface Explanation {
  means: string;
  story: string;
  ask: string;
}

/** A heading or a lead-in above a line: its position in the split and its words. */
export interface Above {
  position: number;
  text: string;
}

export interface Line {
  /** The line's place in the split, and so in the trial's own order. */
  position: number;
  list: List;
  kind: Kind;
  role: Role;
  /** The trial's words, as cut from its record. */
  text: string;
  /** The headings and the lead-ins above the line, outermost first. A lead-in is a line of the trial itself. */
  headings: Above[];
  leadIns: Above[];
  /** The trial's own title of the list the line is in ("Inclusion Criteria:"), if it wrote one above it. */
  section: Above | null;
  /** Null unless the record says the label is shown. */
  label: Label | null;
  /** The story sentences the label rests on; empty when no label is shown. */
  sentences: number[];
  /** Null unless the record says the explanation is shown. */
  explanation: Explanation | null;
  /** Why the explanation is not shown; null when it is. */
  notShownBecause: string | null;
}

export interface TrialRecord {
  nct: string;
  title: string;
  snapshotDate: string;
  splitSha256: string;
  story: { id: string; version: string; sha256: string };
  lines: Line[];
  /** The trial's headings that no line names, which stand in their places all the same. */
  loose: Loose[];
}

function readExplanation(value: unknown, at: At): Explanation {
  const o = object(value, ["ask", "means", "story"], at);
  return {
    ask: str(o.ask, field(at, "ask")),
    means: str(o.means, field(at, "means")),
    story: str(o.story, field(at, "story")),
  };
}

interface Judgment {
  label: Label | null;
  sentences: number[];
}

function readJudgment(value: unknown, at: At): Judgment {
  const o = object(
    value,
    ["changed", "decided_by", "label", "model_label", "reason", "sentences", "timing"],
    at,
  );
  bool(o.changed, field(at, "changed"));
  str(o.decided_by, field(at, "decided_by"));
  bool(o.timing, field(at, "timing"));
  nullable(o.model_label, str, field(at, "model_label"));
  nullable(o.reason, str, field(at, "reason"));
  return {
    label: nullable(o.label, (v, a) => oneOf(v, LABELS, a), field(at, "label")),
    sentences: list(o.sentences, int, field(at, "sentences")),
  };
}

const LINE_KEYS = [
  "checks",
  "explanation",
  "headings",
  "judgment",
  "kind",
  "label_shown",
  "lead_ins",
  "list",
  "not_shown_because",
  "position",
  "read_by",
  "reading_grade",
  "role",
  "shown",
  "text",
  "warnings",
] as const;

/** A heading or lead-in is a position in the split; its words are read from there. */
function above(units: ReadonlyMap<number, Unit>, position: number, kinds: string[], at: At): Above {
  const unit = units.get(position);
  if (unit === undefined || !kinds.includes(unit.kind))
    throw new DataError(at, `position ${position} is not a ${kinds.join(" or ")} of this trial's split`);
  return { position, text: unit.text };
}

function sectionAbove(units: ReadonlyMap<number, Unit>, position: number): Above | null {
  const before = [...units.values()].filter((u) => u.kind === "section_heading" && u.position < position);
  if (before.length === 0) return null;
  const last = before.reduce((a, b) => (b.position > a.position ? b : a));
  return { position: last.position, text: last.text };
}

function readLine(value: unknown, at: At, units: ReadonlyMap<number, Unit>): Line {
  const o = object(value, LINE_KEYS, at);
  const position = int(o.position, field(at, "position"));
  const here: At = { file: at.file, ...(at.trial !== undefined && { trial: at.trial }), position };
  if (!units.has(position)) throw new DataError(here, "is not a position of this trial's split");
  const checks = object(o.checks, ["explanation", "judgment"], field(here, "checks"));
  str(checks.explanation, field(here, "checks.explanation"));
  str(checks.judgment, field(here, "checks.judgment"));
  list(o.read_by, str, field(here, "read_by"));
  nullable(o.reading_grade, num, field(here, "reading_grade"));
  list(o.warnings, str, field(here, "warnings"));

  const labelShown = bool(o.label_shown, field(here, "label_shown"));
  const shown = bool(o.shown, field(here, "shown"));
  const judgment = nullable(o.judgment, readJudgment, field(here, "judgment"));
  const explanation = nullable(o.explanation, readExplanation, field(here, "explanation"));
  if (labelShown && (judgment === null || judgment.label === null))
    throw new DataError(field(here, "label"), "is marked shown, and there is none");
  if (shown && explanation === null)
    throw new DataError(field(here, "explanation"), "is marked shown, and there is none");

  return {
    position,
    list: oneOf(o.list, LISTS, field(here, "list")),
    kind: oneOf(o.kind, KINDS, field(here, "kind")),
    role: oneOf(o.role, ROLES, field(here, "role")),
    text: str(o.text, field(here, "text")),
    headings: list(o.headings, int, field(here, "headings")).map((p) =>
      above(units, p, ["heading", "section_heading"], field(here, "headings")),
    ),
    leadIns: list(o.lead_ins, int, field(here, "lead_ins")).map((p) =>
      above(units, p, ["lead_in"], field(here, "lead_ins")),
    ),
    section: sectionAbove(units, position),
    label: labelShown ? judgment!.label : null,
    sentences: labelShown ? judgment!.sentences : [],
    explanation: shown ? explanation : null,
    notShownBecause: nullable(o.not_shown_because, str, field(here, "not_shown_because")),
  };
}

const RECORD_KEYS = [
  "lines",
  "model",
  "nct_id",
  "prompts",
  "reads",
  "roles_sha256",
  "run_id",
  "schema_version",
  "snapshot_date",
  "split_sha256",
  "story",
  "title",
] as const;

/** Checks the parts no page reads yet, so that a change in them is noticed. */
function checkProvenance(o: Record<(typeof RECORD_KEYS)[number], unknown>, at: At): void {
  str(o.model, field(at, "model"));
  str(o.roles_sha256, field(at, "roles_sha256"));
  str(o.run_id, field(at, "run_id"));
  const prompts = object(o.prompts, ["explanation", "judgment"], field(at, "prompts"));
  for (const name of ["explanation", "judgment"] as const) {
    const where = field(at, `prompts.${name}`);
    const prompt = object(prompts[name], ["sha256", "version"], where);
    str(prompt.sha256, field(where, "sha256"));
    str(prompt.version, field(where, "version"));
  }
  const reads = object(o.reads, ["explanations", "models", "person_read"], field(at, "reads"));
  int(reads.explanations, field(at, "reads.explanations"));
  int(reads.person_read, field(at, "reads.person_read"));
  list(
    reads.models,
    (value, where) => {
      const model = object(value, ["date", "explanations", "name"], where);
      str(model.date, field(where, "date"));
      int(model.explanations, field(where, "explanations"));
      str(model.name, field(where, "name"));
      return null;
    },
    field(at, "reads.models"),
  );
}

/** Reads one record; `units` are the units of its split, by position. */
export function readRecord(value: unknown, file: string, units: ReadonlyMap<number, Unit>): TrialRecord {
  const at: At = { file };
  const o = object(value, RECORD_KEYS, at);
  schema(o.schema_version, 1, at);
  const nct = str(o.nct_id, field(at, "nct_id"));
  const trial: At = { file, trial: nct };
  checkProvenance(o, trial);
  const story = object(o.story, ["id", "sha256", "version"], field(trial, "story"));
  const lines = list(o.lines, (line, where) => readLine(line, where, units), { ...trial, field: "lines" });
  return {
    nct,
    title: str(o.title, field(trial, "title")),
    snapshotDate: str(o.snapshot_date, field(trial, "snapshot_date")),
    splitSha256: str(o.split_sha256, field(trial, "split_sha256")),
    story: {
      id: str(story.id, field(trial, "story.id")),
      version: str(story.version, field(trial, "story.version")),
      sha256: str(story.sha256, field(trial, "story.sha256")),
    },
    lines,
    loose: looseOf([...units.values()], lines, trial),
  };
}
