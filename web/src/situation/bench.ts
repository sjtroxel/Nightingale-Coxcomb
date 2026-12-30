/**
 * The measurement's two free steps (Phase 6.6 IMPLEMENTATION doc sections 3.8 and 10): it writes a run's requests with the very code the
 * function uses, and it reads the replies with the very check the function uses. In between, the Python runner sends the
 * requests as they stand and saves the replies. Neither the function nor a page loads this file; `scripts/situation.mjs` does.
 */
import { createHash } from "node:crypto";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { loadFinder } from "../site/read/finder";
import { checkAnswer } from "./check";
import { MAX_CHARACTERS, MAX_SENTENCES } from "./contract";
import type { Pair } from "./contract";
import { cut } from "./cut";
import { FORM, answerIn, requestFor } from "./request";
import type { Body, Prompt, Setting } from "./request";
import { pack, rulesOf } from "./rules";
import type { Packed } from "./rules";

const FOLDER = "demo/situation";
/** The two sets of the four stories beside trials, and the three of made-up situations. */
export const SETS = ["stories-development", "development", "a", "b", "reserve"] as const;
export type SetName = (typeof SETS)[number];

interface Case {
  id: string;
  nct: string;
  text: string;
}

export interface Asking {
  run: string;
  sets: SetName[];
  prompt: string;
  model: string;
  efforts: Setting["effort"][];
  /** How many times each is asked, to see how much the answers change. Once when it is not said. */
  copies?: number;
}

interface Request {
  id: string;
  case: string;
  nct: string;
  effort: Setting["effort"];
  /** Which time it is asked, in a run that asks more than once. */
  copy?: number;
  /** The rules' numbers, in the trial's order, and what was written, as it was cut. */
  rules: number[];
  sentences: string[];
  body: Body;
}

export interface Requests extends Asking {
  schema_version: 1;
  /** `FORM` when it was written. The first run has none. */
  form?: number;
  prompt_sha256: string;
  requests: Request[];
}

const json = (file: string): unknown => JSON.parse(readFileSync(file, "utf8"));

export function loadPrompt(root: string, version: string): Prompt & { sha256: string } {
  const folder = join(root, FOLDER, "prompts", version);
  const [system, user] = ["system.txt", "user.txt"].map((name) => readFileSync(join(folder, name), "utf8"));
  const sha256 = createHash("sha256").update(`${system}\0${user}`).digest("hex");
  return { version, system: system!, user: user!, sha256 };
}

function casesOf(root: string, set: SetName): Case[] {
  const file = (name: string) => json(join(root, FOLDER, "cases", `${name}.json`));
  if (set !== "a" && set !== "stories-development") return (file(set) as { cases: Case[] }).cases;
  const beside = (file("stories") as Record<string, { story: string; nct: string }[]>)[set]!;
  return beside.map(({ story, nct }) => {
    const { text } = json(join(root, "demo/stories", story, "story-v1.json")) as { text: string };
    return { id: `${story}-${nct}`, nct, text };
  });
}

/** Every made-up situation as the page would cut it: what the keys were marked against, and what a change of `cut.ts` moves. */
export function cutCases(root: string) {
  const made = ["development", "b", "reserve"] as const;
  const cases = made.flatMap((set) => casesOf(root, set).map(({ id, text }) => [id, cut(text)] as const));
  return { schema_version: 1, sentences: Object.fromEntries(cases) };
}
export const cutFile = (root: string) => join(root, FOLDER, "cases", "cut.json");

/** The trials as the function carries them. */
export const packedFrom = (root: string): Packed => pack(loadFinder(root).trials);

export function requestsFor(root: string, packed: Packed, asking: Asking): Requests {
  const { run, sets, prompt: version, model, efforts, copies = 1 } = asking;
  const times = Array.from({ length: copies }, (_, index) => index + 1);
  const { sha256, ...prompt } = loadPrompt(root, version);
  const requests = sets.flatMap((set) =>
    casesOf(root, set).flatMap(({ id, nct, text }) => {
      const trial = packed[nct];
      if (trial === undefined) throw new Error(`${id}: ${nct} has no box`);
      const sentences = cut(text);
      if (sentences.length < 1 || sentences.length > MAX_SENTENCES || text.length > MAX_CHARACTERS)
        throw new Error(`${id}: the page would not send this text`);
      return efforts.flatMap((effort) =>
        times.map((copy) => ({
          id: `${id}-${effort}${copy === 1 ? "" : `-${copy}`}`,
          case: id,
          nct,
          effort,
          ...(copies > 1 && { copy }),
          rules: rulesOf(trial),
          sentences,
          body: requestFor(prompt, { model, effort }, trial, sentences),
        })),
      );
    }),
  );
  if (new Set(requests.map(({ id }) => id)).size !== requests.length) throw new Error("a request is twice");
  const often = copies > 1 && { copies };
  const asked = { run, sets, prompt: version, model, efforts, ...often, prompt_sha256: sha256 };
  return { schema_version: 1, form: FORM, ...asked, requests };
}

export interface ReadReply {
  /** The pairs the page would have shown, or null when the function would have thrown the answer away. */
  beside: Pair[] | null;
  stop: string | null;
}

export const requestsFile = (root: string, run: string) => join(root, FOLDER, "requests", `${run}.json`);
export const readFile = (root: string, run: string) => join(root, FOLDER, "runs", run, "read.json");

/** Every reply that a run has saved, as the function would have read it. */
export function readReplies(root: string, run: string) {
  const { model, requests } = json(requestsFile(root, run)) as Requests;
  const byId = new Map(requests.map((request) => [request.id, request]));
  const folder = join(root, FOLDER, "runs", run);
  const files = readdirSync(folder).filter((name) => /^beside-\d+\.replies\.jsonl$/.test(name));
  const replies = new Map<string, ReadReply>();
  for (const line of files.flatMap((name) =>
    readFileSync(join(folder, name), "utf8").trimEnd().split("\n"),
  )) {
    const { custom_id: id, result } = JSON.parse(line) as {
      custom_id: string;
      result: { type: string; message?: { stop_reason?: string } };
    };
    if (result.type !== "succeeded") continue;
    const request = byId.get(id);
    if (request === undefined || replies.has(id)) throw new Error(`${id}: was not asked, or came back twice`);
    const text = answerIn(result.message, model);
    replies.set(id, {
      beside: text === null ? null : checkAnswer(text, request.rules, request.sentences.length),
      stop: result.message?.stop_reason ?? null,
    });
  }
  const inOrder = requests.flatMap(({ id }) => (replies.has(id) ? [[id, replies.get(id)!] as const] : []));
  return { schema_version: 1, run, replies: Object.fromEntries(inOrder) };
}

/** The runs whose requests were written, in which form, and whether any reply has come. */
export function runsIn(root: string): { run: string; form: number; replied: boolean }[] {
  const folder = join(root, FOLDER, "requests");
  if (!existsSync(folder)) return [];
  return readdirSync(folder)
    .filter((name) => name.endsWith(".json"))
    .map((name) => name.slice(0, -5))
    .map((run) => ({
      run,
      form: (json(requestsFile(root, run)) as Requests).form ?? 1,
      replied: existsSync(readFile(root, run)),
    }));
}

/** How both files are written, so that a rebuild can be compared to the byte. */
export const written = (value: object) => `${JSON.stringify(value, null, 1)}\n`;
