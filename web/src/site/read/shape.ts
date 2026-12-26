/**
 * What every reader of the demo's committed files shares (Phase 6 Part A IMPLEMENTATION doc section 4), in the manner of
 * src/copy.ts: a key the code does not know, or one that is missing, is refused. A message names the file, the trial,
 * the position and the field. It never carries a trial's or a story's text, so a build log holds none.
 */
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { join } from "node:path";

/** Where in the files a problem is. */
export interface At {
  file: string;
  trial?: string;
  position?: number;
  field?: string;
}

export class DataError extends Error {
  constructor(at: At, problem: string) {
    const place = [
      at.file,
      at.trial === undefined ? "" : `trial ${at.trial}`,
      at.position === undefined ? "" : `position ${at.position}`,
      at.field === undefined ? "" : `field ${at.field}`,
    ]
      .filter((part) => part !== "")
      .join(", ");
    super(`${place}: ${problem}`);
    this.name = "DataError";
  }
}

/** The same place, further down: `field(at, "title")`. Nested names are joined with dots. */
export function field(at: At, name: string): At {
  return { ...at, field: at.field === undefined ? name : `${at.field}.${name}` };
}

export function sha256(bytes: Uint8Array): string {
  return createHash("sha256").update(bytes).digest("hex");
}

export interface FileRead {
  bytes: Buffer;
  value: unknown;
}

/** The bytes (for hashes) and the parsed JSON of a file under `root`, whose path names it in messages. */
export function readJson(root: string, file: string): FileRead {
  let bytes: Buffer;
  try {
    bytes = readFileSync(join(root, file));
  } catch {
    throw new DataError({ file }, "cannot be read");
  }
  try {
    return { bytes, value: JSON.parse(bytes.toString("utf8")) as unknown };
  } catch {
    // Node's own message quotes the text around the fault, so it is dropped.
    throw new DataError({ file }, "is not valid JSON");
  }
}

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** An object with exactly these keys: none unknown, none missing. */
export function object<K extends string>(value: unknown, keys: readonly K[], at: At): Record<K, unknown> {
  if (!isRecord(value)) throw new DataError(at, "must be an object");
  for (const key of Object.keys(value)) {
    if (!(keys as readonly string[]).includes(key)) throw new DataError(at, `unknown key "${key}"`);
  }
  for (const key of keys) {
    if (!(key in value)) throw new DataError(at, `missing key "${key}"`);
  }
  return value as Record<K, unknown>;
}

export function str(value: unknown, at: At): string {
  if (typeof value !== "string") throw new DataError(at, "must be a string");
  return value;
}

export function int(value: unknown, at: At): number {
  if (typeof value !== "number" || !Number.isInteger(value))
    throw new DataError(at, "must be a whole number");
  return value;
}

export function num(value: unknown, at: At): number {
  if (typeof value !== "number" || !Number.isFinite(value)) throw new DataError(at, "must be a number");
  return value;
}

export function bool(value: unknown, at: At): boolean {
  if (typeof value !== "boolean") throw new DataError(at, "must be true or false");
  return value;
}

export function nullable<T>(value: unknown, read: (value: unknown, at: At) => T, at: At): T | null {
  return value === null ? null : read(value, at);
}

export function list<T>(value: unknown, read: (value: unknown, at: At) => T, at: At): T[] {
  if (!Array.isArray(value)) throw new DataError(at, "must be a list");
  return value.map((item, index) => read(item, field(at, String(index))));
}

export function oneOf<T extends string>(value: unknown, allowed: readonly T[], at: At): T {
  if (typeof value !== "string" || !(allowed as readonly string[]).includes(value))
    throw new DataError(at, "is not one of the values the code knows");
  return value as T;
}

/** The file's `schema_version` must be the one this code was written for. */
export function schema(value: unknown, known: number, at: At): void {
  if (value !== known)
    throw new DataError(field(at, "schema_version"), `the code knows version ${known} only`);
}
