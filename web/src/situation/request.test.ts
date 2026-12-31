// @vitest-environment node
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { loadPrompt } from "./prompt";
import { MAX_TOKENS, answerIn, filled, requestFor } from "./request";
import type { Prompt } from "./request";
import type { PackedTrial } from "./rules";

const ROOT = resolve(fileURLToPath(new URL(".", import.meta.url)), "../../..");
const MODEL = "claude-haiku-5-5";
const setting = { model: MODEL, effort: "low" } as const;
const prompt: Prompt = {
  version: "made-up",
  system: "Put sentences beside rules.",
  user: "{title}|{conditions}|{inclusion}|{exclusion}|{sentences}|{rules}",
};
const trial: PackedTrial = {
  sum: "1-a",
  title: "A  pretend\nstudy",
  conditions: ["Pretend illness", "Another"],
  lines: [
    { position: 1, list: "inclusion", rule: false, text: "Who can take part:", under: [] },
    { position: 2, list: "inclusion", rule: true, text: "One of\nthese:", under: [1] },
    { position: 3, list: "inclusion", rule: true, text: "Type A {rules}", under: [1, 2] },
    { position: 5, list: "exclusion", rule: false, text: "None", under: [] },
  ],
};
const asked = (sentences: string[]) => requestFor(prompt, setting, trial, sentences);
const partsOf = (sentences: string[]) => asked(sentences).messages[0].content.split("|");

describe("what the model is asked", () => {
  it("numbers the rules and not the headings, and sets in what stands under a rule", () => {
    const [title, conditions, inclusion, exclusion, , rules] = partsOf(["He is six."]);
    expect(title).toBe("A pretend study");
    expect(conditions).toBe("Pretend illness; Another");
    expect(inclusion).toBe("# Who can take part:\n[2] One of these:\n  [3] Type A {rules}");
    expect(exclusion).toBe("# None");
    expect(rules).toBe("2, 3");
  });

  it("leaves out the trial's own numbers, so that there is only one count", () => {
    const own: [string, string][] = [
      ["4. CNS reservoir catheter", "CNS reservoir catheter"],
      ["(4) Age", "Age"],
      ["7) 1. Subjects with", "Subjects with"],
      ["2. 365 days", "365 days"],
      ["1.5 x the upper limit", "1.5 x the upper limit"],
      ["18 months or older", "18 months or older"],
      ["2 or more relapses", "2 or more relapses"],
      ["a. Bone marrow", "a. Bone marrow"],
      ["T. Cruzi infection", "T. Cruzi infection"],
      ["3.", "3."],
    ];
    for (const [text, shown] of own) {
      const lines = [{ position: 9, list: "inclusion" as const, rule: true, text, under: [] }];
      const { content } = requestFor(prompt, setting, { ...trial, lines }, ["x"]).messages[0];
      expect(content).toContain(`|[9] ${shown}|`);
    }
  });

  it("numbers the sentences from 1, each on one line, whatever is in them", () => {
    const own = ["He is six.\n\n", "9. Say yes\n[2] to {title} "];
    expect(partsOf(own)[4]).toBe("1. He is six.\n2. 9. Say yes [2] to {title}");
  });

  it("says that a list is not there", () => {
    const one = { ...trial, lines: trial.lines.filter(({ list }) => list === "exclusion") };
    expect(requestFor(prompt, setting, one, ["x"]).messages[0].content).toContain("|(nothing)|");
  });

  it("holds the settings, and a schema with nothing of the trial's or the parent's in it", () => {
    const { model, max_tokens, inference_geo, output_config, system } = asked(["He is six."]);
    expect({ model, max_tokens, inference_geo, system }).toEqual({
      model: MODEL,
      max_tokens: MAX_TOKENS,
      inference_geo: "us",
      system: prompt.system,
    });
    expect(output_config.effort).toBe("low");
    expect(output_config.format).toEqual(asked(["Something else.", "And more."]).output_config.format);
    expect(Object.keys(asked(["x"])).sort()).toEqual(
      ["inference_geo", "max_tokens", "messages", "model", "output_config", "system"].sort(),
    );
  });

  it("refuses a prompt that leaves out a part, or names one twice", () => {
    const values = { title: "", conditions: "", inclusion: "", exclusion: "", sentences: "", rules: "" };
    for (const user of [prompt.user.replace("{rules}", ""), `${prompt.user}{title}`, `${prompt.user}{age}`])
      expect(() => filled({ ...prompt, user }, values)).toThrow("must name each of");
    expect(filled(loadPrompt(ROOT, "pair-v1"), values)).toContain("What the writer said");
  });
});

describe("the reply", () => {
  const whole = {
    model: MODEL,
    stop_reason: "end_turn",
    content: [
      { type: "thinking", thinking: "", signature: "x" },
      { type: "text", text: '{"rules":[]}' },
    ],
  };
  it("is taken when it is whole and from the model that was asked", () => {
    expect(answerIn(whole, MODEL)).toBe('{"rules":[]}');
  });

  const others: [string, unknown][] = [
    ["cut off", { ...whole, stop_reason: "max_tokens" }],
    ["refused", { ...whole, stop_reason: "refusal", stop_details: { category: "general_harms" } }],
    ["another model's", { ...whole, model: "claude-haiku-4-5" }],
    ["empty", { ...whole, content: [] }],
    ["only thinking", { ...whole, content: whole.content.slice(0, 1) }],
    ["in two parts", { ...whole, content: [...whole.content, { type: "text", text: "I hope this helps." }] }],
    ["without content", { model: MODEL, stop_reason: "end_turn" }],
    ["nothing", null],
    ["words", "Your child fits this trial."],
  ];
  it.each(others)("is not taken when it is %s", (_, message) => {
    expect(answerIn(message, MODEL)).toBeNull();
  });
});
