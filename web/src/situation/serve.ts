/**
 * The function, but for what the host gives it (Phase 6.6 IMPLEMENTATION doc section 8): `api/beside.ts` hands it those parts, and the
 * tests hand it made-up ones. It takes a trial's number and a parent's sentences and returns numbers. It keeps nothing.
 *
 * What it may print is one line of outcome, times and counts. Never a sentence, a trial's number, an address, or the words
 * of an error, since an error can repeat what was sent.
 */
import { checkAnswer } from "./check.js";
import { MAX_BODY_BYTES, VERSION, readAsked } from "./contract.js";
import type { Answer, Opening, Pair, Reason } from "./contract.js";
import { closed, rest, take } from "./limits.js";
import type { Counts, Limits } from "./limits.js";
import type { Reader } from "./reader.js";
import { rulesOf } from "./rules.js";
import type { Packed } from "./rules.js";

export interface Parts {
  /** Null when the feature is switched off. */
  reader: Reader | null;
  packed: () => Packed;
  counts: Counts;
  limits: Limits;
  /** Scrambles the addresses it counts. */
  secret: string;
  now: () => Date;
  print: (line: string) => void;
}

/** What the browser is told for each reason, for whoever looks at the network and not at the page. */
const STATUS: Record<Reason, number> = {
  off: 503,
  day: 503,
  month: 503,
  address: 429,
  "old-page": 409,
  "bad-request": 400,
  "no-answer": 504,
  unreadable: 502,
};

const reply = (status: number, body: Answer | Opening) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
const refuse = (reason: Reason) => reply(STATUS[reason], { version: VERSION, reason });

/** Whether a page of this very site sent it. A browser always names the page's own site on a POST. */
function fromOwnPage(request: Request): boolean {
  const site = request.headers.get("sec-fetch-site");
  if (site !== null && site !== "same-origin") return false;
  const host = request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  try {
    return host !== null && new URL(request.headers.get("origin") ?? "").host === host;
  } catch {
    return false;
  }
}

/** The body's text, or null when it is not JSON by its own word or is longer than any page of ours sends. */
async function bodyOf(request: Request): Promise<string | null> {
  if (!/^application\/json\b/i.test(request.headers.get("content-type") ?? "")) return null;
  if (Number(request.headers.get("content-length") ?? 0) > MAX_BODY_BYTES) return null;
  const reader = request.body?.getReader();
  if (reader === undefined) return null;
  const parts: Uint8Array[] = [];
  let length = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    length += value.length;
    if (length > MAX_BODY_BYTES) {
      await reader.cancel();
      return null;
    }
    parts.push(value);
  }
  return Buffer.concat(parts).toString("utf8");
}

function parsed(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return undefined;
  }
}

type Outcome =
  { beside: Pair[]; rules: number; tokens?: { in: number; out: number } } | { reason: Reason; why?: string };

async function read(request: Request, parts: Parts): Promise<Outcome> {
  const { reader, counts, limits, secret, now } = parts;
  if (reader === null) return { reason: "off" };
  if (!fromOwnPage(request)) return { reason: "bad-request" };
  const text = await bodyOf(request);
  const asked = text === null ? null : readAsked(parsed(text));
  if (asked === null) return { reason: "bad-request" };
  const packed = parts.packed();
  const trial = Object.hasOwn(packed, asked.nct) ? packed[asked.nct] : undefined;
  if (trial === undefined) return { reason: "bad-request" };
  if (trial.sum !== asked.sum) return { reason: "old-page" };

  // The host writes this header itself, over anything a visitor put there.
  const address = (request.headers.get("x-forwarded-for") ?? "").split(",")[0]!.trim();
  const full = await take(counts, limits, { address, now: now(), secret });
  if (full !== null) return { reason: full };

  const answer = await reader(trial, asked.sentences, request.signal);
  if ("failed" in answer) {
    if (answer.failed === "month" || answer.failed === "off") await rest(counts, answer.failed);
    return { reason: answer.failed, ...(answer.why !== undefined && { why: answer.why }) };
  }
  const rules = rulesOf(trial);
  const beside = checkAnswer(answer.text, rules, asked.sentences.length);
  if (beside === null) return { reason: "unreadable" };
  return { beside, rules: rules.length, ...(answer.tokens && { tokens: answer.tokens }) };
}

export function serve(parts: Parts): (request: Request) => Promise<Response> {
  return async (request) => {
    const began = performance.now();
    const took = () => `${Math.round(performance.now() - began)} ms`;
    try {
      if (request.method === "GET") {
        // "Are you open?", asked when a reader opens the box. It says nothing about them, and it asks the model nothing.
        const reason = parts.reader === null ? "off" : await closed(parts.counts, parts.limits, parts.now());
        parts.print(`beside: open? ${reason ?? "yes"}, ${took()}`);
        return reason === null ? reply(200, { version: VERSION, open: true }) : refuse(reason);
      }
      if (request.method !== "POST") {
        parts.print("beside: another method");
        return new Response(null, {
          status: 405,
          headers: { Allow: "GET, POST", "Cache-Control": "no-store" },
        });
      }
      const outcome = await read(request, parts);
      if ("reason" in outcome) {
        const why = outcome.why === undefined ? "" : `, ${outcome.why}`;
        parts.print(`beside: ${outcome.reason}${why}, ${took()}`);
        return refuse(outcome.reason);
      }
      const { beside, rules, tokens } = outcome;
      const used = tokens === undefined ? "" : `, ${tokens.in} tokens in, ${tokens.out} out`;
      parts.print(`beside: answered, ${rules} rules${used}, ${took()}`);
      return reply(200, { version: VERSION, beside });
    } catch {
      // Whatever went wrong, its words stay here: they could hold the parent's.
      parts.print(`beside: failed, ${took()}`);
      return refuse("no-answer");
    }
  };
}
