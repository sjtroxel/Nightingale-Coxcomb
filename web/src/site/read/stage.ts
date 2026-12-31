/**
 * The rules of each trial that say whether it is for a cancer just found or one that came back, from `demo/finder/stage.json`
 * (Phase 6.5 IMPLEMENTATION doc section 13.10). An AI model picked them; `finder/stage.py` holds the file to the trials' lines.
 */
import { DataError, field, int, isRecord, list, object, readJson, schema, str } from "./shape";

export const STAGE = "demo/finder/stage.json";

/** By trial, the positions of those lines. A trial with none is not there. */
export function readStage(root: string): Map<string, number[]> {
  const at = { file: STAGE };
  const keys = ["read_sha256", "reasons", "schema_version", "trials", "words"] as const;
  const o = object(readJson(root, STAGE).value, keys, at);
  schema(o.schema_version, 1, at);
  const rows = list(
    o.trials,
    (value, here): [string, number[]] => {
      const row = object(value, ["dropped", "kept", "nct_id"], here);
      if (!isRecord(row.dropped)) throw new DataError(field(here, "dropped"), "is not an object");
      return [str(row.nct_id, field(here, "nct_id")), list(row.kept, int, field(here, "kept"))];
    },
    field(at, "trials"),
  );
  return new Map(rows.filter(([, kept]) => kept.length > 0));
}
