/** A frozen made-up story (`demo/stories/<id>/story-v1.json`). Its file bytes are hashed, and each record names that hash. */
import { field, list, object, schema, str } from "./shape";
import type { At } from "./shape";

export interface Story {
  id: string;
  version: string;
  text: string;
  /** The story cut into sentences; a record's cited sentences are positions in this list. */
  sentences: string[];
}

export function readStory(value: unknown, file: string): Story {
  const at: At = { file };
  const o = object(
    value,
    ["id", "numbering", "punkt_sha256", "schema_version", "sentences", "sha256", "text", "version"],
    at,
  );
  schema(o.schema_version, 1, at);
  str(o.numbering, field(at, "numbering"));
  str(o.punkt_sha256, field(at, "punkt_sha256"));
  str(o.sha256, field(at, "sha256"));
  return {
    id: str(o.id, field(at, "id")),
    version: str(o.version, field(at, "version")),
    text: str(o.text, field(at, "text")),
    sentences: list(o.sentences, str, field(at, "sentences")),
  };
}
