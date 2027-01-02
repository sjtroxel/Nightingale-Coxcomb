/**
 * How this site's own words were made and checked (Phase 6 Part B IMPLEMENTATION doc section 7): the stories, the trials' text, the
 * plain words, the search and the box for a reader's own situation. None of it is what the test measured, so it has a page of
 * its own (D2). Every sentence is in copy.json, on the page `site-methods`; every number is a slot, filled from the records
 * (read/making.ts), from a constant that the site itself runs on, or from a sentence of a record (facts.json). `data-says` marks
 * the blocks that say what the doc's section 10 promises.
 */
import type { ReactNode } from "react";
import { REPOSITORY } from "../../build";
import { formatCount, formatPercent } from "../../format";
import { MAX_CHARACTERS } from "../../situation/contract";
import { LIMITS } from "../../situation/limits";
import { DEADLINE_MS } from "../../situation/live";
import { fact } from "../facts";
import { Figures } from "../parts/Figures";
import { Filled } from "../parts/Filled";
import { Notice } from "../parts/Notice";
import { ENDS } from "../read/making";
import type { BarRow, Making } from "../read/making";
import type { Demo } from "../read/demo";
import type { Finder } from "../read/finder";
import type { TestRecord } from "../read/record";
import { ABOUT, FIND_LINK, HELP, METHODS, PRIVACY, RESULTS } from "../routes";
import { inWords, longDate } from "../words";
import type { Say } from "../words";

const inRepository = (path: string) => `${REPOSITORY}/tree/main/${path}`;

/** The National Cancer Institute's pages that the stories' fact sheets name. */
export const NCI_PAGES = [
  ["nci-all", "https://www.cancer.gov/types/leukemia/patient/child-all-treatment-pdq"],
  ["nci-medullo", "https://www.cancer.gov/types/brain/patient/child-cns-embryonal-treatment-pdq"],
  ["nci-osteo", "https://www.cancer.gov/types/bone/patient/osteosarcoma-treatment-pdq"],
  ["nci-nb", "https://www.cancer.gov/types/neuroblastoma/treatment"],
] as const;
const LINKING = "https://clinicaltrials.gov/about-site/linking";

const CHANGED = ["cut", "lists", "number", "above", "marks", "closed", "whole", "rest"] as const;
const SHORT = ["who", "use", "search", "box", "copies"] as const;
const SECTIONS = [
  "short",
  "nobody",
  "stories",
  "trials",
  "beside",
  "search",
  "words",
  "stage",
  "own",
  "readers",
  "wears",
  "see",
] as const;

const counted = (name: Parameters<typeof fact>[0]) => formatCount(fact(name));
/** To one decimal place, on whole tenths: a grade of 8.98 is "9.0", and a wait of 28.48758 seconds "28.5". */
const tenths = (value: number) => {
  const whole = Math.round(value * 10);
  return `${Math.floor(whole / 10)}.${whole % 10}`;
};
/** "17 of 1047", as a record has it, with the comma that the rest of the page's numbers have. */
const withCommas = (found: string) => found.replace(/\b\d{4,}\b/g, (digits) => formatCount(Number(digits)));
/** The bar that lets one line through, whatever the number of lines. */
const isAllButOne = (bar: string) => {
  const [, least, of] = /^(\d+) of (\d+)$/.exec(bar) ?? [];
  return least !== undefined && Number(least) + 1 === Number(of);
};

interface SiteMethodsPageProps {
  say: Say;
  /** The words of this page. */
  tell: Say;
  /** The same, with their slots left in, where a slot holds more than text. */
  unfilled: Say;
  demo: Demo;
  finder: Finder;
  making: Making;
  /** The patients of the test, for the one paragraph that says why its scores are not about this site. */
  patients: number;
  young: TestRecord["children"];
}

export function SiteMethodsPage({
  say,
  tell,
  unfilled,
  demo,
  finder,
  making,
  patients,
  young,
}: SiteMethodsPageProps) {
  const { beside, draw, search, rehearsals, stage, situation } = making;
  const { splitter, snapshot } = demo.summary;
  const [first, second, fifth] = rehearsals;
  const [before, last] = situation.tries;
  if (first?.number !== 1 || second?.number !== 2 || fifth?.number !== 5 || !fifth.met)
    throw new Error("SiteMethodsPage: the rehearsals are not the ones the page tells of");
  if (before === undefined || last === undefined)
    throw new Error("SiteMethodsPage: the box was not measured twice");
  const planted = fact("planted-first") + fact("planted-second");
  const allowed = /^at most (\d+) of/.exec(last.rows.find(({ key }) => key === "6")!.bar)![1]!;

  const missedIn = (rows: readonly BarRow[]) => rows.filter(({ met }) => !met).length;
  if (missedIn(fifth.rows) !== 0 || situation.twice.count * 4 >= situation.twice.of * 3)
    throw new Error("SiteMethodsPage: a sentence that compares is no longer so");

  const Words = ({ name, says, slots }: { name: string; says?: string; slots?: Record<string, string> }) => (
    <p className="measure" data-says={says}>
      {tell(name, slots)}
    </p>
  );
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
  const Section = ({ id, children }: { id: (typeof SECTIONS)[number]; children: ReactNode }) => (
    <section aria-labelledby={id}>
      <h2 id={id}>{tell(id)}</h2>
      {children}
    </section>
  );
  const Part = ({ id, says, children }: { id: string; says?: string; children: ReactNode }) => (
    <section aria-labelledby={id} data-says={says}>
      <h3 id={id}>{tell(id)}</h3>
      {children}
    </section>
  );
  const foundIn = (rows: readonly BarRow[], key: string) => {
    const { found, met } = rows.find((row) => row.key === key)!;
    return met ? withCommas(found) : tell("missed", { found: withCommas(found) });
  };

  return (
    <>
      <h1>{tell("title")}</h1>
      <p className="opening">{tell("opening")}</p>
      <p className="measure">
        <a className="big-link" href={ABOUT}>
          {tell("short-link")}
        </a>
      </p>
      <p className="measure">
        <a className="big-link" href={FIND_LINK}>
          {tell("back")}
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

      <Section id="short">
        <ul className="measure">
          {SHORT.map((one) => (
            <li key={one}>{tell(`short-${one}`)}</li>
          ))}
        </ul>
      </Section>

      <Section id="nobody">
        <div data-says="S1c">
          <Words name="nobody-who" />
          <Words name="nobody-key" />
        </div>
        <div data-says="S1a">
          <Words
            name="nobody-test"
            slots={{
              children: inWords(young.patients),
              patients: formatCount(patients),
            }}
          />
          <Links
            of={[
              ["nobody-results", RESULTS],
              ["nobody-methods", METHODS],
            ]}
          />
        </div>
      </Section>

      <Section id="stories">
        <div data-says="S2a">
          <Words name="stories-made" slots={{ corrected: counted("sheet-corrected") }} />
          <Words name="stories-limit" />
          <Words name="stories-credit" />
          <Links of={NCI_PAGES} />
          <Links of={[["stories-sheets", inRepository("demo/stories")]]} />
        </div>
      </Section>

      <Section id="trials">
        <div data-says="S3a">
          <Words
            name="trials-copies"
            slots={{ stories: longDate(snapshot.date), search: longDate(finder.snapshot.date) }}
          />
          <Words name="trials-asked" />
          <blockquote className="cited" cite={LINKING}>
            <p>{tell("asked-linking")}</p>
          </blockquote>
          <Words name="trials-why" />
          <Links of={[["trials-terms", inRepository("docs/DATA-LICENSES.md")]]} />
        </div>
        <Part id="changed" says="S3b">
          <Words name="changed-line" />
          <ul className="measure">
            {CHANGED.map((one) => (
              <li key={one}>{tell(`changed-${one}`)}</li>
            ))}
          </ul>
        </Part>
        <Part id="cutting" says="S3c">
          <p className="measure" data-share="">
            {tell("cutting-key", {
              practice: formatCount(splitter.practice.studies),
              studies: formatCount(splitter.inUse.studies),
              count: formatCount(splitter.inUse.count),
              of: formatCount(splitter.inUse.of),
              share: formatPercent(splitter.inUse.share),
              low: formatPercent(splitter.inUse.low),
              high: formatPercent(splitter.inUse.high),
            })}
          </p>
          <Words
            name="cutting-rest"
            slots={{
              rest: formatCount(splitter.inUse.of - splitter.inUse.count),
              theirs: formatCount(splitter.inUse.wrongSection),
              refused: formatCount(splitter.inUse.unplaced),
            }}
          />
          <Words
            name="cutting-error"
            slots={{
              rules: inWords(fact("run-in-rules")),
              count: formatCount(splitter.first.count),
              of: formatCount(splitter.first.of),
            }}
          />
          <Words
            name="cutting-more"
            slots={{
              trigger: counted("trigger"),
              before: formatPercent(splitter.practice.share),
              design: counted("splitter-design"),
            }}
          />
          <Words name="cutting-read" slots={{ drawn: formatCount(draw.drawn) }} />
          <Links of={[["cutting-link", inRepository("demo/split-read.md")]]} />
        </Part>
        <Part id="draw" says="S3d">
          <Words name="draw-how" />
          <Words
            name="draw-fault"
            slots={{
              nora: inWords(draw.leftOf.get("all")!, true),
              jess: inWords(draw.leftOf.get("osteo")!, true),
              left: inWords(draw.left),
              drawn: formatCount(draw.drawn),
            }}
          />
          <Links of={[["draw-link", inRepository("demo/first-draw")]]} />
        </Part>
      </Section>

      <Section id="beside">
        <Words name="beside-order" slots={{ model: "Claude Sonnet 5.5" }} />
        <Words name="beside-silence" />
        <div data-says="S4c">
          <Words
            name="beside-lines"
            slots={{
              drawn: formatCount(draw.drawn),
              lines: formatCount(beside.lines),
              judged: formatCount(beside.judged),
              byCode: formatCount(beside.byCode),
              unlabeled: formatCount(beside.unlabeled),
            }}
          />
          <Links of={[["beside-lines-link", inRepository("demo/roles.json")]]} />
        </div>
        <Words
          name="beside-code"
          says="S4a"
          slots={{
            absent: inWords(beside.absent),
            judged: formatCount(beside.judged),
            byCode: formatCount(beside.byCode),
            made: formatCount(beside.made),
            quoted: formatCount(beside.quoted.count),
            answered: formatCount(beside.quoted.of),
            cited: formatCount(beside.cited.count),
            labeled: formatCount(beside.labeled.count),
          }}
        />
        <div data-says="S4b">
          <Words
            name="beside-readers"
            slots={{ passed: formatCount(beside.passed), third: formatCount(beside.third) }}
          />
          <Words
            name="beside-planted"
            slots={{
              planted: formatCount(planted),
              sound: inWords(fact("sound-first") + fact("sound-second")),
            }}
          />
          <Words
            name="beside-disputed"
            slots={{
              disputed: formatCount(fact("disputed-first") + fact("disputed-second")),
              upheld: formatCount(fact("upheld-first") + fact("upheld-second")),
            }}
          />
          <Words
            name="beside-shown"
            slots={{
              wrongWords: formatCount(beside.wrongWords),
              wrongLabel: formatCount(beside.wrongLabel),
              made: formatCount(beside.made),
              shown: formatCount(beside.shown),
            }}
          />
        </div>
        <Words
          name="beside-level"
          says="S4a"
          slots={{
            drawn: formatCount(beside.smog.of),
            middle: tenths(beside.smog.middle),
            low: tenths(beside.smog.low),
            high: tenths(beside.smog.high),
            easy: inWords(beside.smog.atOrBelow),
            each: tenths(beside.fleschKincaid.middle),
            eachEasy: formatCount(beside.fleschKincaid.atOrBelow),
            shown: formatCount(beside.fleschKincaid.of),
          }}
        />
        <Part id="least" says="S1b">
          <Words
            name="least-words"
            slots={{
              model: "Claude Sonnet 5.5",
              right: counted("stands-right"),
              of: counted("stands-said"),
              clear: counted("clear-right"),
              clearOf: counted("clear-said"),
              apart: counted("apart-right"),
              apartOf: counted("apart-said"),
            }}
          />
        </Part>
      </Section>

      <Section id="search">
        <div data-says="S5a">
          <Words name="search-rules" />
          <ul className="measure">
            {["named", "wider", "age", "place"].map((rule) => (
              <li key={rule}>{tell(`rule-${rule}`)}</li>
            ))}
          </ul>
          <Words name="search-state" />
        </div>
        <div data-says="S5b">
          <Words name="search-list" slots={{ cancers: formatCount(search.cancers) }} />
          <Words
            name="search-index"
            slots={{ hidden: counted("index-hidden"), wrong: counted("index-wrong") }}
          />
          <Words name="search-miss" />
          <ul className="measure">
            <li>{tell("miss-rules", { most: inWords(fact("rules-only")) })}</li>
            <li>{tell("miss-returned", { returned: inWords(fact("not-returned")) })}</li>
            <li>{tell("miss-written")}</li>
          </ul>
          <p className="measure">
            {tell("miss-person")} <a href={HELP}>{say("heading-help")}</a>
          </p>
        </div>
        <Words
          name="search-whole"
          says="S5c"
          slots={{
            copied: longDate(finder.snapshot.date),
            pages: formatCount(search.pages),
            named: formatCount(search.named),
            wider: formatCount(search.wider),
            whole: formatCount(search.whole),
          }}
        />
      </Section>

      <Section id="words">
        <Words name="words-made" says="S6a" />
        <Part id="rehearse" says="S6a">
          <Words
            name="rehearse-bar"
            slots={{
              rehearsed: formatCount(draw.drawn),
              planted: counted("planted-rehearsal"),
              rows: inWords(fifth.rows.length),
              first: inWords(missedIn(first.rows)),
              second: inWords(missedIn(second.rows)),
              lines: counted("drawn-lines"),
            }}
          />
          <details className="pairs">
            <summary>{tell("rehearse-show")}</summary>
            <Figures
              labelledBy="rehearse"
              columns={[
                tell("col-counted"),
                tell("col-bar"),
                tell("col-first"),
                tell("col-second"),
                tell("col-fifth"),
              ]}
              rows={fifth.rows.map(({ key, bar }) => ({
                key,
                head: tell(`row-${key}`),
                cells: [
                  // Each try had as many odd lines as its trials did, and its own money left; the rest of the bar is one.
                  key === "money"
                    ? [first, second, fifth]
                        .map(({ rows }) => rows.find((row) => row.key === key)!.bar)
                        .join(", ")
                    : key === "odd" &&
                        rehearsals.every(({ rows }) => isAllButOne(rows.find((row) => row.key === key)!.bar))
                      ? tell("but-one")
                      : withCommas(bar),
                  ...[first, second, fifth].map(({ rows }) =>
                    foundIn(rows, key).replace(/ for [\d,]+ lines/, ""),
                  ),
                ],
              }))}
            />
          </details>
          <Words name="rehearse-read" slots={{ lines: counted("drawn-lines"), one: counted("one-in") }} />
          <Links of={[["rehearse-link", inRepository("demo/finder/rehearsals")]]} />
        </Part>
        <Part id="ends" says="S6b">
          <Words
            name="ends-line"
            slots={{
              explained: formatCount(search.explained),
              pages: formatCount(search.pages),
              young: counted("youngest-limit"),
              older: counted("next-limit"),
              lines: formatCount(search.lines),
            }}
          />
          <Figures
            labelledBy="ends"
            columns={[tell("col-end"), tell("col-lines")]}
            rows={ENDS.map((end) => ({
              key: end,
              head: tell(`end-${end}`),
              cells: [formatCount(search.ends[end])],
            }))}
          />
          <Words name="ends-kept" />
        </Part>
        <Part id="last" says="S6b">
          <Words
            name="last-held"
            slots={{
              last: formatCount(search.ends.last),
              backwards: formatCount(search.backwards),
              orders: inWords(search.orders, true),
            }}
          />
          <Words
            name="last-asked"
            slots={{ questions: formatCount(search.questions), instead: search.instead }}
          />
        </Part>
      </Section>

      <Section id="stage">
        <div data-says="S7a">
          <Words
            name="stage-what"
            slots={{
              words: formatCount(stage.words),
              pages: formatCount(search.pages),
              title: formatCount(stage.title),
              rules: formatCount(stage.rules),
              whole: formatCount(stage.whole),
              none: formatCount(stage.none),
            }}
          />
          <p className="measure">
            <Filled
              text={unfilled("stage-read")}
              slots={{
                read: formatCount(stage.read),
                kept: formatCount(stage.kept),
                dropped: formatCount(stage.dropped),
                reasons: formatCount(stage.reasons),
                line: <q>{stage.droppedLine}</q>,
              }}
            />
          </p>
          <p className="measure">
            <Filled
              text={unfilled("stage-miss")}
              slots={{ line: <q>{stage.missedLine.split(" ").slice(0, 3).join(" ")}</q> }}
            />
          </p>
          <Links of={[["stage-link", inRepository("demo/finder/stage.json")]]} />
        </div>
      </Section>

      <Section id="own">
        <div data-says="S8a">
          <Words name="own-what" slots={{ boxes: formatCount(search.boxes) }} />
          <Words name="own-sent" />
          <Links of={[["own-privacy", PRIVACY]]} />
        </div>
        <Part id="own-test" says="S8b">
          <Words
            name="own-cases"
            slots={{
              cases: formatCount(situation.practice + situation.measured),
              practice: inWords(situation.practice),
              fresh: formatCount(situation.measured / 2),
              drawn: formatCount(draw.drawn),
              readings: formatCount(situation.measured / 2 + draw.drawn),
              first: inWords(missedIn(before.rows)),
              last: inWords(missedIn(last.rows)),
            }}
          />
          <details className="pairs">
            <summary>{tell("own-show")}</summary>
            <Figures
              labelledBy="own-test"
              columns={[tell("col-counted"), tell("col-bar"), tell("col-first"), tell("col-last")]}
              rows={last.rows.map(({ key, bar }) => ({
                key,
                head: tell(`row-${key}`),
                cells: [bar, foundIn(before.rows, key), foundIn(last.rows, key)],
              }))}
            />
          </details>
        </Part>
        <Part id="own-miss" says="S8b">
          <Words
            name="own-miss-what"
            slots={{
              of: formatCount(situation.missed.of),
              count: formatCount(situation.missed.count),
              allowed,
            }}
          />
          <Words name="own-miss-looks" />
          <blockquote className="cited">
            <p>{say("own-none")}</p>
          </blockquote>
          <Words name="own-miss-means" slots={{ count: formatCount(situation.missed.count) }} />
        </Part>
        <div data-says="S8c">
          <Words name="own-agree" slots={{ keys: counted("keys-agreed") }} />
          <Words
            name="own-twice"
            slots={{ count: formatCount(situation.twice.count), of: formatCount(situation.twice.of) }}
          />
        </div>
        <Part id="own-wait" says="S8d">
          <Words
            name="own-wait-words"
            slots={{
              within: formatCount(situation.wait.within),
              target: counted("wait-target"),
              asked: formatCount(situation.wait.asked),
              most: counted("wait-most"),
              never: counted("wait-never"),
              middle: formatCount(Math.round(situation.wait.middle)),
              longest: tenths(situation.wait.longest),
              later: inWords(situation.wait.later),
            }}
          />
        </Part>
        <Part id="own-limits" says="S8e">
          <Words name="own-limits-line" />
          <ul className="measure">
            {(
              [
                ["month", { usd: `$${fact("month-limit")}` }, "own-month"],
                ["day", { day: formatCount(LIMITS.day) }, "own-day"],
                ["address", { address: formatCount(LIMITS.address) }, "own-address"],
                ["long", { characters: formatCount(MAX_CHARACTERS) }, "own-need-shorter"],
                ["wait", { seconds: formatCount(DEADLINE_MS / 1000) }, "own-failed"],
              ] as const
            ).map(([limit, slots, shown]) => (
              <li key={limit}>
                {tell(`limit-${limit}`, slots)} <q>{say(shown)}</q>
              </li>
            ))}
          </ul>
          <Words name="own-limits-tried" />
          <Links of={[["own-link", inRepository("demo/situation")]]} />
        </Part>
      </Section>

      <Section id="readers">
        <div data-says="S9a">
          <Words name="readers-who" slots={{ readers: inWords(fact("box-readers")) }} />
          <ul className="measure">
            <li>{tell("readers-no", { readers: inWords(fact("box-readers")) })}</li>
            <li>{tell("readers-loose", { twice: counted("sent-twice"), moved: inWords(fact("moved")) })}</li>
            <li>{tell("readers-age")}</li>
          </ul>
          <Links of={[["readers-link", inRepository("docs/phases/evidence/phase-6.6/fresh-readers.md")]]} />
        </div>
      </Section>

      <Section id="wears">
        <Words
          name="wears-words"
          says="S10a"
          slots={{
            read: counted("read-again"),
            pages: formatCount(search.pages),
            others: formatCount(fact("read-again") - search.pages),
          }}
        />
      </Section>

      <Section id="see">
        <Words name="see-words" />
        <Links
          of={[
            ["see-demo", inRepository("demo")],
            ["see-records", inRepository("docs/phases")],
            ["see-code", inRepository("web/src")],
          ]}
        />
      </Section>
    </>
  );
}
