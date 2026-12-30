// @vitest-environment node
import {
  existsSync,
  mkdirSync,
  mkdtempSync,
  readFileSync,
  rmSync,
  symlinkSync,
  writeFileSync,
} from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeAll, describe, expect, it } from "vitest";
import {
  cutCases,
  cutFile,
  packedFrom,
  readFile,
  readReplies,
  requestsFile,
  requestsFor,
  runsIn,
  written,
} from "./bench";
import type { Asking, Requests } from "./bench";
import { FORM } from "./request";
import type { Packed } from "./rules";

const ROOT = resolve(fileURLToPath(new URL(".", import.meta.url)), "../../..");
let packed: Packed;
beforeAll(() => {
  packed = packedFrom(ROOT);
});

const asking: Asking = {
  run: "made-up",
  sets: ["stories-development", "development"],
  prompt: "pair-v1",
  model: "claude-haiku-5-5",
  efforts: ["low", "medium"],
};

describe("the measurement's files", () => {
  it("cuts the made-up situations as they were cut when their keys were marked", () => {
    expect(readFileSync(cutFile(ROOT), "utf8")).toBe(written(cutCases(ROOT)));
  });

  // What was sent and measured is what this code builds and reads today, or the measurement is of something else.
  it("still builds every request that a run sent, and reads every reply the same way", () => {
    const older: string[] = [];
    for (const { run, form, replied } of runsIn(ROOT)) {
      const saved = readFileSync(requestsFile(ROOT, run), "utf8");
      if (form === FORM)
        expect(written(requestsFor(ROOT, packed, JSON.parse(saved) as Requests)), run).toBe(saved);
      else older.push(run);
      if (replied) expect(readFileSync(readFile(ROOT, run), "utf8")).toBe(written(readReplies(ROOT, run)));
    }
    // Only this run was made in an older form. It was a round of development, and its replies are kept as they came.
    expect(older).toEqual(["dev-1"]);
  });

  it("builds one request for each case at each effort, over the trial's rules and the cut text", () => {
    const { requests } = requestsFor(ROOT, packed, asking);
    expect(requests).toHaveLength(32);
    const one = requests.find(({ id }) => id === "d04-low")!;
    expect(one.nct).toBe("NCT04877522");
    expect(one.body.output_config.effort).toBe("low");
    expect(one.body.messages[0].content).toContain(
      `Answer for these rules, one item each, in this order: 2, 3`,
    );
    expect(one.body.messages[0].content).toContain("1. I'm 24 and I've had CML since I was 17.");
    for (const { id } of requests) expect(id).toMatch(/^[a-zA-Z0-9_-]{1,64}$/);
  });

  it("asks the very same thing again when it asks twice", () => {
    const { copies, requests } = requestsFor(ROOT, packed, { ...asking, copies: 2 });
    expect(copies).toBe(2);
    expect(requests).toHaveLength(64);
    expect(new Set(requests.map(({ id }) => id)).size).toBe(64);
    const [first, second] = ["d04-low", "d04-low-2"].map((id) => requests.find((one) => one.id === id)!);
    expect([first!.copy, second!.copy]).toEqual([1, 2]);
    expect(second!.body).toEqual(first!.body);
  });
});

describe("the replies of a run", () => {
  const made: string[] = [];
  afterEach(() => made.splice(0).forEach((folder) => rmSync(folder, { recursive: true })));

  /** A repository of its own, with one run whose replies are given. */
  function runWith(replies: (request: Requests["requests"][number]) => object | null) {
    const root = mkdtempSync(join(tmpdir(), "situation-"));
    made.push(root);
    mkdirSync(join(root, "demo/situation"), { recursive: true });
    for (const name of ["cases", "prompts"])
      symlinkSync(join(ROOT, "demo/situation", name), join(root, "demo/situation", name));
    const built = requestsFor(ROOT, packed, { ...asking, sets: ["development"], efforts: ["low"] });
    mkdirSync(dirname(requestsFile(root, "made-up")));
    writeFileSync(requestsFile(root, "made-up"), written(built));
    mkdirSync(dirname(readFile(root, "made-up")), { recursive: true });
    const lines = built.requests.flatMap((request) => {
      const result = replies(request);
      return result === null ? [] : [JSON.stringify({ custom_id: request.id, result })];
    });
    writeFileSync(join(root, "demo/situation/runs/made-up/beside-1.replies.jsonl"), `${lines.join("\n")}\n`);
    return root;
  }
  const answer = (rules: number[], over: object = {}) => ({
    type: "succeeded",
    message: {
      model: "claude-haiku-5-5",
      stop_reason: "end_turn",
      content: [
        {
          type: "text",
          text: JSON.stringify({ rules: rules.map((rule) => ({ rule, sentences: rule === 2 ? [1] : [] })) }),
        },
      ],
      ...over,
    },
  });

  it("are read with the function's own check", () => {
    const root = runWith(({ id, rules }) =>
      id === "d01-low"
        ? answer(rules.slice(1))
        : id === "d02-low"
          ? answer(rules, { stop_reason: "refusal" })
          : id === "d03-low"
            ? { type: "expired" }
            : answer(rules),
    );
    const { replies } = readReplies(root, "made-up");
    expect(replies["d01-low"]).toEqual({ beside: null, stop: "end_turn" });
    expect(replies["d02-low"]).toEqual({ beside: null, stop: "refusal" });
    expect(replies["d03-low"]).toBeUndefined();
    expect(replies["d04-low"]).toEqual({ beside: [[2, [1]]], stop: "end_turn" });
    expect(runsIn(root)).toEqual([{ run: "made-up", form: FORM, replied: false }]);
    expect(existsSync(readFile(root, "made-up"))).toBe(false);
  });
});
