/**
 * What the test found (Phase 6 Part B IMPLEMENTATION doc section 5), in the look he picked, "the scores first". Every number is a slot
 * filled from the results files; every sentence is in copy.json, on the page `results`. `data-says` marks the blocks that
 * say what the doc's section 10 promises, and a test holds the two to each other. A share is never shown without its count and
 * its interval in the same block.
 */
import type { ReactNode } from "react";
import { REPOSITORY } from "../../build";
import {
  formatCount,
  formatDollars,
  formatLevel,
  formatPercent,
  formatPoints,
  formatSeconds,
} from "../../format";
import { fact } from "../facts";
import { Figures } from "../parts/Figures";
import { DifferenceRow, REACH, SCALE, ScoreAxis, ScoreHeads, ScoreRow } from "../parts/Interval";
import { Notice } from "../parts/Notice";
import { SETUPS } from "../read/results";
import type { Interval, Primary, Results, Scored, ScoredId, SetupId, Share, Time } from "../read/results";
import type { TestRecord } from "../read/record";
import { FIND_LINK, METHODS, SITE_METHODS } from "../routes";
import { inWords, longDate } from "../words";
import type { Say } from "../words";

const FILES = [
  ["source-results", "benchmark/results"],
  ["source-replies", "benchmark/runs/official"],
  ["source-code", "src/nightingale_coxcomb/instrument"],
  ["source-spec", "docs/planning/07-EVAL-SPEC.md"],
] as const;
/** The kinds of unusable answer that happened. The page says that the other two did not, and the reader's test holds it. */
const SHOWN = ["unparseable", "missing", "invalid label", "cut off"] as const;
const TICKS = [0.5, 0.6, 0.7, 0.8, 0.9];
/** The graphics card's name inside the record's line about the laptop. */
const CARD = /^(NVIDIA GeForce RTX \d+)\b/;

/** A share with its count and its interval, as slots. */
const shareSlots = ({ count, of, value, interval }: Share) => ({
  count: formatCount(count),
  of: formatCount(of),
  share: formatPercent(value),
  level: formatLevel(interval.level),
  low: formatPercent(interval.low),
  high: formatPercent(interval.high),
});

/** An interval of a difference, without its sign, the nearer end first: the sentence says which way it goes. */
function sizes({ low, high }: Interval): { low: string; high: string } {
  const [near, far] = [Math.abs(low), Math.abs(high)].sort((a, b) => a - b) as [number, number];
  return { low: formatPoints(near), high: formatPoints(far) };
}

const signed = (value: number) =>
  (value > 0 && formatPoints(value) !== "0.0" ? "+" : "") + formatPoints(value);

interface ResultsPageProps {
  say: Say;
  /** The words of this page. */
  tell: Say;
  results: Results;
  /** How many of the patients are children. */
  young: TestRecord["children"];
}

export function ResultsPage({ say, tell, results, young }: ResultsPageProps) {
  const { scored, n, floor } = results;
  const [haiku, base, fine] = [scored["claude-haiku-5-5"], scored["open-base"], scored["open-fine-tuned"]];
  const [p1, p2, p3] = results.primaries as [Primary, Primary, Primary];
  const band = { low: fact("physicians-low"), high: fact("physicians-high") };
  const name = (id: ScoredId) => tell(`name-${id}`);
  const ends: [string, string, string] = [
    tell("less", { end: formatCount(REACH * 100) }),
    tell("same"),
    tell("more", { end: formatCount(REACH * 100) }),
  ];

  const head = (id: SetupId) => (
    <>
      {name(id)} <span className="soft">{tell(`about-${id}`)}</span>
    </>
  );
  const rows = (cells: (one: Scored, id: SetupId) => string[]) =>
    SETUPS.map((id) => ({ key: id, head: name(id), cells: cells(scored[id], id) }));

  const question = (one: Primary, says: string, beside: ReactNode) => (
    <section className="question" aria-labelledby={one.name} data-says={says}>
      <h3 id={one.name}>{tell(`${one.name}-q`)}</h3>
      <div>
        <p data-share="">
          {tell(`${one.name}-a`, {
            points: formatPoints(Math.abs(one.value)),
            countA: formatCount(one.countA),
            countB: formatCount(one.countB),
            of: formatCount(one.of),
            level: formatLevel(one.interval.level),
            ...sizes(one.interval),
            wording: one.wording,
          })}
        </p>
        {beside}
      </div>
      <DifferenceRow value={one.value} interval={one.interval} names={ends} />
    </section>
  );

  const cutOff = (one: Scored) => formatCount(one.unusable["cut off"].count);
  const fiveRuns = results.haikuRuns.map((run) => run.count);
  const student = results.secondaries.find((one) => one.a === "teacher" && one.b === "open-fine-tuned")!;
  const range = ({ low, high }: Interval) =>
    tell("cell-range", { low: formatPercent(low), high: formatPercent(high) });
  const level = { level: formatLevel(floor.interval.level) };

  const time = (spent: Time | null, cost: Scored["cost"]): string => {
    if (spent === null) return "";
    if (spent.kind === "local") return tell("time-laptop", { seconds: formatSeconds(spent.perJudgment) });
    const [first, second, ...more] = spent.seconds.map(formatSeconds);
    if (first === undefined || more.length > 0)
      throw new Error("ResultsPage: a setup ran in neither one batch nor two");
    const calls = formatCount(cost?.calls ?? 0);
    return second === undefined
      ? tell("time-batch", { calls, seconds: first })
      : tell("time-batches", { calls, first, second });
  };
  const device = base.time?.kind === "local" ? CARD.exec(base.time.device)?.[1] : undefined;
  if (device === undefined || fine.oneTimeUsd === null)
    throw new Error("ResultsPage: the laptop or the cost of the training is missing");
  const gpt4 = scored["gpt-4"].accuracy;

  return (
    <>
      <h1>{tell("title")}</h1>
      <p className="opening">{tell("opening", { n: formatCount(n) })}</p>
      <p className="measure" data-says="R1">
        {tell("childhood", {
          children: inWords(young.patients, true),
          patients: formatCount(results.patients),
        })}
      </p>
      <p className="measure">
        {tell("back")} <a href={SITE_METHODS}>{tell("back-made")}</a>
      </p>
      <p className="measure">
        <a className="big-link" href={FIND_LINK}>
          {tell("back-child")}
        </a>
      </p>
      <Notice say={say} />

      <section aria-labelledby="scores">
        <h2 id="scores">{tell("scores")}</h2>
        <div className="scores">
          <div className="scores-scale">
            <ScoreHeads
              floor={floor.value}
              names={{
                floor: [tell("floor-head-1"), tell("floor-head-2", { share: formatPercent(floor.value) })],
                band: [
                  tell("band-head-1"),
                  tell("band-head-2", { low: formatPercent(band.low), high: formatPercent(band.high) }),
                ],
              }}
            />
          </div>
          <ul>
            {SETUPS.map((id) => {
              const { accuracy } = scored[id];
              const { share, ...detail } = shareSlots(accuracy);
              return (
                <li key={id} data-share="">
                  <p className="scores-name">{head(id)}</p>
                  <ScoreRow
                    value={accuracy.value}
                    interval={accuracy.interval}
                    floor={floor.value}
                    band={band}
                  />
                  <p>
                    <strong>{tell("share", { share })}</strong>{" "}
                    <span className="soft">{tell("share-detail", detail)}</span>
                  </p>
                </li>
              );
            })}
          </ul>
          <div className="scores-scale">
            <ScoreAxis ticks={TICKS.map((value) => ({ value, name: `${value * 100}%` }))} />
          </div>
        </div>
        <p className="measure soft">
          {tell("key-dot", { n: formatCount(n), patients: formatCount(results.patients) })}
        </p>
        <p className="measure soft" data-share="" data-says="R3">
          {tell("key-floor", shareSlots(floor))}
        </p>
        <p className="measure soft" data-says="R2">
          {tell("key-band", { from: formatLevel(SCALE.from), to: formatLevel(SCALE.to) })}
        </p>
      </section>

      <section aria-labelledby="questions">
        <h2 id="questions">{tell("questions")}</h2>
        <p className="measure">{tell("questions-line")}</p>
        {question(
          p1,
          "R4",
          <p>
            {tell("P1-beside", {
              cutA: cutOff(base),
              cutB: cutOff(haiku),
              both: formatCount(p1.both.n),
              bothA: formatCount(p1.both.a.count),
              bothB: formatCount(p1.both.b.count),
            })}
          </p>,
        )}
        {question(
          p2,
          "R4 R10",
          <>
            <p>
              {tell("P2-beside", {
                gain: formatCount(fine.accuracy.count - base.accuracy.count),
                wrong: formatCount(base.wrongLabel.count - fine.wrongLabel.count),
                unusable: formatCount(base.unusableCount - fine.unusableCount),
                cutB: cutOff(base),
                cutA: cutOff(fine),
              })}
            </p>
            <p data-share="">
              {tell("P2-teacher", {
                ...shareSlots(scored["teacher"].accuracy),
                less: formatPoints(Math.abs(student.interval.low)),
                more: formatPoints(student.interval.high),
              })}
            </p>
          </>,
        )}
        {question(
          p3,
          "R5",
          <p>
            {tell("P3-beside", {
              runs: inWords(fiveRuns.length),
              least: formatCount(Math.min(...fiveRuns)),
              most: formatCount(Math.max(...fiveRuns)),
              of: formatCount(n),
              range: formatPoints(results.haikuRange),
            })}
          </p>,
        )}
      </section>

      <section aria-labelledby="wrong">
        <h2 id="wrong">{tell("wrong")}</h2>
        <section aria-labelledby="nei" data-says="R6">
          <h3 id="nei">{tell("nei")}</h3>
          <p className="measure">
            {tell("nei-line", { of: formatCount(base.notEnough.of), n: formatCount(n) })}
          </p>
          <Figures
            labelledBy="nei"
            columns={[
              tell("col-setup"),
              tell("col-found", { of: formatCount(base.notEnough.of) }),
              tell("col-interval", level),
              tell("col-said"),
            ]}
            rows={rows(({ notEnough, notEnoughSaid }) => [
              `${formatCount(notEnough.count)} (${formatPercent(notEnough.value)})`,
              range(notEnough.interval),
              formatCount(notEnoughSaid),
            ])}
          />
          <p className="measure">{tell("nei-after")}</p>
        </section>
        <section aria-labelledby="out" data-says="R6">
          <h3 id="out">{tell("out")}</h3>
          <p className="measure">{tell("out-line", { of: formatCount(base.keptOutFound.of) })}</p>
          <Figures
            labelledBy="out"
            columns={[
              tell("col-setup"),
              tell("col-found", { of: formatCount(base.keptOutFound.of) }),
              tell("col-interval", level),
              tell("col-said"),
              tell("col-right"),
            ]}
            rows={rows(({ keptOutFound, keptOutRight }) => [
              `${formatCount(keptOutFound.count)} (${formatPercent(keptOutFound.value)})`,
              range(keptOutFound.interval),
              formatCount(keptOutRight.of),
              tell("cell-right", {
                count: formatCount(keptOutRight.count),
                share: formatPercent(keptOutRight.value),
                low: formatPercent(keptOutRight.interval.low),
                high: formatPercent(keptOutRight.interval.high),
              }),
            ])}
          />
          <p className="measure">{tell("out-after", { of: formatCount(base.keptOutFound.of) })}</p>
        </section>
        <section aria-labelledby="unusable">
          <h3 id="unusable">{tell("unusable")}</h3>
          <p className="measure">{tell("unusable-line")}</p>
          <Figures
            labelledBy="unusable"
            columns={[
              tell("col-setup"),
              tell("col-wrong"),
              ...SHOWN.map((kind) => tell(`col-${kind.replaceAll(" ", "-")}`)),
            ]}
            rows={rows(({ wrongLabel, unusable }) => [
              formatCount(wrongLabel.count),
              ...SHOWN.map((kind) => formatCount(unusable[kind].count)),
            ])}
          />
          <p className="measure">{tell("unusable-after")}</p>
        </section>
      </section>

      <section aria-labelledby="cost" data-says="R7 R8">
        <h2 id="cost">{tell("cost")}</h2>
        <p className="measure">
          {tell("cost-line", { per: formatCount(1000), read: longDate(results.pricesRead) })}
        </p>
        <Figures
          labelledBy="cost"
          columns={[
            tell("col-setup"),
            tell("col-batch"),
            tell("col-full"),
            tell("col-time"),
            tell("col-thought"),
            tell("col-wrote"),
          ]}
          rows={rows(({ cost, time: spent }, id) => {
            const { thinking, written } = results.tokens[id];
            return [
              cost === null ? tell("free") : formatDollars(cost.batchPer1000),
              cost === null ? tell("free") : formatDollars(cost.standardPer1000),
              time(spent, cost),
              thinking === null ? tell("no-thinking") : formatCount(Math.round(thinking.mean)),
              formatCount(Math.round(written.mean)),
            ];
          })}
        />
        <p className="measure">{tell("cost-thinking")}</p>
        <p className="measure">
          {tell("cost-laptop", { device, usd: formatDollars(Number(fine.oneTimeUsd)) })}
        </p>
        <p className="measure">
          {tell("cost-when", { first: longDate(results.days.first), fine: longDate(results.days.fine) })}
        </p>
      </section>

      <section aria-labelledby="gpt4" data-says="R9">
        <h2 id="gpt4">{tell("gpt4")}</h2>
        <p className="measure" data-share="">
          {tell("gpt4-words", shareSlots(gpt4))}
        </p>
      </section>

      <section aria-labelledby="pairs" data-says="R9">
        <h2 id="pairs">{tell("pairs")}</h2>
        <p className="measure">{tell("pairs-line", { count: formatCount(results.secondaries.length) })}</p>
        <details className="pairs">
          <summary>{tell("pairs-open")}</summary>
          <Figures
            labelledBy="pairs"
            columns={[tell("col-pair"), tell("col-difference"), tell("col-interval", level)]}
            rows={results.secondaries.map(({ a, b, value, interval }) => ({
              key: `${a} ${b}`,
              head: tell("pair", { a: name(a), b: name(b) }),
              cells: [
                signed(value),
                tell("pair-gap", { low: signed(interval.low), high: signed(interval.high) }),
              ],
            }))}
          />
        </details>
      </section>

      <section aria-labelledby="sources">
        <h2 id="sources">{tell("sources")}</h2>
        <p className="measure">{tell("sources-line")}</p>
        <p className="measure">
          <a className="big-link" href={METHODS}>
            {tell("source-methods")}
          </a>
        </p>
        <ul className="ways">
          {FILES.map(([key, file]) => (
            <li key={key}>
              <a className="big-link" href={`${REPOSITORY}/tree/main/${file}`}>
                {tell(key)}
              </a>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
