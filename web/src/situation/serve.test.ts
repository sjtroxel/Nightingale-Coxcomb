// @vitest-environment node
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { beforeAll, describe, expect, it } from "vitest";
import { loadFinder } from "../site/read/finder";
import { sumOf } from "../site/finder/text";
import { readAnswer } from "./contract";
import { LIMITS } from "./limits";
import { madeUpReader } from "./reader";
import type { Reader } from "./reader";
import { pack, rulesOf } from "./rules";
import type { Packed } from "./rules";
import { serve } from "./serve";
import type { Parts } from "./serve";
import { settingsFrom } from "./settings";
import { madeUpCounts } from "./testing";

const NCT = "NCT05645718";
const HOST = "nightingale.example";
const MARK = "Zebrafinch";
const ADDRESS = "203.0.113.7";

let packed: Packed;
let finder: ReturnType<typeof loadFinder>;
beforeAll(() => {
  finder = loadFinder(resolve(fileURLToPath(new URL(".", import.meta.url)), "../../.."));
  packed = pack(finder.trials);
});

/** The function on made-up parts, with everything it printed and every question the reader was asked. */
function made(over: Partial<Parts> = {}, answer: Reader = madeUpReader) {
  const printed: string[] = [];
  const asked: string[] = [];
  const counts = madeUpCounts();
  const reader: Reader = (trial, sentences, signal) => {
    asked.push(trial.title);
    return answer(trial, sentences, signal);
  };
  const run = serve({
    reader,
    packed: () => packed,
    counts,
    limits: LIMITS,
    secret: "a secret",
    now: () => new Date("2027-01-20T17:00:00Z"),
    print: (line) => printed.push(line),
    ...over,
  });
  return { run, printed, asked, counts };
}

const good = () => ({
  version: 1,
  nct: NCT,
  sum: packed[NCT]!.sum,
  sentences: [`${MARK} is seven.`, "He had one seizure during treatment."],
  consent: true,
});
function post(body: unknown, headers: Record<string, string> = {}, method = "POST") {
  return new Request(`https://${HOST}/api/beside/`, {
    method,
    headers: {
      host: HOST,
      origin: `https://${HOST}`,
      "content-type": "application/json",
      "x-forwarded-for": ADDRESS,
      ...headers,
    },
    body: typeof body === "string" ? body : JSON.stringify(body),
  });
}

describe("the pack of rules", () => {
  it("holds the 567 trials on two lists, each with every rule its page has a card for", () => {
    const listed = finder.trials.filter(({ rules }) => rules !== null);
    expect(Object.keys(packed)).toEqual(listed.map(({ study }) => study.nct));
    expect(listed).toHaveLength(567);
    for (const { study, criteria, rules } of listed) {
      const trial = packed[study.nct]!;
      expect(trial.sum).toBe(sumOf(criteria));
      expect(rulesOf(trial)).toEqual(
        rules!.lines.filter(({ role }) => role !== "none").map(({ position }) => position),
      );
      const places = trial.lines.map(({ position }) => position);
      expect(places).toEqual([...new Set(places)].sort((a, b) => a - b));
      for (const line of rules!.lines)
        expect(trial.lines.find(({ position }) => position === line.position)?.text).toBe(line.text);
      // Every heading a rule stands under, and every one that no rule names.
      const said = [...rules!.lines.flatMap(({ headings }) => headings), ...rules!.loose];
      for (const { position, text } of said)
        expect(trial.lines.find((line) => line.position === position)).toMatchObject({ text, rule: false });
    }
  });
});

describe("an answer", () => {
  it("is numbers, and is never stored", async () => {
    const { run, asked } = made();
    const reply = await run(post(good()));
    expect(reply.status).toBe(200);
    expect(reply.headers.get("cache-control")).toBe("no-store");
    const text = await reply.text();
    expect(text).toMatch(/^\{"version":1,"beside":[[\],\d]*\}$/);
    expect(readAnswer(JSON.parse(text), new Set(rulesOf(packed[NCT]!)), 2)).toHaveProperty("beside");
    expect(asked).toHaveLength(1);
  });

  it("is thrown away whole when the model says anything else", async () => {
    const said = `He may not qualify, because of ${MARK}.`;
    const { run, printed } = made({}, async () => ({ text: said }));
    const reply = await run(post(good()));
    expect(reply.status).toBe(502);
    expect(await reply.text()).toBe('{"version":1,"reason":"unreadable"}');
    expect(printed.join()).not.toMatch(/qualify|Zebrafinch/);
  });
});

describe("what is refused before the model is asked", () => {
  const refusals: [string, () => Request, number, string][] = [
    ["another site's page", () => post(good(), { origin: "https://elsewhere.example" }), 400, "bad-request"],
    ["a page of another kind", () => post(good(), { "sec-fetch-site": "cross-site" }), 400, "bad-request"],
    ["no page at all", () => post(good(), { origin: "null" }), 400, "bad-request"],
    ["a form", () => post("a=1", { "content-type": "text/plain" }), 400, "bad-request"],
    ["no JSON", () => post("{"), 400, "bad-request"],
    [
      "a body too big",
      () => post({ ...good(), sentences: [`${MARK} ${"x".repeat(20_000)}`] }),
      400,
      "bad-request",
    ],
    ["61 sentences", () => post({ ...good(), sentences: Array(61).fill(MARK) }), 400, "bad-request"],
    ["3,001 characters", () => post({ ...good(), sentences: [MARK.padEnd(3001, "x")] }), 400, "bad-request"],
    ["no consent", () => post({ ...good(), consent: false }), 400, "bad-request"],
    ["a trial it doesn't know", () => post({ ...good(), nct: "NCT00000000" }), 400, "bad-request"],
    ["rules that have changed", () => post({ ...good(), sum: "5769-0" }), 409, "old-page"],
  ];
  it.each(refusals)("%s", async (_, request, status, reason) => {
    const { run, asked, printed, counts } = made();
    const reply = await run(request());
    expect(reply.status).toBe(status);
    expect(await reply.json()).toEqual({ version: 1, reason });
    expect(asked).toEqual([]);
    expect(counts.kept.size).toBe(0);
    expect(printed.join()).not.toMatch(/Zebrafinch|NCT|203/);
  });

  it("a trial whose rules are shown whole, which has no box", async () => {
    const whole = finder.trials.find(({ rules }) => rules === null)!;
    const { run } = made();
    const reply = await run(post({ ...good(), nct: whole.study.nct, sum: sumOf(whole.criteria) }));
    expect(reply.status).toBe(400);
  });

  it("another method", async () => {
    const { run, asked } = made();
    for (const method of ["PUT", "DELETE", "PATCH"])
      expect((await run(post(good(), {}, method))).status).toBe(405);
    expect(asked).toEqual([]);
  });
});

describe("the limits", () => {
  it("are told to the page, and the model is not asked past them", async () => {
    const { run, asked } = made({ limits: { day: 3, address: 2 } });
    const status = async () => (await run(post(good()))).status;
    expect([await status(), await status(), await status()]).toEqual([200, 200, 429]);
    expect((await run(post(good(), { "x-forwarded-for": "203.0.113.8" }))).status).toBe(200);
    const last = await run(post(good(), { "x-forwarded-for": "203.0.113.9" }));
    expect(await last.json()).toEqual({ version: 1, reason: "day" });
    expect(asked).toHaveLength(3);
    const opening = await run(new Request(`https://${HOST}/api/beside/`));
    expect(await opening.json()).toEqual({ version: 1, reason: "day" });
  });

  it.each(["month", "off"] as const)("close the box for an hour when Anthropic says: %s", async (reason) => {
    const { run, asked, counts } = made({}, async () => ({ failed: reason }));
    for (const request of [post(good()), post(good()), new Request(`https://${HOST}/api/beside/`)])
      expect(await (await run(request)).json()).toEqual({ version: 1, reason });
    expect(asked).toHaveLength(1);
    expect(counts.kept.get("situation-rest")!.ttl).toBe(3_600);
  });

  it("don't matter when it is switched off: it says so, and does nothing", async () => {
    const { run, counts } = made({ reader: null });
    expect(await (await run(post(good()))).json()).toEqual({ version: 1, reason: "off" });
    expect(await (await run(new Request(`https://${HOST}/api/beside/`))).json()).toEqual({
      version: 1,
      reason: "off",
    });
    expect(counts.kept.size).toBe(0);
  });
});

describe("the question whether it is open", () => {
  it("is answered without asking the model or counting", async () => {
    const { run, asked, counts } = made();
    const reply = await run(new Request(`https://${HOST}/api/beside/`));
    expect(await reply.json()).toEqual({ version: 1, open: true });
    expect(asked).toEqual([]);
    expect(counts.kept.size).toBe(0);
  });
});

describe("what it prints", () => {
  // A marked sentence goes down every path, and is looked for in all that was printed, kept or sent back.
  const paths: [string, Partial<Parts>, Reader][] = [
    ["an answer", {}, madeUpReader],
    ["an answer that can't be used", {}, async (_, sentences) => ({ text: sentences.join(" ") })],
    ["no answer", {}, async () => ({ failed: "no-answer" })],
    ["the month's maximum", {}, async () => ({ failed: "month" })],
    [
      "an error that repeats what was sent",
      {},
      async (trial, sentences) => {
        throw new Error(`400 from ${ADDRESS}: ${trial.title}: ${sentences.join(" ")}`);
      },
    ],
    [
      "a cache that fails",
      {
        counts: {
          get: async (key) => {
            throw new Error(`${key} ${ADDRESS} ${MARK}`);
          },
          set: async () => {},
        },
      },
      madeUpReader,
    ],
    [
      "rules that can't be read",
      {
        packed: () => {
          throw new Error(NCT);
        },
      },
      madeUpReader,
    ],
  ];
  it.each(paths)("holds nothing of the reader's: %s", async (_, over, answer) => {
    const { run, printed, counts } = made(over, answer);
    const said: string[] = [];
    const consoles = (["log", "info", "warn", "error", "debug"] as const).map((name) => {
      const was = console[name];
      console[name] = (...parts: unknown[]) => void said.push(parts.join(" "));
      return () => void (console[name] = was);
    });
    const reply = await run(post(good()));
    for (const restore of consoles) restore();
    const everything = [await reply.text(), ...printed, ...said, JSON.stringify([...counts.kept])].join("\n");
    expect(printed).toHaveLength(1);
    expect(printed[0]).toMatch(/^beside: [a-z0-9, -]+ ms$/);
    expect(said).toEqual([]);
    expect(everything).not.toMatch(/Zebrafinch|seizure|NCT\d|203\.0|Pedi/);
  });
});

describe("the host's settings", () => {
  const noPrompt = () => {
    throw new Error("the made-up reader needs no prompt");
  };
  const settings = (env: Record<string, string>) => settingsFrom(env, noPrompt);
  it("leave it off unless they say otherwise, and never made up for the public", () => {
    expect(settings({}).reader).toBeNull();
    expect(settings({ SITUATION: "yes" }).reader).toBeNull();
    expect(settings({ SITUATION: "made-up", VERCEL_ENV: "production" }).reader).toBeNull();
    expect(settings({ SITUATION: "made-up", VERCEL_ENV: "preview" }).reader).toBe(madeUpReader);
  });

  it("may lower the limits on a preview, never raise them, and never for the public", () => {
    const limits = (env: Record<string, string>) => settings(env).limits;
    expect(limits({ VERCEL_ENV: "preview", SITUATION_LIMITS: "3,2" })).toEqual({ day: 3, address: 2 });
    expect(limits({ VERCEL_ENV: "preview", SITUATION_LIMITS: "999,999" })).toEqual(LIMITS);
    expect(limits({ VERCEL_ENV: "preview", SITUATION_LIMITS: "many" })).toEqual(LIMITS);
    expect(limits({ VERCEL_ENV: "production", SITUATION_LIMITS: "3,2" })).toEqual(LIMITS);
  });
});
