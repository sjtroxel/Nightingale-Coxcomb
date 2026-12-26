/** A trial's split (`demo/split/`): the trial's own text cut into units. A record names headings by position in it. */
import { field, int, list, nullable, object, schema, str } from "./shape";
import type { At } from "./shape";

export interface Unit {
  position: number;
  kind: string;
  text: string;
}

export interface Split {
  nct: string;
  snapshotDate: string;
  units: ReadonlyMap<number, Unit>;
}

const UNIT_KEYS = [
  "end",
  "headings",
  "kind",
  "lead_ins",
  "position",
  "section",
  "start",
  "text",
  "text_as_served",
] as const;

function readUnit(value: unknown, at: At): Unit {
  const o = object(value, UNIT_KEYS, at);
  int(o.start, field(at, "start"));
  int(o.end, field(at, "end"));
  list(o.headings, str, field(at, "headings"));
  list(o.lead_ins, int, field(at, "lead_ins"));
  nullable(o.section, str, field(at, "section"));
  str(o.text_as_served, field(at, "text_as_served"));
  return {
    position: int(o.position, field(at, "position")),
    kind: str(o.kind, field(at, "kind")),
    text: str(o.text, field(at, "text")),
  };
}

export function readSplit(value: unknown, file: string): Split {
  const at: At = { file };
  const o = object(
    value,
    ["failures", "nct_id", "schema_version", "snapshot_date", "splitter_sha256", "splitter_version", "units"],
    at,
  );
  schema(o.schema_version, 1, at);
  const nct = str(o.nct_id, field(at, "nct_id"));
  const trial: At = { file, trial: nct };
  str(o.splitter_sha256, field(trial, "splitter_sha256"));
  str(o.splitter_version, field(trial, "splitter_version"));
  list(
    o.failures,
    (failure, where) => {
      const f = object(failure, ["kind", "position"], where);
      str(f.kind, field(where, "kind"));
      int(f.position, field(where, "position"));
      return null;
    },
    field(trial, "failures"),
  );
  const units = list(o.units, readUnit, field(trial, "units"));
  return {
    nct,
    snapshotDate: str(o.snapshot_date, field(trial, "snapshot_date")),
    units: new Map(units.map((unit) => [unit.position, unit])),
  };
}
