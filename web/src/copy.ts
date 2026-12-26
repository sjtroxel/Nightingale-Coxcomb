import raw from "./copy.json";

/**
 * Every sentence the page shows lives in `copy.json`, keyed by page (Phase 1.5 IMPLEMENTATION doc section 12.3), and
 * this file reads it. The numbers are never in a sentence: an entry names them as `{slots}`, and the page fills them
 * from `data/page.json` (src/format.ts). The word check (src/nightingale_coxcomb/wording.py) reads the same file.
 *
 * `voice` is `own` (the site speaking) or `quoted` (somebody else's text, with a required `source`): the word check
 * skips what is quoted. While a sentence of his is unwritten, its text holds `[his: ...]` saying what goes there; the
 * test "his words are written" (src/copy.test.ts) and `scripts/check-dist.mjs` both fail while any remains.
 *
 * `draft: true` means Claude wrote the words and he has not approved them. It never fails `make check`; it stops a deploy
 * (src/nightingale_coxcomb/deploy.py), and `scripts/check-dist.mjs` prints how many remain.
 */
export const PLACEHOLDER_MARK = "[his:";

/** An entry is still a placeholder while its text holds the marker anywhere. */
export function isPlaceholder(text: string): boolean {
  return text.includes(PLACEHOLDER_MARK);
}

export type Voice = "own" | "quoted";

/** A reasoned exception to the word check (IMPLEMENTATION doc section 12.4); printed on every run of it. */
export interface Allow {
  term: string;
  reason: string;
}

export interface Entry {
  key: string;
  voice: Voice;
  text: string;
  /** Required when `voice` is `quoted`: where the text comes from. */
  source: string | null;
  /** The `{names}` in the text, each one declared here and each one in the text. */
  slots: readonly string[];
  allow: readonly Allow[];
  /** Claude's words, not yet approved by him. */
  draft: boolean;
}

export type Copy = Readonly<Record<string, readonly Entry[]>>;

export class CopyError extends Error {
  constructor(message: string) {
    super(`copy.json: ${message}`);
    this.name = "CopyError";
  }
}

const SLOT = /\{([A-Za-z_][A-Za-z0-9_]*)\}/g;

/** The `{names}` a text holds, in order of first appearance. */
export function slotsIn(text: string): string[] {
  const names: string[] = [];
  for (const match of text.matchAll(SLOT)) {
    const name = match[1]!;
    if (!names.includes(name)) names.push(name);
  }
  return names;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function onlyKeys(object: Record<string, unknown>, allowed: readonly string[], where: string): void {
  for (const key of Object.keys(object)) {
    if (!allowed.includes(key)) throw new CopyError(`${where}: unknown key "${key}"`);
  }
}

function readAllow(value: unknown, where: string): Allow[] {
  if (!Array.isArray(value)) throw new CopyError(`${where}: "allow" must be a list`);
  return value.map((item, index) => {
    const at = `${where}, allow #${index + 1}`;
    if (!isRecord(item)) throw new CopyError(`${at}: must be an object with "term" and "reason"`);
    onlyKeys(item, ["term", "reason"], at);
    const { term, reason } = item;
    if (typeof term !== "string" || term.trim() === "")
      throw new CopyError(`${at}: "term" must be a non-empty string`);
    if (typeof reason !== "string" || reason.trim() === "")
      throw new CopyError(`${at}: "reason" must be a non-empty string`);
    return { term, reason };
  });
}

function readEntry(value: unknown, page: string, index: number, seen: Set<string>): Entry {
  const nth = `page "${page}", entry #${index + 1}`;
  if (!isRecord(value)) throw new CopyError(`${nth}: must be an object`);
  const key = value["key"];
  if (typeof key !== "string" || key.trim() === "")
    throw new CopyError(`${nth}: "key" must be a non-empty string`);
  const where = `page "${page}", entry "${key}"`;
  onlyKeys(value, ["key", "voice", "text", "source", "slots", "allow", "draft"], where);
  if (seen.has(key)) throw new CopyError(`${where}: duplicate key`);
  seen.add(key);
  const { voice, text } = value;
  if (voice !== "own" && voice !== "quoted")
    throw new CopyError(`${where}: "voice" must be "own" or "quoted"`);
  if (typeof text !== "string") throw new CopyError(`${where}: "text" must be a string`);
  let source: string | null = null;
  if ("source" in value) {
    if (typeof value["source"] !== "string" || value["source"].trim() === "")
      throw new CopyError(`${where}: "source" must be a non-empty string`);
    source = value["source"];
  }
  if (voice === "quoted" && source === null) throw new CopyError(`${where}: a quoted entry needs a "source"`);
  let slots: string[] = [];
  if ("slots" in value) {
    const declared = value["slots"];
    if (!Array.isArray(declared) || declared.some((name) => typeof name !== "string"))
      throw new CopyError(`${where}: "slots" must be a list of names`);
    slots = declared as string[];
    if (new Set(slots).size !== slots.length) throw new CopyError(`${where}: "slots" names a slot twice`);
  }
  const used = slotsIn(text);
  for (const name of used) {
    if (!slots.includes(name))
      throw new CopyError(`${where}: the text uses {${name}}, which "slots" does not declare`);
  }
  for (const name of slots) {
    if (!used.includes(name))
      throw new CopyError(`${where}: "slots" declares {${name}}, which the text does not use`);
  }
  const allow = "allow" in value ? readAllow(value["allow"], where) : [];
  if ("draft" in value && value["draft"] !== true)
    throw new CopyError(`${where}: "draft" must be true, or left out`);
  return { key, voice, text, source, slots, allow, draft: "draft" in value };
}

/** Reads the copy file's parsed JSON, and refuses what the page and the word check could not rely on. */
export function readCopy(value: unknown): Copy {
  if (!isRecord(value)) throw new CopyError("the file must be an object");
  onlyKeys(value, ["pages"], "the file");
  const pages = value["pages"];
  if (!isRecord(pages) || Object.keys(pages).length === 0)
    throw new CopyError('"pages" must name at least one page');
  const out: Record<string, Entry[]> = {};
  for (const [name, page] of Object.entries(pages)) {
    if (!isRecord(page)) throw new CopyError(`page "${name}": must be an object`);
    onlyKeys(page, ["entries"], `page "${name}"`);
    const entries = page["entries"];
    if (!Array.isArray(entries) || entries.length === 0)
      throw new CopyError(`page "${name}": "entries" must be a non-empty list`);
    const seen = new Set<string>();
    out[name] = entries.map((item, index) => readEntry(item, name, index, seen));
  }
  return out;
}

export function entriesOf(copy: Copy, page: string): readonly Entry[] {
  const entries = copy[page];
  if (entries === undefined) throw new CopyError(`no page "${page}"`);
  return entries;
}

/** The one entry with this key on this page; a page that asks for a key the file lacks is refused, naming it. */
export function entryOf(copy: Copy, page: string, key: string): Entry {
  const found = entriesOf(copy, page).find((entry) => entry.key === key);
  if (found === undefined) throw new CopyError(`page "${page}" has no entry "${key}"`);
  return found;
}

/** The entry's text with each `{slot}` replaced; every declared slot must have a value. */
export function fillSlots(entry: Entry, values: Readonly<Record<string, string>>): string {
  return entry.text.replace(SLOT, (_whole, name: string) => {
    const value = values[name];
    if (value === undefined) throw new CopyError(`entry "${entry.key}": no value for the slot {${name}}`);
    return value;
  });
}

export const copy: Copy = readCopy(raw);
