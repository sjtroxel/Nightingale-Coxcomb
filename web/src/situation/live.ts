/**
 * The real reader (Phase 6.6 IMPLEMENTATION doc sections 7, 8 and 12.6): it asks Anthropic's model, with the request and the
 * reading of the reply that were measured (request.ts). `LIVE` is what `demo/situation/lock.toml` names, and live.test.ts holds the
 * two equal, down to every request that the last measurement sent.
 *
 * What goes wrong comes out as one word or a status number. An error's own text is never passed on: it can repeat what was sent.
 */
import Anthropic from "@anthropic-ai/sdk";
import type { Read, Reader } from "./reader.js";
import { answerIn, requestFor } from "./request.js";
import type { Prompt, Setting } from "./request.js";

export const LIVE = {
  prompt: "pair-v4",
  prompt_sha256: "18de66a238472bbefc404bede1c72c757b0a582a1a504472cbc15d5f45fe6710",
  setting: { model: "claude-haiku-5-5", effort: "medium" } satisfies Setting,
} as const;

/**
 * For everything together: the first try, the wait and the second try. The longest answer measured needs about 26 seconds, and
 * the most the model may write about 30. With what the way here and back takes, a reader never waits over 40.
 */
export const DEADLINE_MS = 38_000;
/** One more try, by the SDK, after a dropped connection, a full minute or an error of Anthropic's own. */
const MORE_TRIES = 1;

/**
 * How Anthropic says that a maximum set in its Console is met, the workspace's or the whole account's: a plain 400, with no code
 * of its own ("Rate limits", platform.claude.com, read 2026-12-31). So its words are looked at here, and go no further.
 */
const MAXIMUM_MET = /^You have reached your specified (?:workspace )?API usage limits/;
/** And that the account has no money left. */
const NO_MONEY = /^Your credit balance is too low/;
/** Statuses that mean the key no longer works: disabled or deleted, no payment, not allowed. Turning it off is one of our switches. */
const TURNED_OFF = [401, 402, 403];

/** Ways a reply ends that are worth telling apart in the log. */
const STOPS = ["max_tokens", "refusal", "schema_enforcement_failed"];

function failure(error: unknown, late: boolean): Read {
  if (late) return { failed: "no-answer", why: "late" };
  if (error instanceof Anthropic.EnforcedSpendLimitReachedError) return { failed: "month" };
  if (error instanceof Anthropic.BadRequestError) {
    const { message } = (error.error as { error?: { message?: unknown } } | undefined)?.error ?? {};
    if (typeof message === "string" && MAXIMUM_MET.test(message)) return { failed: "month" };
    if (typeof message === "string" && NO_MONEY.test(message)) return { failed: "off", why: "no money" };
  }
  if (error instanceof Anthropic.APIUserAbortError) return { failed: "no-answer", why: "stopped" };
  if (error instanceof Anthropic.APIConnectionError) return { failed: "no-answer", why: "connection" };
  if (error instanceof Anthropic.APIError && typeof error.status === "number") {
    const { status } = error;
    return { failed: TURNED_OFF.includes(status) ? "off" : "no-answer", why: `status ${status}` };
  }
  return { failed: "no-answer", why: "other" };
}

export interface Way {
  key: string;
  prompt: () => Prompt;
  /** For the tests, which send nothing. */
  fetch?: typeof fetch;
  deadline?: number;
}

export function liveReader({ key, prompt, fetch, deadline = DEADLINE_MS }: Way): Reader {
  // The address and the log are said here, so that no setting of the host's can change them.
  const client = new Anthropic({
    apiKey: key,
    baseURL: "https://api.anthropic.com",
    logLevel: "off",
    maxRetries: MORE_TRIES,
    timeout: deadline,
    ...(fetch && { fetch }),
  });
  return async (trial, sentences, signal) => {
    const clock = AbortSignal.timeout(deadline);
    try {
      const body = requestFor(prompt(), LIVE.setting, trial, sentences);
      const message = await client.messages.create(body, { signal: AbortSignal.any([signal, clock]) });
      const text = answerIn(message, LIVE.setting.model);
      if (text === null) {
        const stop = STOPS.find((known) => known === message.stop_reason);
        return { failed: "unreadable", why: stop ?? "not whole" };
      }
      return { text, tokens: { in: message.usage.input_tokens, out: message.usage.output_tokens } };
    } catch (error) {
      return failure(error, clock.aborted);
    }
  };
}
