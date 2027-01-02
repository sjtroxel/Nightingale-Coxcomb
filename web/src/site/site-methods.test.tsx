// The page on how this site's own words were made (Phase 6 Part B IMPLEMENTATION doc sections 7 and 8), as finished HTML, against the
// records themselves and not through the reader that the page uses (read/making.ts).
import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { copy, entriesOf } from "../copy";
import { LIMITS } from "../situation/limits";
import { fact } from "./facts";
import { names, namesGroup, readStudy } from "./finder/rules";
import { NCI_PAGES } from "./pages/SiteMethodsPage";
import { loadDemo } from "./read/demo";
import { loadFinder } from "./read/finder";
import { loadMaking } from "./read/making";
import { renderSite } from "./render";
import { ABOUT, FIND_LINK, METHODS, PRIVACY, RESULTS, SITE_METHODS, STORIES } from "./routes";
import { longDate } from "./words";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "../../..");
const read = (file: string) => readFileSync(join(ROOT, file), "utf8");
const json = <T,>(file: string) => JSON.parse(read(file)) as T;
const filesIn = (folder: string) => readdirSync(join(ROOT, folder)).filter((name) => name.endsWith(".json"));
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
const page = pages.get(SITE_METHODS)!.querySelector("main")!;
const text = (element: Element | null | undefined) =>
  (element?.textContent ?? "").replace(/\s+/g, " ").trim();
const says = (id: string) => [...page.querySelectorAll(`[data-says~="${id}"]`)].map(text).join(" ");
const rowsOf = (table: string) =>
  [...page.querySelectorAll(`table[aria-labelledby="${table}"] tbody tr`)].map((row) =>
    [...row.querySelectorAll("th, td")].map(text),
  );
const words = entriesOf(copy, "site-methods").filter(({ voice }) => voice === "own");
const commas = (n: number) => n.toLocaleString("en-US");

describe("the words of the page", () => {
  // Names, the two sides of an age that the site asks about, and the kind of interval that the splitter's file holds (Wilson's, 95%).
  const NAMES =
    /Claude (?:Opus 5\.6|Sonnet 5\.[56]|Haiku 5\.5)|GPT-6\.2 Sol|Gemini 4 Hydrogen|18 or older|under 18|95% interval/g;

  it("hold no number that was typed in", () => {
    for (const { key, text: one } of words)
      expect(one.replace(NAMES, "").replace(/\{\w+\}/g, ""), key).not.toMatch(/\d/);
  });

  it("are all on the page, or the page would not need them", () => {
    const source = read("web/src/site/pages/SiteMethodsPage.tsx");
    const made = /^(?:short|changed|row|end|rule|limit)-|^(?:title|description)$/;
    for (const { key } of words) expect(source.includes(`"${key}"`) || made.test(key), key).toBe(true);
    for (const { key, text: one } of words)
      if (made.test(key) && !one.includes("{") && key !== "description")
        expect(text(page), key).toContain(
          one.replaceAll("'", "\u2019").replace(/"([^"]*)"/g, "\u201c$1\u201d"),
        );
  });

  it("never call the site right, safe or good", () => {
    for (const { key, text: one } of words)
      expect(one, key).not.toMatch(
        /\baccura(?:te|cy)\b|\breliable\b|\btrustworthy\b|\bsafe(?:ly|ty)?\b|\bproven\b/i,
      );
  });
});

describe("what the page must say", () => {
  it("has a place for each of its lines in the doc's section 10, and no place for a line that is not there", () => {
    const doc = read("docs/phases/phase-6-site-part-b-IMPLEMENTATION.md");
    const owed = [...doc.matchAll(/^\| (S\d+[a-e]) \|/gm)].map((match) => match[1]!);
    expect(owed).toHaveLength(24);
    const said = [...page.querySelectorAll("[data-says]")].map((one) => one.getAttribute("data-says")!);
    expect([...new Set(said)].sort()).toEqual([...owed].sort());
  });

  it("gives every section a line in the list at the top", () => {
    const sections = [...page.querySelectorAll("h2")].map((one) => one.id).filter((id) => id !== "");
    const listed = [...page.querySelectorAll(".contents a")].map((one) => one.getAttribute("href"));
    expect(listed).toEqual(sections.map((id) => `#${id}`));
  });

  it("says first that nobody has checked it, before anything that was", () => {
    expect(page.querySelector(".contents a")!.getAttribute("href")).toBe("#short");
    expect(text(page.querySelector("#short ~ ul li"))).toContain(
      "No doctor, nurse or parent has checked this site.",
    );
    expect(says("S1c")).toContain("No doctor, nurse or parent has checked anything on this site.");
  });

  it("has a way to and from the pages beside it", () => {
    for (const path of [ABOUT, FIND_LINK, RESULTS, METHODS, PRIVACY])
      expect(page.querySelector(`a[href="${path}"]`), path).not.toBeNull();
    for (const path of [ABOUT, RESULTS, METHODS])
      expect(pages.get(path)!.querySelector(`main a[href="${SITE_METHODS}"]`), path).not.toBeNull();
  });
});

describe("the stories and the trials' text", () => {
  it("credit the institute's very pages that the facts were checked against", () => {
    const checked = read("demo/stories/source-check.md");
    for (const [, address] of NCI_PAGES) {
      expect(checked).toContain(address);
      expect(page.querySelector(`a[href="${address}"]`)).not.toBeNull();
    }
  });

  it("give the day of each copy, and ClinicalTrials.gov's processing was the same day", () => {
    for (const folder of ["demo/snapshot", "demo/finder/snapshot"]) {
      const [date] = readdirSync(join(ROOT, folder));
      const { dataTimestamp } = json<{ dataTimestamp: string }>(`${folder}/${date}/version.json`);
      expect(dataTimestamp.startsWith(date!)).toBe(true);
      expect(says("S3a")).toContain(longDate(date!));
    }
  });

  it("give the splitter's score with its count and its interval, and the kinds of the rest", () => {
    const { splitter } = json<{
      splitter: Record<
        "dev_half" | "test_half",
        { agreement: Record<string, number>; disagreements_by_kind: Record<string, number>; studies: number }
      > & { earlier_test_halves: Record<"v1" | "v2", { agreement: Record<string, number> }> };
    }>("demo/summary.json");
    const { agreement, disagreements_by_kind: kinds, studies } = splitter.test_half;
    const share = [...page.querySelectorAll("[data-share]")].map(text);
    expect(share).toHaveLength(1);
    expect(share[0]).toContain(
      `${studies} others. In the test, ${commas(agreement["count"]!)} of ${commas(agreement["of"]!)} paragraphs (97.2%)`,
    );
    expect(share[0]).toContain("95% interval is 96.3% to 98.0%");
    expect(says("S3c")).toContain(`Claude read the other ${agreement["of"]! - agreement["count"]!}.`);
    expect(says("S3c")).toContain(`In ${kinds["wrong_section"]} of them, all from one trial`);
    expect(kinds["wrong_section"]).toBe(fact("splitter-theirs"));
    expect(says("S3c")).toContain(`left the other ${kinds["unplaced"]} unsorted,`);
    // "With the same result": all three versions.
    for (const { agreement: one } of Object.values(splitter.earlier_test_halves))
      expect(one["count"]).toBe(agreement["count"]);
    expect(splitter.dev_half.agreement["share"]! * 100).toBeLessThan(fact("trigger"));
  });

  it("show the trial of the splitter's one mistake whole today", () => {
    expect(json<{ lines: unknown }>("demo/finder/trials/NCT03721068.json").lines).toBeNull();
  });

  it("count the trials that left the first draw, story by story", () => {
    const left = Object.fromEntries(
      STORIES.map(({ id }) => {
        const [first, now] = ["demo/first-draw/sample", "demo/sample"].map(
          (folder) => json<{ sampled: string[] }>(`${folder}/${id}.json`).sampled,
        );
        return [id, first!.filter((nct) => !now!.includes(nct)).length];
      }),
    );
    expect(left).toEqual({ all: 3, medullo: 0, osteo: 4, nb: 0 });
    expect(says("S3d")).toContain("Three of the eight trials beside Nora");
    expect(says("S3d")).toContain("Four of the eight beside Jess");
    expect(says("S3d")).toContain("failed the new check, seven of the 32,");
  });

  it("describe the changes that are made: no comment, backslash or code is left in a rule on a card", () => {
    for (const name of filesIn("demo/finder/trials"))
      for (const { text: shown } of json<{ lines: { text: string }[] | null }>(`demo/finder/trials/${name}`)
        .lines ?? [])
        expect(shown, name).not.toMatch(/<!--|\\[*.[\]<>-]|&(?:lt|gt|amp);/);
  });
});

describe("the plain words beside a story", () => {
  const records = filesIn("demo/records").map((name) =>
    json<{ lines: { role: string; explanation: { shown: boolean } | null }[] }>(`demo/records/${name}`),
  );

  it("are counted as the records have them", () => {
    const lines = records.flatMap((record) => record.lines);
    expect(records).toHaveLength(32);
    const quiet = lines.filter(({ role }) => ["introduction", "note", "none"].includes(role)).length;
    const byCode = lines.filter(({ role }) => ["against_list", "unclear"].includes(role)).length;
    expect(says("S4c")).toContain(
      `have ${commas(lines.length)} cards. We asked the AI to label ${lines.length - quiet - byCode} of them. Our code labeled ${byCode} more`,
    );
    expect(says("S4c")).toContain(`The other ${quiet} only introduce`);
    const shown = pages.size > 0 && [...pages].filter(([path]) => path.includes("/NCT"));
    const explained = (shown as [string, Document][]).reduce(
      (sum, [, doc]) => sum + doc.querySelectorAll(".means").length,
      0,
    );
    expect(says("S4b")).toContain(`that leaves ${explained} of the 888 on the site`);
  });

  it("have a target for reading level that was missed, and the page says so", () => {
    const { reading_level: level } = json<{
      reading_level: { smog_by_trial: { median: number; trials: Record<string, number> } };
    }>("demo/figures.json");
    const grades = Object.values(level.smog_by_trial.trials).sort((a, b) => a - b);
    expect(level.smog_by_trial.median).toBeGreaterThan(8);
    expect(says("S4a")).toContain("harder to read than we wanted");
    expect(says("S4a")).toContain(
      "s at grade 9.0. The easiest is 7.7, the hardest is 10.9, and three of the 32",
    );
    expect(grades.filter((grade) => grade <= 8)).toHaveLength(3);
  });

  it("had planted mistakes, and disputes, that add up over the two rounds", () => {
    expect(says("S4b")).toContain("we planted 12. GPT-6.2 Sol caught all of them");
    expect(says("S4b")).toContain("plus seven good explanations");
    expect(says("S4b")).toContain("there were 240 items");
    expect(says("S4b")).toContain("It agreed that 29 were seriously wrong");
  });
});

describe("the search and its plain words", () => {
  const trials = filesIn("demo/finder/trials").map((name) =>
    json<{ nct_id: string; lines: unknown[] | null }>(`demo/finder/trials/${name}`),
  );
  const told = filesIn("demo/finder/words").map((name) =>
    json<{ lines: { not_shown_because: string | null }[] }>(`demo/finder/words/${name}`),
  );

  it("count the trials, the whole ones and those with a box", () => {
    const whole = trials.filter(({ lines }) => lines === null).length;
    expect([trials.length, whole]).toEqual([622, 55]);
    expect(says("S5c")).toContain(`We show ${whole} of them whole`);
    expect(says("S5c")).toContain("489 name one of the cancers, and 133 name only a wider group");
    expect(says("S8a")).toContain(`On ${trials.length - whole} trial pages`);
    expect(says("S5b")).toContain(
      `The ${json<{ cancers: unknown[] }>("demo/finder/cancers.json").cancers.length} kinds of cancer`,
    );
  });

  it("say what became of each line, one end a line, as the words files have it", () => {
    const counts = new Map<string, number>();
    for (const { not_shown_because: why } of told.flatMap(({ lines }) => lines))
      counts.set(why ?? "shown", (counts.get(why ?? "shown") ?? 0) + 1);
    const shown = rowsOf("ends").map((cells) => Number(cells[1]!.replace(",", "")));
    expect([...shown].sort((a, b) => a - b)).toEqual([...counts.values()].sort((a, b) => a - b));
    expect(shown[0]).toBe(counts.get("shown"));
    const all = shown.reduce((sum, one) => sum + one, 0);
    expect(says("S6b")).toContain(`${told.length} of the 622 trials have plain words`);
    expect(says("S6b")).toContain(`Each of their ${commas(all)} lines`);
  });

  it("show the rehearsals' rows as their files have them, and every miss", () => {
    const tries = [1, 2, 5].map((n) =>
      json<{ met: boolean; bar: { found: string; met: boolean }[] }>(
        `demo/finder/rehearsals/rehearsal-${n}/result.json`,
      ),
    );
    const rows = rowsOf("rehearse");
    expect(rows).toHaveLength(9);
    tries.forEach(({ bar }, index) => {
      const cells = rows.map((row) => row[index + 2]!);
      bar.forEach(({ found, met }, row) => {
        expect(cells[row]).toContain(
          found
            .replace(/ for \d+ lines/, "")
            .replace("1047", "1,047")
            .replace("1002", "1,002"),
        );
        expect(cells[row]!.includes("(missed)")).toBe(!met);
      });
    });
    expect(tries.map(({ met }) => met)).toEqual([false, false, true]);
    expect(tries.map(({ bar }) => bar.filter(({ met }) => !met).length)).toEqual([4, 1, 0]);
    expect(rows.find(([head]) => head!.startsWith("Unclear lines"))![1]).toBe("all but one");
  });

  it("count the last look and the questions as their files do", () => {
    const { lines } = json<{ lines: { fault: string }[] }>("demo/finder/held-back.json");
    const of = (fault: string) => lines.filter((line) => line.fault === fault).length;
    expect([lines.length, of("backwards"), of("tone")]).toEqual([35, 16, 2]);
    expect(says("S6b")).toContain("35 lines were held back this way. In 16 of them,");
    expect(says("S6b")).toContain("Two more got past even this last check");
    const asks = json<{ instead: string; lines: { why: string }[] }>("demo/finder/asks-replaced.json");
    expect(says("S6b")).toContain(
      `replaced ${asks.lines.length} questions, because they assumed something serious`,
    );
    expect(says("S6b")).toContain(asks.instead);
    expect(asks.lines.some(({ why }) => why.includes("a stroke"))).toBe(true);
  });

  it("count the lines on new or returned cancer, and quote two of them", () => {
    const stage = json<{
      reasons: Record<string, string>;
      words: string[];
      trials: { kept: number[]; dropped: Record<string, string> }[];
    }>("demo/finder/stage.json");
    const kept = stage.trials.flatMap((trial) => trial.kept).length;
    const dropped = stage.trials.flatMap((trial) => Object.keys(trial.dropped)).length;
    expect(says("S7a")).toContain(
      `read all ${commas(kept + dropped)} lines that have one. It kept ${kept} and dropped ${dropped}`,
    );
    expect(says("S7a")).toContain(`one of ${Object.keys(stage.reasons).length} reasons`);
    expect(says("S7a")).toContain(
      "208 use one in a title, and 161 only in their rules. For 213 we found nothing. The other 40",
    );
    expect(208 + 161 + 40 + 213).toBe(trials.length);
    const [infection, missed] = [...page.querySelectorAll('[data-says="S7a"] q')].map(text);
    expect(infection).toMatch(/^No recurrence of fever .* infection/);
    expect(missed).toMatch(/^No prior chemotherapy/);
  });
});

describe("the box", () => {
  const { tries } = json<{
    tries: { rows: { row: string; bar: string; found: string; met: boolean }[] }[];
  }>("demo/situation/result.json");

  it("shows every row of both tries, with each miss", () => {
    const rows = rowsOf("own-test");
    expect(rows).toHaveLength(tries[1]!.rows.length);
    tries[1]!.rows.forEach((last, index) => {
      const first = tries[0]!.rows[index]!;
      expect(rows[index]!.slice(1)).toEqual([
        last.bar,
        first.met ? first.found : `${first.found} (missed)`,
        last.met ? last.found : `${last.found} (missed)`,
      ]);
    });
    expect(tries.map(({ rows: all }) => all.filter(({ met }) => !met).length)).toEqual([2, 1]);
  });

  it("tells what the missed row did, from the verdicts", () => {
    const { nothing, why } = json<{ nothing: Record<string, string>; why: Record<string, string> }>(
      "demo/situation/verdicts/measure-2.json",
    );
    const missed = Object.keys(nothing).filter((id) => nothing[id] === "missed");
    expect(says("S8b")).toContain(
      `We looked at ${Object.keys(nothing).length} of the times that it said that, and it was wrong ${missed.length} times. We had allowed 6.`,
    );
    // "In three of the 10": the first says that the scans showed no spread, and the other two point to it.
    expect(
      missed.filter((id) => /on spread to (?:the lung|the chest wall)|showed no spread/.test(why[id]!)),
    ).toHaveLength(3);
  });

  it("counts the situations by their files", () => {
    const of = (set: string) => json<{ cases: unknown[] }>(`demo/situation/cases/${set}.json`).cases.length;
    expect([of("development"), of("b"), of("reserve")]).toEqual([8, 16, 16]);
    expect(says("S8b")).toContain("Claude wrote 40 made-up situations");
    expect(says("S8b")).toContain("We used eight of them for practice.");
    expect(says("S8b")).toContain("Each time it read 16 situations");
    // The rows of both tries count their answers out of that number.
    expect(says("S8b")).toContain("which makes 48 readings");
    expect(tries.map(({ rows: [first] }) => first!.found)).toEqual(["0 of 48", "0 of 48"]);
  });

  it("gives the wait, and that six readings came later", () => {
    const times = json<Record<"first_run" | "second_run", { seconds: number; status: number }[]>>(
      "demo/situation/preview-times.json",
    );
    const answered = [...times.first_run, ...times.second_run].filter(({ status }) => status === 200);
    expect(answered).toHaveLength(20);
    expect(answered.filter(({ seconds }) => seconds <= 20)).toHaveLength(19);
    expect(Math.max(...answered.map(({ seconds }) => seconds)).toFixed(1)).toBe("28.5");
    expect(says("S8d")).toContain("six of the 20 had to be sent a second time");
    expect(says("S8d")).toContain("those six were misses, and the target was missed");
    expect(says("S8d")).toContain("the middle one took 8 seconds and the longest 28.5.");
  });

  it("gives the limits the function runs on, each with the page's own sentence", () => {
    const limits = [...page.querySelectorAll('[data-says="S8e"] li')].filter((one) => one.querySelector("q"));
    expect(limits).toHaveLength(5);
    expect(text(limits[0])).toMatch(/^\$3 a month for the whole site\..*opens again next month/);
    expect(text(limits[1])).toContain(`${LIMITS.day} answers a day`);
    expect(text(limits[2])).toContain(`${LIMITS.address} answers in ten minutes`);
    expect(text(limits[3])).toContain("3,000 characters");
    expect(text(limits[4])).toContain("38 seconds");
  });
});

describe("how quickly it goes out of date", () => {
  it("says why some of the trials read again have no page here", () => {
    const folder = "demo/finder/snapshot/2026-12-28";
    const all = filesIn(folder)
      .filter((name) => /^studies-\d+\.json$/.test(name))
      .flatMap((name) => json<{ studies: unknown[] }>(`${folder}/${name}`).studies.map(readStudy));
    const here = new Set(filesIn("demo/finder/trials").map((name) => name.replace(".json", "")));
    const { cancers, groups } = loadFinder(ROOT).cancers;
    const others = all.filter(({ nct }) => !here.has(nct));
    expect([all.length, others.length]).toEqual([fact("read-again"), 93]);
    for (const study of others)
      expect(
        study.places.length === 0 ||
          !(cancers.some((one) => names(study, one)) || groups.some((one) => namesGroup(study, one))),
        study.nct,
      ).toBe(true);
    expect(says("S10a")).toContain("the 622 with a page here, and 93 more");
  });
});

describe("the reader of the records", () => {
  it("refuses a repository without them", () => {
    const demo = loadDemo(
      ROOT,
      STORIES.map(({ id }) => id),
    );
    const finder = loadFinder(ROOT);
    expect(() => loadMaking(ROOT, demo, finder)).not.toThrow();
    expect(() => loadMaking(join(ROOT, "web"), demo, finder)).toThrow("cannot be read");
  });
});
