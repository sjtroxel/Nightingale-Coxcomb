/**
 * What the model is asked (Phase 6.6 IMPLEMENTATION doc section 7). The function and the measurement both build their requests here,
 * so what was measured is what runs. The prompt's words are files, `demo/situation/prompts/`, handed in; the shape of the
 * trial and of the parent's sentences is this file's.
 */
import type { PackedLine, PackedTrial } from "./rules.js";
import { rulesOf } from "./rules.js";

export interface Prompt {
  /** Its folder's name, such as `pair-v1`. */
  version: string;
  system: string;
  /** With a place for each of `SLOTS`. */
  user: string;
}

export interface Setting {
  model: string;
  effort: "low" | "medium" | "high";
}

/**
 * How this file writes a trial out. A change to it is a new number, so that a run made in an older form is known for one.
 * 2: without the trial's own numbers. In `dev-1` a sentence about a catheter stood beside our rule 4, because the trial calls
 * its rule on catheters "4." and we call it 5 (2026-12-30).
 */
export const FORM = 2;

/** Thinking and answer together. The longest list of rules, 140, needs about 2,500 for its answer. */
export const MAX_TOKENS = 8_000;
/** The reading stays in the United States, for a tenth more. */
const GEO = "us";

const SLOTS = ["title", "conditions", "inclusion", "exclusion", "sentences", "rules"] as const;
type Slot = (typeof SLOTS)[number];

/** The same for every call, so that nothing of a parent's is in it: schemas are kept for a day. */
const numbers = { type: "array", items: { type: "integer" } };
const SCHEMA = {
  type: "object",
  properties: {
    rules: {
      type: "array",
      items: {
        type: "object",
        properties: { rule: { type: "integer" }, sentences: numbers },
        required: ["rule", "sentences"],
        additionalProperties: false,
      },
    },
  },
  required: ["rules"],
  additionalProperties: false,
};

export interface Body {
  model: string;
  max_tokens: number;
  inference_geo: string;
  system: string;
  messages: [{ role: "user"; content: string }];
  output_config: {
    effort: Setting["effort"];
    format: { type: "json_schema"; schema: typeof SCHEMA };
  };
}

/** On one line, so that a line break in a sentence can't start what looks like another. */
const evened = (text: string) => text.replace(/\s+/g, " ").trim();

/** "4. " or "(4) " before a line's words, once or more: the trial's own count, which is seldom ours. */
const OWN_NUMBER = /^(?:\(?\d{1,2}[.)]\s+)+(?=\S)/;

const bare = (text: string) => evened(text).replace(OWN_NUMBER, "");

function outline(lines: readonly PackedLine[], list: PackedLine["list"]): string {
  const rules = new Set(lines.filter(({ rule }) => rule).map(({ position }) => position));
  const rows = lines
    .filter((line) => line.list === list)
    .map(({ position, rule, text, under }) =>
      rule
        ? `${"  ".repeat(under.filter((above) => rules.has(above)).length)}[${position}] ${bare(text)}`
        : `# ${bare(text)}`,
    );
  return rows.length === 0 ? "(nothing)" : rows.join("\n");
}

/** Puts each value in its place once. What stands in a value is never read as a place. */
export function filled(prompt: Prompt, values: Record<Slot, string>): string {
  const named = [...prompt.user.matchAll(/\{([a-z]+)\}/g)].map((match) => match[1]!);
  if ([...named].sort().join() !== [...SLOTS].sort().join())
    throw new Error(`prompt ${prompt.version}: user.txt must name each of ${SLOTS.join(", ")} once`);
  return prompt.user.replace(/\{([a-z]+)\}/g, (_, slot: Slot) => values[slot]);
}

export function requestFor(
  prompt: Prompt,
  setting: Setting,
  trial: PackedTrial,
  sentences: readonly string[],
): Body {
  const user = filled(prompt, {
    title: evened(trial.title),
    conditions: trial.conditions.map(evened).join("; "),
    inclusion: outline(trial.lines, "inclusion"),
    exclusion: outline(trial.lines, "exclusion"),
    sentences: sentences.map((sentence, index) => `${index + 1}. ${evened(sentence)}`).join("\n"),
    rules: rulesOf(trial).join(", "),
  });
  return {
    model: setting.model,
    max_tokens: MAX_TOKENS,
    inference_geo: GEO,
    system: prompt.system,
    messages: [{ role: "user", content: user }],
    output_config: { effort: setting.effort, format: { type: "json_schema", schema: SCHEMA } },
  };
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

/**
 * What the model wrote, for `checkAnswer`, or null when the reply is not a whole answer from the model that was asked: cut
 * off, refused, or another model's. What it wrote in refusing goes nowhere.
 */
export function answerIn(message: unknown, model: string): string | null {
  if (!isRecord(message) || message["model"] !== model || message["stop_reason"] !== "end_turn") return null;
  if (!Array.isArray(message["content"])) return null;
  const texts = (message["content"] as unknown[]).filter(
    (block): block is { text: string } =>
      isRecord(block) && block["type"] === "text" && typeof block["text"] === "string",
  );
  return texts.length === 1 ? texts[0]!.text : null;
}
