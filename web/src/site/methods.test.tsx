// The methods page (Phase 6 Part B IMPLEMENTATION doc sections 6 and 8), as finished HTML and against the records themselves.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { copy, entriesOf } from "../copy";
import { formatDollars, formatPercent } from "../format";
import { LOCKED_ON, fact } from "./facts";
import { LEFT_OUT, MODEL, RUNS, SYSTEM, USER, exactly, leftOutOf, loadRecord } from "./read/record";
import { loadResults } from "./read/results";
import { renderSite } from "./render";
import { METHODS, RESULTS } from "./routes";
import { longDate } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const read = (file: string) => readFileSync(join(ROOT, file), "utf8");
const pages = new Map(
  renderSite({
    root: ROOT,
    build: { commit: "0".repeat(40), dirty: false },
    assets: {
      stylesheet: "/s.css",
      printStylesheet: "/p.css",
      script: "/m.js",
      pageScript: "/p.js",
      finderScript: "/f.js",
      situationScript: "/situation.js",
      searchScript: "/search.js",
      fonts: [],
    },
  }).map(({ path, html }) => [path, new DOMParser().parseFromString(html, "text/html")]),
);
const page = pages.get(METHODS)!.querySelector("main")!;
const results = loadResults(ROOT);
const record = loadRecord(ROOT, results);
const text = (element: Element | null | undefined) =>
  (element?.textContent ?? "").replace(/\s+/g, " ").trim();
const words = entriesOf(copy, "methods").filter(({ voice }) => voice === "own");
const says = (id: string) => [...page.querySelectorAll(`[data-says~="${id}"]`)].map(text).join(" ");
const rowsOf = (table: string) =>
  [...page.querySelectorAll(`table[aria-labelledby="${table}"] tbody tr`)].map((row) =>
    [...row.querySelectorAll("th, td")].map(text),
  );

describe("the words of the methods page", () => {
  // Names, and nothing else, may hold a digit. Everything else is a slot, so no number can drift from its file.
  const NAMES = /GPT-4|Gemini 4 Carbon|Qwen3\.5-(?:4B|27B)|TREC 2021|SHA-256|UTF-8|Apache License 2\.0/g;

  it("hold no number that was typed in", () => {
    for (const { key, text: one } of words)
      expect(one.replace(NAMES, "").replace(/\{\w+\}/g, ""), key).not.toMatch(/\d/);
  });

  it("are all on the page, or the page would not need them", () => {
    const source = read("web/src/site/pages/MethodsPage.tsx");
    const made = /^(?:out|log|line|limit|check|list|where|name)-|^(?:title|description)$/;
    for (const { key } of words) expect(source.includes(`"${key}"`) || made.test(key), key).toBe(true);
  });

  it("never say who won, or that two are the same", () => {
    for (const { key, text: one } of words)
      expect(one, key).not.toMatch(
        /\bbeats?\b|\bwinn?(?:s|er)?\b|\bbest model\b|\bas good as\b|\baccura(?:te|cy)\b/i,
      );
  });
});

describe("a request, as the page says to build it", () => {
  const block = (name: string) => page.querySelector(`pre[data-code="${name}"]`)!.textContent!;
  /** What `json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False)` writes, with each number as it was written. */
  const sorted = (value: unknown): unknown => {
    if (Array.isArray(value)) return value.map(sorted);
    if (typeof value !== "object" || value === null || "rawJSON" in value) return value;
    return Object.fromEntries(
      Object.entries(value)
        .sort(([a], [b]) => (a < b ? -1 : 1))
        .map(([key, one]) => [key, sorted(one)]),
    );
  };

  it.each(RUNS.filter(([, what]) => what !== "probe"))(
    "gives the saved request, with its saved checksum: %s",
    (run, what) => {
      const folder = `benchmark/runs/official/${run}`;
      const requests = readdirSync(join(ROOT, folder)).filter((name) => name.endsWith(".request.json"));
      const local = what === "open-base" || what === "open-fine-tuned" || what === "teacher";
      expect(requests).toHaveLength(fact("calls"));
      for (const name of [requests[0]!, requests.at(-1)!]) {
        const saved = JSON.parse(read(`${folder}/${name}`)) as {
          body: { system?: string; messages: { role: string; content: string }[] };
          body_sha256: string;
        };
        const user = saved.body.messages.find(({ role }) => role === "user")!.content;
        const system =
          saved.body.system ?? saved.body.messages.find(({ role }) => role === "system")!.content;
        const model = record.settings[what as "teacher"].model;
        // The model's name is taken from the page's own table, as a reader would.
        expect(rowsOf("setups").map((cells) => cells[1])).toContain(model);
        const filled = block(local ? "local" : "claude")
          .replace(JSON.stringify(MODEL), () => JSON.stringify(model))
          .replace(JSON.stringify(SYSTEM), () => JSON.stringify(system))
          .replace(JSON.stringify(USER), () => JSON.stringify(user));
        const body = JSON.stringify(sorted(exactly(filled)));
        expect(createHash("sha256").update(body, "utf8").digest("hex"), name).toBe(saved.body_sha256);
      }
    },
  );

  it("is laid out as the frozen builder lays it out", () => {
    const builder = read("src/nightingale_coxcomb/instrument/request_builder.py");
    const shown = block("trial");
    for (const name of ["brief_title", "diseases_list", "drugs_list", "brief_summary"]) {
      expect(shown).toContain(name);
      expect(builder).toContain(`trial['${name}']`);
    }
    for (const label of ["Title: ", "Target diseases: ", "Interventions: ", "Summary: "]) {
      expect(shown).toContain(`"${label}"`);
      expect(builder).toContain(`f"${label}{`);
    }
    expect(builder).toContain("len(criterion) < 5");
    expect(text(page.querySelector(".steps"))).toContain("shorter than 5 characters");
  });
});

describe("the records", () => {
  it("name every official run, with a reply to every request", () => {
    const rows = rowsOf("runs");
    expect(rows).toHaveLength(RUNS.length);
    record.runs.forEach((run, index) => {
      expect(run.replies, run.id).toBe(run.requests);
      expect(run.requests, run.id).toBe(run.what === "probe" ? results.probe.probed : fact("calls"));
      expect(rows[index]!.slice(1)).toEqual([longDate(run.day), String(run.requests), String(run.replies)]);
    });
    // No run was sent before the lock.
    for (const { day, id } of record.runs) expect(day > LOCKED_ON, id).toBe(true);
  });

  it("give every judgment that was left out one reason", () => {
    const counts = LEFT_OUT.map((kind) => record.leftOut[kind]);
    expect(counts).toEqual([2, 33, 16, 5]);
    expect(counts.reduce((sum, one) => sum + one, 0)).toBe(fact("rows") - results.n);
    expect(() => leftOutOf(["because"])).toThrow("for a reason the page does not give");
  });

  it("count the children among the patients, and none of their descriptions mentions cancer", () => {
    const young = new Map<string, string>();
    for (const line of read("benchmark/testset/testset-v1.jsonl").trim().split("\n")) {
      const { patient_id: id, user } = JSON.parse(line) as { patient_id: string; user: string };
      const note = user.split("\n\nHere is the clinical trial")[0]!;
      const age = /(\d+)[ -]?(year|yo|month)/.exec(note)!;
      if (age !== null && (age[2] === "month" || Number(age[1]) < 18)) young.set(id, note);
    }
    expect(young.size).toBe(record.children.patients);
    expect(record.children).toEqual({ patients: 9, youngestMonths: 6, oldestYears: 15, judgments: 191 });
    for (const [id, note] of young)
      expect(note, id).not.toMatch(
        /cancer|tumou?r|leuka?emia|lymphoma|sarcoma|blastoma|malignan|oncolog|chemo/i,
      );
  });

  it("say which trials the training data shares with the test, and that it shares no patient", () => {
    expect(record.training.shared).toEqual({ requests: 6, trials: 4 });
    expect(says("M2a")).toContain(
      "No patient is in both sets. Four trials are, which the rules allowed: 6 of the 3,000",
    );
    expect(record.pieces).toBe(35);
  });

  it("are the lock's own, and the log's: as many entries on the page as in it", () => {
    expect(text(page)).toContain(record.lock.sha256.slice(0, 12));
    expect(read("docs/phases/evidence/phase-2.5/tag-record.md")).toContain(record.lock.sha256);
    const logged = read("benchmark/deviations-eval-v1.md").match(/^## \d+\. /gm)!;
    expect(page.querySelectorAll('[data-says="M8b"] ol li')).toHaveLength(logged.length);
    const archive = page.querySelector('a[href*="softwareheritage"]')!.getAttribute("href")!;
    expect(read("docs/phases/evidence/phase-2.5/tag-record.md")).toContain(archive.split("/").at(-1)!);
  });

  it("show every dollar spent, by line, under the limit, and name the two lines that grew", () => {
    const shown = rowsOf("money").map((cells) => Math.round(Number(cells[1]!.replace("$", "")) * 100));
    expect(shown).toHaveLength(record.spend.lines.size);
    expect(shown.reduce((sum, one) => sum + one, 0)).toBe(Math.round(record.spend.total * 100));
    expect(says("M11a")).toContain(formatDollars(record.spend.total));
    expect(record.spend.total).toBeLessThanOrEqual(fact("limit"));
    expect(record.spend.lines.get("6")!).toBeGreaterThan(fact("first-stories"));
    expect(record.spend.lines.get("8")!).toBeGreaterThan(fact("first-search"));
  });
});

// The sentences that compare are words, and the words are true only while the files say so.
describe("each sentence that says how things compare is still so", () => {
  it("about the smallest difference the test can see", () => {
    const [, second, third] = results.primaries;
    expect(second!.value).toBeLessThan(second!.detectable);
    expect(third!.value).toBeLessThan(third!.detectable);
    for (const one of results.primaries) expect(one.differ).toBeGreaterThan(results.differBefore);
  });

  it("about GPT-4's score after the review: about half a point up", () => {
    const before = 884 / 1013;
    expect(read("docs/planning/07-EVAL-SPEC.md")).toContain("against 884 of 1,013 = 0.873 on the first list");
    const rise = results.scored["gpt-4"].accuracy.value - before;
    expect(rise).toBeGreaterThan(0.004);
    expect(rise).toBeLessThan(0.006);
    expect(fact("review-removed-right") / fact("review-removed")).toBeLessThan(before);
  });

  it("about the commonest answers, the check of the memory and the teacher's rule", () => {
    expect(says("M1b")).toContain("in 0 of the 10");
    expect(results.teacherRule.holds).toBe(true);
    expect(says("M4e")).toContain("so the training went ahead");
  });

  it("about the outside review: nine findings, one of them turned down", () => {
    const rows = read("docs/phases/evidence/phase-2.5/review-resolutions.md").match(/^\| \d+ \| .*$/gm)!;
    expect(rows).toHaveLength(fact("findings"));
    expect(rows.filter((row) => row.includes("**Rejected as a fix"))).toHaveLength(1);
  });

  it("about what a saved reply says of new files", () => {
    for (const [run, what] of RUNS.filter(([, one]) => one.startsWith("claude-"))) {
      const folder = `benchmark/runs/official/${run}`;
      const replies = readdirSync(join(ROOT, folder)).filter((name) => name.endsWith(".reply.json"));
      for (const name of replies) expect(read(`${folder}/${name}`), what).toMatch(/"git_clean": ?false/);
    }
  });
});

describe("what the page must say", () => {
  it("has a place for each of its lines in the doc's section 10, and no place for a line that is not there", () => {
    const doc = read("docs/phases/phase-6-site-part-b-IMPLEMENTATION.md");
    const owed = [...doc.matchAll(/^\| (M\d+[a-e]?) \|/gm)]
      .map((match) => match[1]!)
      .filter((id) => /[a-e]$/.test(id));
    expect(owed.length).toBeGreaterThan(20);
    const said = [...page.querySelectorAll("[data-says]")].flatMap((one) =>
      one.getAttribute("data-says")!.split(" "),
    );
    expect([...new Set(said)].sort()).toEqual([...owed].sort());
  });

  it("gives each limit a way up to where it is explained, and every section a line in the list at the top", () => {
    const sections = [...page.querySelectorAll("h2")].map((one) => one.id);
    const listed = [...page.querySelectorAll(".contents a")].map((one) => one.getAttribute("href"));
    expect(listed).toEqual(sections.map((id) => `#${id}`));
    const limits = [...page.querySelectorAll("#limits ~ ul li")];
    expect(limits.length).toBeGreaterThan(10);
    for (const one of limits) {
      const to = sections.indexOf(one.querySelector("a")!.getAttribute("href")!.slice(1));
      expect(to, text(one)).toBeGreaterThanOrEqual(0);
      expect(to, text(one)).toBeLessThan(sections.indexOf("limits"));
    }
  });

  it("has a way to the results and a way from them", () => {
    expect(page.querySelector(`a[href="${RESULTS}"]`)).not.toBeNull();
    expect(pages.get(RESULTS)!.querySelector(`main a[href="${METHODS}"]`)).not.toBeNull();
  });

  it("shows a share with its count and its interval", () => {
    const shares = [...page.querySelectorAll("[data-share]")].map(text);
    expect(shares).toHaveLength(2);
    expect(shares[0]).toContain(formatPercent(results.floor.value));
    for (const one of shares) expect(one).toMatch(/\d+ of \d+.*95% interval \S+ to \S+/);
  });
});
