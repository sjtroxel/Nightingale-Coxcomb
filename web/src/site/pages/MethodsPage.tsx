/**
 * How the test was run (Phase 6 Part B IMPLEMENTATION doc section 6), in enough detail to run it again, and every limit of it,
 * each where it matters and then together. Every sentence is in copy.json, on the page `methods`, and every number is a slot
 * filled from a results file, a record (read/record.ts) or a sentence of a record (facts.json). `data-says` marks the blocks
 * that say what the doc's section 10 promises.
 *
 * The section on a request is meant to be enough by itself: a reader with NIH's files and no code of ours builds the same bytes.
 * So the field names, the two bodies and the trial's layout are shown as they are, as code, and not in words.
 */
import type { ReactNode } from "react";
import { REPOSITORY } from "../../build";
import { formatCount, formatDollars, formatLevel, formatPercent, formatPoints } from "../../format";
import { LOCKED_ON, fact } from "../facts";
import { Figures } from "../parts/Figures";
import { Filled } from "../parts/Filled";
import { Notice } from "../parts/Notice";
import { LEFT_OUT } from "../read/record";
import type { TestRecord } from "../read/record";
import { SETUPS } from "../read/results";
import type { Primary, Results, Share } from "../read/results";
import { RESULTS, SITE_METHODS } from "../routes";
import { inWords, longDate } from "../words";
import type { Say } from "../words";

const NIH = "1b3242cd50c153a9c324661d4a0bd94fc68a4226";
const LABELS = "1cfcafde94a1560a33b4addc1638664fe28fc059";
const inRepository = (path: string) => `${REPOSITORY}/tree/main/${path}`;
const release = (tag: string) => `${REPOSITORY}/releases/tag/${tag}`;

/** What a request is built from: NIH's two files at the versions that were used, and two things kept in the project. */
const FILES = [
  [
    "file-answers",
    `https://huggingface.co/datasets/ncbi/TrialGPT-Criterion-Annotations/blob/${LABELS}/data/train-00000-of-00001.parquet`,
  ],
  ["file-trials", `https://github.com/ncbi-nlp/TrialGPT/blob/${NIH}/dataset/sigir/retrieved_trials.json`],
  ["file-extract", inRepository("benchmark/testset/trials-from-trial-info-v1.json")],
  ["file-prompts", inRepository("benchmark/prompts/matching-v1")],
] as const;

/** One saved request, for a reader who wants to see what the steps come to. */
const EXAMPLE = "benchmark/runs/official/eval-v1-haiku/sigir-201410__NCT02097186__inc.request.json";

const ARCHIVE = "https://archive.softwareheritage.org/swh:1:snp:a8e0f151a650d9d74070ba8cc1fcc0232d15bd0a";

/** NIH's answers for each kind of rule, as its prompt names them. */
const ANSWERS = {
  inclusion: ["included", "not included", "not enough information", "not applicable"],
  exclusion: ["excluded", "not excluded", "not enough information", "not applicable"],
} as const;

/** A trial as a request shows it, one piece a line. The names outside the quotation marks are fields of NIH's file. */
const TRIAL = [
  `"Title: " + brief_title + "\\n"`,
  `"Target diseases: " + diseases_list, joined with ", " + "\\n"`,
  `"Interventions: " + drugs_list, joined with ", " + "\\n"`,
  `"Summary: " + brief_summary + "\\n"`,
  `"Inclusion criteria:\\n "`,
  `for each rule: its number + ". " + the rule + "\\n"`,
  `"\\n"`,
].join("\n");

const CHECKS = ["testset", "requests", "results", "lock"] as const;
const LOGGED = [1, 2, 3, 4, 5, 6, 7, 8, 9] as const;
/** The budget lines that money was spent on. Line 3 was never charged, and line 10 is for after the launch. */
const SPENT_ON = ["0", "1", "2", "4", "5", "6", "7", "8", "9"] as const;

/** Each limit, and the section that explains it. */
const LIMITS = [
  ["children", "test"],
  ["saw", "first"],
  ["seen", "first"],
  ["short", "test"],
  ["audit", "test"],
  ["shared", "test"],
  ["reasons", "test"],
  ["claude", "test"],
  ["out", "counted"],
  ["thinking", "setups"],
  ["copy", "setups"],
  ["training", "setups"],
  ["strict", "scoring"],
  ["wide", "intervals"],
  ["runs", "runs"],
  ["models", "runs"],
] as const;
const SECTIONS = [
  "first",
  "test",
  "counted",
  "setups",
  "request",
  "scoring",
  "intervals",
  "fixed",
  "runs",
  "check",
  "money",
  "limits",
  "sources",
] as const;

const CARD = /^(NVIDIA GeForce RTX \d+)\b.*\bOllama (\d+\.\d+\.\d+)\b/;
const REPLIES = 2100;

const shareSlots = ({ count, of, value, interval }: Share) => ({
  count: formatCount(count),
  of: formatCount(of),
  share: formatPercent(value),
  level: formatLevel(interval.level),
  low: formatPercent(interval.low),
  high: formatPercent(interval.high),
});
const counted = (name: Parameters<typeof fact>[0]) => formatCount(fact(name));
/** To the nearest whole percent, for a sentence that says "about" or needs no more. */
const whole = (share: number) => `${Math.round(share * 100)}%`;

interface MethodsPageProps {
  say: Say;
  /** The words of this page. */
  tell: Say;
  /** The same, with their slots left in, where a slot holds more than text. */
  unfilled: Say;
  /** The results page's words, for the setups' names and the link that both pages have. */
  named: Say;
  results: Results;
  record: TestRecord;
}

export function MethodsPage({ say, tell, unfilled, named, results, record }: MethodsPageProps) {
  const { n, patients, scored, tokens, floor, teacherRule } = results;
  const { children, settings, training, leftOut, spend } = record;
  const [p1, p2, p3] = results.primaries as [Primary, Primary, Primary];
  const nameOf = (id: string) => named(`name-${id}`);
  const thought = (id: "claude-opus-5-5" | "claude-sonnet-5-5" | "claude-haiku-5-5") =>
    formatCount(Math.round(tokens[id].thinking!.mean));
  const laptop = scored["open-base"].time;
  const found = laptop?.kind === "local" ? CARD.exec(laptop.device) : null;
  const sent = record.runs.reduce((sum, run) => sum + (run.what === "probe" ? 0 : run.requests), 0);
  if (found === null || sent !== REPLIES)
    throw new Error("MethodsPage: the laptop or a run is not as it was");

  const Words = ({ name, says, slots }: { name: string; says?: string; slots?: Record<string, string> }) => (
    <p className="measure" data-says={says}>
      {tell(name, slots)}
    </p>
  );
  const Code = ({ name, slots }: { name: string; slots: Record<string, ReactNode> }) => (
    <Filled text={unfilled(name)} slots={slots} />
  );
  const code = (text: string) => <code>{text}</code>;
  const Links = ({ of }: { of: readonly (readonly [string, string])[] }) => (
    <ul className="ways">
      {of.map(([key, href]) => (
        <li key={key}>
          <a className="big-link" href={href}>
            {tell(key)}
          </a>
        </li>
      ))}
    </ul>
  );
  const Section = ({ id, children: inside }: { id: (typeof SECTIONS)[number]; children: ReactNode }) => (
    <section aria-labelledby={id}>
      <h2 id={id}>{tell(id)}</h2>
      {inside}
    </section>
  );

  const haikuRuns = new Map(
    record.runs.filter(({ what }) => what === "claude-haiku-5-5").map(({ id }, index) => [id, index + 1]),
  );
  const nameOfRun = ({ id, what }: TestRecord["runs"][number]) => {
    const again = haikuRuns.get(id) ?? 1;
    const name = what === "probe" || what === "teacher" ? tell(`name-${what}`) : nameOf(what);
    return again === 1 ? name : tell("name-again", { name, number: String(again) });
  };

  return (
    <>
      <h1>{tell("title")}</h1>
      <p className="opening">{tell("opening")}</p>
      <Words
        name="childhood"
        says="M2d"
        slots={{ children: inWords(children.patients, true), patients: formatCount(patients) }}
      />
      <p className="measure">
        {tell("back")} <a href={SITE_METHODS}>{named("back-made")}</a>
      </p>
      <p className="measure">
        <a className="big-link" href={RESULTS}>
          {tell("back-results")}
        </a>
      </p>
      <Notice say={say} />
      <nav className="contents" aria-label={say("on-this-page")}>
        <ol>
          {SECTIONS.map((id) => (
            <li key={id}>
              <a href={`#${id}`}>{tell(id)}</a>
            </li>
          ))}
        </ol>
      </nav>

      <Section id="first">
        <section aria-labelledby="saw" data-says="M1a">
          <h3 id="saw">{tell("saw")}</h3>
          <Words name="saw-key" />
          <Words name="saw-five" />
        </section>
        <section aria-labelledby="seen" data-says="M1b">
          <h3 id="seen">{tell("seen")}</h3>
          <Words
            name="seen-check"
            slots={{
              patients: String(fact("seen-patients")),
              answers: String(fact("seen-answers")),
              probed: formatCount(results.probe.probed),
              repeats: formatCount(results.probe.matched),
              run: counted("probe-words"),
            }}
          />
          <Words name="seen-little" />
        </section>
      </Section>

      <Section id="test">
        <Words
          name="test-what"
          slots={{ patients: formatCount(patients), pairs: counted("pairs"), rows: counted("rows") }}
        />
        <Words
          name="test-patients"
          slots={{
            shortest: counted("sentences-fewest"),
            longest: counted("sentences-most"),
            children: inWords(children.patients, true),
            patients: formatCount(patients),
            months: formatCount(children.youngestMonths),
            years: formatCount(children.oldestYears),
            judgments: formatCount(children.judgments),
            n: formatCount(n),
          }}
        />
        <Words name="test-answers" />
        <ul className="answers">
          {(["inclusion", "exclusion"] as const).map((list) => (
            <li key={list}>
              {tell(`list-${list}`)}{" "}
              {ANSWERS[list].map((answer, index) => (
                <span key={answer}>
                  {index > 0 && ", "}
                  <q>{answer}</q>
                </span>
              ))}
            </li>
          ))}
        </ul>
        <p className="measure" data-share="">
          {tell("test-floor", shareSlots(floor))}
        </p>
        <Words
          name="test-split"
          says="M2a"
          slots={{
            trec: counted("trec-patients"),
            shared: formatCount(training.shared.requests),
            calls: formatCount(training.calls),
          }}
        />
        <Words name="test-reasons" says="M2b" />
        <Words name="test-arm" />
        <Words name="test-built" says="M2c" />
      </Section>

      <Section id="counted">
        <div data-says="M3a">
          <Words
            name="counted-what"
            slots={{
              rows: counted("rows"),
              n: formatCount(n),
              out: formatCount(results.excluded.length),
            }}
          />
          <ul className="measure">
            {LEFT_OUT.map((kind) => (
              <li key={kind}>{tell(`out-${kind}`, { count: formatCount(leftOut[kind]) })}</li>
            ))}
          </ul>
          <Words
            name="counted-easier"
            slots={{ right: counted("review-removed-right"), removed: counted("review-removed") }}
          />
        </div>
        <Words name="counted-who" says="M3b" slots={{ overruled: counted("overruled") }} />
        <Words
          name="counted-units"
          says="M3c"
          slots={{
            units: counted("finer-units"),
            scored: formatCount(record.pieces),
            dropped: formatCount(fact("finer-units") - record.pieces),
          }}
        />
        <Words name="counted-notes" says="M3d" slots={{ same: counted("notes-same") }} />
      </Section>

      <Section id="setups">
        <Words name="setups-line" />
        <div data-says="M4a">
          <Figures
            labelledBy="setups"
            columns={[
              tell("col-setup"),
              tell("col-model"),
              tell("col-where"),
              tell("col-thinking"),
              tell("col-cap"),
            ]}
            rows={([...SETUPS, "teacher"] as const).map((id) => {
              const { model, effort, cap } = settings[id];
              const where = effort !== null ? "claude" : id === "teacher" ? "rented" : "laptop";
              return {
                key: id,
                head: id === "teacher" ? tell("name-teacher") : nameOf(id),
                cells: [
                  model,
                  tell(`where-${where}`),
                  effort === null ? tell("thinking-off") : tell("thinking-on", { effort }),
                  formatCount(cap),
                ],
              };
            })}
          />
          <Words
            name="setups-claude"
            slots={{
              haiku: thought("claude-haiku-5-5"),
              opus: thought("claude-opus-5-5"),
              sonnet: thought("claude-sonnet-5-5"),
            }}
          />
        </div>
        <Words
          name="setups-free"
          says="M4b"
          slots={{
            with: counted("seconds-thinking"),
            without: formatCount(Math.round(fact("seconds-plain"))),
          }}
        />
        <Words
          name="setups-copy"
          says="M4c"
          slots={{
            bits: formatCount(Math.round(fact("bits"))),
            same: counted("copies-same"),
            both: counted("copies-both"),
          }}
        />
        <section aria-labelledby="train" data-says="M4d">
          <h3 id="train">{tell("train")}</h3>
          <Words
            name="train-how"
            slots={{
              calls: formatCount(training.calls),
              kept: formatCount(training.kept),
              unreadable: formatCount(training.unreadable),
              cut: formatCount(training.cutOff),
              gap: formatCount(training.gap),
            }}
          />
          <Words
            name="train-once"
            slots={{
              epochs: inWords(training.epochs),
              held: formatCount(training.held),
              patients: counted("held-patients"),
              chosen: inWords(training.chosen),
            }}
          />
          <Words name="train-claude" />
          <p className="measure" data-share="" data-says="M4e">
            {tell("train-rule", {
              level: formatLevel(teacherRule.interval.level),
              countA: formatCount(teacherRule.countA),
              countB: formatCount(teacherRule.countB),
              of: formatCount(teacherRule.of),
              points: formatPoints(teacherRule.value),
              low: formatPoints(teacherRule.interval.low),
              high: formatPoints(teacherRule.interval.high),
            })}
          </p>
          <Links of={[["train-release", release("arm5-v1")]]} />
        </section>
      </Section>

      <Section id="request">
        <Words name="request-what" slots={{ calls: counted("calls"), rules: counted("rules-shown") }} />
        <Links of={FILES} />
        <ol className="steps">
          <li>
            <Code name="step-note" slots={{ note: code("note") }} />
          </li>
          <li>
            <Code
              name="step-trial"
              slots={{
                number: code("NCTID"),
                groups: code('"0", "1", "2"'),
                record: code("record"),
                calls: counted("calls"),
                own: counted("trial-own"),
                others: counted("trial-other"),
                extract: counted("trial-extract"),
              }}
            />
          </li>
          <li>
            <Code
              name="step-rules"
              slots={{
                inclusion: code("inclusion_criteria"),
                exclusion: code("exclusion_criteria"),
                wordsA: code("inclusion criteria"),
                wordsB: code("exclusion criteria"),
                least: "5",
              }}
            />
          </li>
          <li>
            <Code
              name="step-write"
              slots={{
                break: code("\\n"),
                headA: code("Inclusion criteria"),
                headB: code("Exclusion criteria"),
                empty: inWords(fact("empty-lists")),
              }}
            />
            <pre data-code="trial">{TRIAL}</pre>
          </li>
          <li>
            <Code
              name="step-messages"
              slots={{
                systemA: code("system-inclusion.txt"),
                systemB: code("system-exclusion.txt"),
                user: code("user.txt"),
                slotA: code("{patient}"),
                slotB: code("{trial}"),
              }}
            />
          </li>
          <li>
            {tell("step-body")}
            <h3>{tell("body-claude")}</h3>
            <pre data-code="claude">{record.bodies.claude}</pre>
            <h3>{tell("body-local")}</h3>
            <pre data-code="local">{record.bodies.local}</pre>
          </li>
          <li>
            <Code name="step-hash" slots={{ zero: code("0"), point: code("0.0") }} />
          </li>
        </ol>
        <Links of={[["request-example", inRepository(EXAMPLE)]]} />
      </Section>

      <Section id="scoring">
        <Words name="scoring-read" />
        <Words name="scoring-right" />
        <div data-says="M6a">
          <Words name="scoring-wrong" />
          <Words name="scoring-strict" />
          <Words name="scoring-once" />
        </div>
        <Words name="scoring-tables" />
        <Links of={[["scoring-data", inRepository("benchmark/results/eval-v1-arm5.json")]]} />
      </Section>

      <Section id="intervals">
        <div data-says="M7a">
          <Words
            name="intervals-how"
            slots={{
              fewest: counted("patient-fewest"),
              most: counted("patient-most"),
              patients: formatCount(patients),
              redraws: formatCount(results.redraws),
              level: formatLevel(floor.interval.level),
              seed: String(results.seed),
            }}
          />
          <Words
            name="intervals-few"
            slots={{ patients: formatCount(patients), wide: formatLevel(p1.interval.level) }}
          />
        </div>
        <Words
          name="compare-rule"
          says="M7c"
          slots={{ wide: formatLevel(p1.interval.level), alarm: `${fact("alarm")}%` }}
        />
        <Words
          name="compare-small"
          says="M7b"
          slots={{
            guess: formatPoints(results.detectableBefore),
            before: whole(results.differBefore),
            one: whole(p1.differ),
            two: whole(p2.differ),
            three: whole(p3.differ),
            oneSmall: formatPoints(p1.detectable),
            twoSmall: formatPoints(p2.detectable),
            threeSmall: formatPoints(p3.detectable),
            twoFound: formatPoints(p2.value),
            threeFound: formatPoints(p3.value),
            miss: whole(1 - results.power),
          }}
        />
      </Section>

      <Section id="fixed">
        <div data-says="M8a">
          <Words
            name="fixed-lock"
            slots={{
              day: longDate(LOCKED_ON),
              files: formatCount(record.lock.files),
              hash: record.lock.sha256.slice(0, 12),
            }}
          />
          <Links
            of={[
              ["fixed-tag", release("eval-v1")],
              ["fixed-archive", ARCHIVE],
              ["fixed-rules", `${REPOSITORY}/blob/eval-v1/docs/planning/07-EVAL-SPEC.md`],
            ]}
          />
          <Words name="fixed-review" slots={{ findings: inWords(fact("findings")) }} />
        </div>
        <div data-says="M8b">
          <Words name="fixed-after" slots={{ count: inWords(LOGGED.length) }} />
          <ol className="measure">
            {LOGGED.map((entry) => (
              <li key={entry}>{tell(`log-${entry}`, entry === 9 ? { gap: inWords(training.gap) } : {})}</li>
            ))}
          </ol>
          <Words name="fixed-effect" />
          <Links of={[["fixed-log", inRepository("benchmark/deviations-eval-v1.md")]]} />
        </div>
      </Section>

      <Section id="runs">
        <div data-says="M9a">
          <Words name="runs-line" />
          <Figures
            labelledBy="runs"
            columns={[tell("col-run"), tell("col-day"), tell("col-requests"), tell("col-replies")]}
            rows={record.runs.map((run) => ({
              key: run.id,
              head: nameOfRun(run),
              cells: [longDate(run.day), formatCount(run.requests), formatCount(run.replies)],
            }))}
          />
          <Words
            name="runs-other"
            slots={{
              trial: formatCount(record.development.trial),
              training: inWords(record.development.training),
            }}
          />
          <Words name="runs-haiku" />
          <p className="measure">
            <Code name="runs-clean" slots={{ field: code("git_clean"), value: code("false") }} />
          </p>
        </div>
        <Words name="runs-opus" says="M9b" slots={{ half: counted("opus-half") }} />
        <Words name="runs-models" />
      </Section>

      <Section id="check">
        <div data-says="M10a">
          <Words name="check-chain" />
          <ul className="chain">
            {CHECKS.map((one) => (
              <li key={one}>
                <code>{`make ${one}-check`}</code>{" "}
                {tell(
                  `check-${one}`,
                  one === "requests"
                    ? { requests: formatCount(sent), probe: formatCount(results.probe.probed) }
                    : one === "lock"
                      ? { files: formatCount(record.lock.files) }
                      : {},
                )}
              </li>
            ))}
          </ul>
          <Words name="check-steps" slots={{ requests: formatCount(sent) }} />
          <Words
            name="check-again"
            slots={{ agree: formatCount(results.haikuAllAgree.count), n: formatCount(n) }}
          />
        </div>
        <Words name="check-local" says="M10b" slots={{ device: found[1]!, version: found[2]! }} />
        <Links
          of={[
            ["check-replies", inRepository("benchmark/runs/official")],
            ["check-code", inRepository("src/nightingale_coxcomb/instrument")],
            ["check-script", inRepository("benchmark/export")],
            ["check-rebuild", inRepository("docs/phases/evidence/phase-6/requests-rebuilt/by_the_page.py")],
          ]}
        />
      </Section>

      <Section id="money">
        <div data-says="M11a">
          <Words
            name="money-line"
            slots={{
              limit: formatDollars(fact("limit")),
              day: longDate(spend.through),
              total: formatDollars(spend.total),
            }}
          />
          <Figures
            labelledBy="money"
            columns={[tell("col-what"), tell("col-spent")]}
            rows={SPENT_ON.map((line) => ({
              key: line,
              head: tell(`line-${line}`),
              cells: [formatDollars(spend.lines.get(line)!)],
            }))}
          />
          <Words
            name="money-over"
            slots={{
              stories: formatDollars(fact("first-stories")),
              search: formatDollars(fact("first-search")),
            }}
          />
          <Words name="money-not" />
        </div>
      </Section>

      <Section id="limits">
        <Words name="limits-line" />
        <ul className="measure">
          {LIMITS.map(([limit, section]) => (
            <li key={limit}>
              {tell(`limit-${limit}`)} <a href={`#${section}`}>{tell(section)}</a>
            </li>
          ))}
        </ul>
      </Section>

      <Section id="sources">
        <div data-says="M13a">
          <Words name="sources-paper" />
          <blockquote className="cited">
            <p>{tell("citation")}</p>
          </blockquote>
          <Words name="sources-patients" />
          <blockquote className="cited">
            {["cited-sigir-1", "cited-sigir-2", "cited-sigir-3", "cited-trec"].map((key) => (
              <p key={key}>{tell(key)}</p>
            ))}
          </blockquote>
          <Words name="sources-trials" />
          <Words name="sources-qwen" />
          <Words name="sources-none" />
          <Links of={[["sources-terms", inRepository("docs/DATA-LICENSES.md")]]} />
        </div>
      </Section>
    </>
  );
}
