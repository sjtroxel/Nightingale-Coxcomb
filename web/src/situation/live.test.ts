// @vitest-environment node
import { readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import { packedFrom } from "./bench";
import type { ReadReply, Requests } from "./bench";
import { checkAnswer } from "./check";
import { LIMITS } from "./limits";
import { DEADLINE_MS, LIVE, liveReader } from "./live";
import { livePrompt } from "./prompt";
import type { Prompt } from "./request";
import { rulesOf } from "./rules";
import type { Packed } from "./rules";
import { serve } from "./serve";
import { settingsFrom } from "./settings";
import { madeUpCounts } from "./testing";

const ROOT = resolve(fileURLToPath(new URL(".", import.meta.url)), "../../..");
const file = (name: string) => readFileSync(join(ROOT, name), "utf8");
const NCT = "NCT05645718";
const MARK = "Zebrafinch";
const SAID = [`${MARK} is seven.`, "He had one seizure during treatment."];
const KEY = "a made-up key";

let packed: Packed;
let prompt: Prompt;
beforeAll(() => {
  packed = packedFrom(ROOT);
  prompt = livePrompt(ROOT);
});
afterEach(() => vi.unstubAllEnvs());

type Reply = () => Response | Promise<Response>;
/** The real reader, with the SDK's own code, on replies that never came from anywhere. The last one is given again. */
function reading(replies: ((signal: AbortSignal) => Response | Promise<Response>)[], deadline = DEADLINE_MS) {
  const sent: { url: string; headers: Headers; body: unknown }[] = [];
  const fetch = async (url: string | URL | Request, init: RequestInit = {}) => {
    const reply = replies[Math.min(sent.length, replies.length - 1)]!;
    sent.push({
      url: String(url),
      headers: new Headers(init.headers),
      body: JSON.parse(String(init.body)),
    });
    return reply(init.signal!);
  };
  return { sent, read: liveReader({ key: KEY, prompt: () => prompt, fetch, deadline }) };
}
const json = (status: number, value: unknown, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "content-type": "application/json", ...headers },
  });
const refusal = (
  status: number,
  type: string,
  message: string,
  details?: object,
  headers?: Record<string, string>,
) => json(status, { type: "error", error: { type, message, ...(details && { details }) } }, headers);
const whole = (over: object = {}) => ({
  id: "msg_1",
  type: "message",
  role: "assistant",
  model: LIVE.setting.model,
  stop_reason: "end_turn",
  content: [
    { type: "thinking", thinking: "", signature: "x" },
    { type: "text", text: '{"rules":[]}' },
  ],
  usage: { input_tokens: 10, output_tokens: 5 },
  ...over,
});
/** What a server does that never answers: nothing, until the asker hangs up. */
const never = (signal: AbortSignal) =>
  new Promise<Response>((_, fail) => signal.addEventListener("abort", () => fail(signal.reason)));
const open = () => new AbortController().signal;

const workspaceMet =
  "You have reached your specified workspace API usage limits. You will regain access on 2027-02-01 at 00:00 UTC.";

describe("the live function is the one that was measured", () => {
  it("names the lock's prompt, model and effort", () => {
    const lock = file("demo/situation/lock.toml");
    const named = (key: string) => new RegExp(`^${key} = "([^"]*)"$`, "m").exec(lock)?.[1];
    expect({
      prompt: named("prompt"),
      prompt_sha256: named("prompt_sha256"),
      setting: { model: named("model"), effort: named("effort") },
    }).toEqual(LIVE);
  });

  it("sends every request of the last measurement as it was sent then, and reads every reply the same", async () => {
    const { requests } = JSON.parse(file("demo/situation/requests/measure-2.json")) as Requests;
    const { replies } = JSON.parse(file("demo/situation/runs/measure-2/read.json")) as {
      replies: Record<string, ReadReply>;
    };
    const saved = new Map(
      file("demo/situation/runs/measure-2/beside-1.replies.jsonl")
        .trimEnd()
        .split("\n")
        .map((line) => JSON.parse(line) as { custom_id: string; result: { message: object } })
        .map(({ custom_id, result }) => [custom_id, result.message]),
    );
    expect(requests).toHaveLength(96);
    for (const { id, nct, rules, sentences, body } of requests) {
      const { sent, read } = reading([() => json(200, saved.get(id))]);
      const answer = await read(packed[nct]!, sentences, open());
      expect(sent.map((one) => one.body)).toEqual([body]);
      if (!("text" in answer)) throw new Error(`${id}: was not read`);
      expect(checkAnswer(answer.text, rules, sentences.length)).toEqual(replies[id]!.beside);
    }
  });

  it("asks Anthropic and nobody else, whatever the host's settings say, in the API's version of the measurement", async () => {
    vi.stubEnv("ANTHROPIC_BASE_URL", "https://elsewhere.example");
    vi.stubEnv("ANTHROPIC_AUTH_TOKEN", "another");
    const { sent, read } = reading([() => json(200, whole())]);
    await read(packed[NCT]!, SAID, open());
    expect(sent).toHaveLength(1);
    expect(sent[0]!.url).toBe("https://api.anthropic.com/v1/messages");
    expect(sent[0]!.headers.get("anthropic-version")).toBe("2026-10-21");
    expect([...sent[0]!.headers.values()].join()).not.toContain("another");
  });
});

describe("the month's maximum", () => {
  const ways: [string, Reply][] = [
    ["the workspace's", () => refusal(400, "invalid_request_error", workspaceMet)],
    [
      "the account's own",
      () => refusal(400, "invalid_request_error", workspaceMet.replace("workspace ", "")),
    ],
    [
      "Anthropic's for the account",
      () =>
        refusal(429, "rate_limit_error", "You have reached your API usage limits: ...", {
          error_code: "enforced_spend_limit_reached",
        }),
    ],
  ];
  it.each(ways)("is known for what it is: %s", async (_, reply) => {
    const { read } = reading([reply]);
    expect(await read(packed[NCT]!, SAID, open())).toEqual({ failed: "month" });
  });

  it("is not what another refused request is taken for", async () => {
    const about = `messages.0: ${SAID[0]} You have reached your specified workspace API usage limits`;
    const { sent, read } = reading([() => refusal(400, "invalid_request_error", about)]);
    expect(await read(packed[NCT]!, SAID, open())).toEqual({ failed: "no-answer", why: "status 400" });
    expect(sent).toHaveLength(1);
  });
});

describe("a key that no longer works", () => {
  const ways: [string, Reply, string][] = [
    ["disabled", () => refusal(401, "authentication_error", "invalid x-api-key"), "status 401"],
    ["not paid for", () => refusal(402, "billing_error", "Payment problem"), "status 402"],
    ["not allowed", () => refusal(403, "permission_error", "Not allowed"), "status 403"],
    [
      "with no money behind it",
      () => refusal(400, "invalid_request_error", "Your credit balance is too low to access the API."),
      "no money",
    ],
  ];
  it.each(ways)("is told as turned off, and is not tried twice: %s", async (_, reply, why) => {
    const { sent, read } = reading([reply]);
    expect(await read(packed[NCT]!, SAID, open())).toEqual({ failed: "off", why });
    expect(sent).toHaveLength(1);
  });
});

describe("a second try", () => {
  const busy = () => refusal(529, "overloaded_error", "Overloaded", undefined, { "retry-after-ms": "5" });
  it("is made after an error that may pass, and only one", async () => {
    const once = reading([busy, () => json(200, whole())]);
    expect(await once.read(packed[NCT]!, SAID, open())).toHaveProperty("text");
    expect(once.sent).toHaveLength(2);
    expect(once.sent[1]!.body).toEqual(once.sent[0]!.body);
    const twice = reading([busy]);
    expect(await twice.read(packed[NCT]!, SAID, open())).toEqual({ failed: "no-answer", why: "status 529" });
    expect(twice.sent).toHaveLength(2);
  });

  it("is made after a dropped connection", async () => {
    const dropped = () => Promise.reject(new TypeError("fetch failed"));
    const { sent, read } = reading([dropped]);
    expect(await read(packed[NCT]!, SAID, open())).toEqual({ failed: "no-answer", why: "connection" });
    expect(sent).toHaveLength(2);
  });
});

describe("the wait", () => {
  it("leaves room for the longest answer, and ends before a reader has waited 40 seconds", () => {
    expect(DEADLINE_MS).toBeGreaterThan(30_000);
    expect(DEADLINE_MS).toBeLessThan(40_000);
    const { functions } = JSON.parse(file("web/vercel.json")) as {
      functions: Record<string, { maxDuration: number }>;
    };
    expect(functions["api/beside.ts"]!.maxDuration * 1000).toBeGreaterThan(DEADLINE_MS + 10_000);
  });

  const soon = 150;
  const slow: [string, (signal: AbortSignal) => Response | Promise<Response>][] = [
    ["no answer comes", never],
    [
      "it is told to come back in a minute",
      () => refusal(429, "rate_limit_error", "Slow down", undefined, { "retry-after": "60" }),
    ],
  ];
  it.each(slow)("is one for both tries together: %s", async (_, reply) => {
    const { sent, read } = reading([reply], soon);
    const began = performance.now();
    expect(await read(packed[NCT]!, SAID, open())).toEqual({ failed: "no-answer", why: "late" });
    expect(performance.now() - began).toBeLessThan(soon * 5);
    expect(sent).toHaveLength(1);
  });

  it("ends when the reader stops it, and nothing is sent again", async () => {
    const { sent, read } = reading([never]);
    const reader = new AbortController();
    const answer = read(packed[NCT]!, SAID, reader.signal);
    setTimeout(() => reader.abort(), 20);
    expect(await answer).toEqual({ failed: "no-answer", why: "stopped" });
    expect(sent).toHaveLength(1);
  });
});

describe("a reply that isn't a whole answer", () => {
  const replies: [string, object, string][] = [
    ["cut off", { stop_reason: "max_tokens" }, "max_tokens"],
    ["refused", { stop_reason: "refusal", stop_details: { explanation: SAID[0] } }, "refusal"],
    ["another model's", { model: "claude-haiku-4-5" }, "not whole"],
    ["ended in a way nobody knows yet", { stop_reason: `${MARK}` }, "not whole"],
    ["empty", { content: [] }, "not whole"],
  ];
  it.each(replies)("is thrown away: %s", async (_, over, why) => {
    const { read } = reading([() => json(200, whole(over))]);
    expect(await read(packed[NCT]!, SAID, open())).toEqual({ failed: "unreadable", why });
  });
});

describe("what the whole function prints with the real reader", () => {
  const answered = () => {
    const rules = rulesOf(packed[NCT]!).map((rule, index) => ({ rule, sentences: index === 0 ? [2] : [] }));
    return json(200, whole({ content: [{ type: "text", text: JSON.stringify({ rules }) }] }));
  };
  const paths: [string, Reply, number, RegExp][] = [
    ["an answer", answered, 200, /^beside: answered, \d+ rules, 10 tokens in, 5 out, \d+ ms$/],
    ["an answer with rules missing", () => json(200, whole()), 502, /^beside: unreadable, \d+ ms$/],
    [
      "an error that repeats what was sent",
      () => refusal(400, "invalid_request_error", `${NCT}: ${SAID.join(" ")}`),
      504,
      /^beside: no-answer, status 400, \d+ ms$/,
    ],
    [
      "the month's maximum",
      () => refusal(400, "invalid_request_error", workspaceMet),
      503,
      /^beside: month, \d+ ms$/,
    ],
    [
      "a key that was turned off",
      () => refusal(401, "authentication_error", SAID.join(" ")),
      503,
      /^beside: off, status 401, \d+ ms$/,
    ],
    [
      "a reply that is no JSON",
      () => new Response(SAID.join(" "), { headers: { "content-type": "application/json" } }),
      504,
      /^beside: no-answer, [a-z0-9 ]+, \d+ ms$/,
    ],
    [
      "a refusal",
      () => json(200, whole({ stop_reason: "refusal", content: [{ type: "text", text: SAID[0] }] })),
      502,
      /^beside: unreadable, refusal, \d+ ms$/,
    ],
  ];
  it.each(paths)("holds nothing of the reader's: %s", async (_, reply, status, line) => {
    // The loudest the SDK can be asked to be.
    vi.stubEnv("ANTHROPIC_LOG", "debug");
    const printed: string[] = [];
    const said: string[] = [];
    const spies = (["log", "info", "warn", "error", "debug"] as const).map((name) =>
      vi.spyOn(console, name).mockImplementation((...parts: unknown[]) => void said.push(parts.join(" "))),
    );
    const { read } = reading([reply]);
    const run = serve({
      reader: read,
      packed: () => packed,
      counts: madeUpCounts(),
      limits: LIMITS,
      secret: "a secret",
      now: () => new Date("2027-01-20T17:00:00Z"),
      print: (text) => printed.push(text),
    });
    const answer = await run(
      new Request("https://nightingale.example/api/beside/", {
        method: "POST",
        headers: {
          host: "nightingale.example",
          origin: "https://nightingale.example",
          "content-type": "application/json",
        },
        body: JSON.stringify({
          version: 1,
          nct: NCT,
          sum: packed[NCT]!.sum,
          sentences: SAID,
          consent: true,
        }),
      }),
    );
    for (const spy of spies) spy.mockRestore();
    expect(answer.status).toBe(status);
    expect(printed).toEqual([expect.stringMatching(line)]);
    expect(said).toEqual([]);
    expect((await answer.text()) + printed.join()).not.toMatch(/Zebrafinch|seizure|NCT\d|made-up key/);
  });
});

describe("the switch", () => {
  const reader = (env: Record<string, string>) => settingsFrom(env, () => prompt).reader;
  it("asks the model only when it says live and there is a key", () => {
    expect(reader({ SITUATION: "live", ANTHROPIC_API_KEY: KEY, VERCEL_ENV: "production" })).not.toBeNull();
    expect(reader({ SITUATION: "live", VERCEL_ENV: "production" })).toBeNull();
    expect(reader({ SITUATION: "live", ANTHROPIC_API_KEY: "" })).toBeNull();
    expect(reader({ ANTHROPIC_API_KEY: KEY, VERCEL_ENV: "production" })).toBeNull();
    expect(reader({ SITUATION: "off", ANTHROPIC_API_KEY: KEY })).toBeNull();
  });
});
