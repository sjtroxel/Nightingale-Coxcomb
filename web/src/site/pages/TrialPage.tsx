/**
 * A trial page (Phase 6 Part A IMPLEMENTATION doc section 6.3): every line of the trial, in its own order and its own
 * words, beside one made-up story. Nothing is counted or sorted by label, and "on this page" never jumps by one.
 */
import { CLINICAL_TRIAL, firstUses } from "../definitions";
import type { Definition } from "../definitions";
import { Card } from "../parts/Card";
import { Notice } from "../parts/Notice";
import { Places } from "../parts/Places";
import { QUESTIONS_ID, Questions } from "../parts/Questions";
import { Talk } from "../parts/Talk";
import { WordHelp } from "../parts/WordHelp";
import { gatherQuestions } from "../questions";
import type { List, TrialRecord } from "../read/records";
import type { Site } from "../read/selection";
import type { Story } from "../read/stories";
import type { Summary } from "../read/summary";
import { storyPath } from "../routes";
import type { StoryPage } from "../routes";
import { headingId, layOutTrial } from "../trial";
import type { Card as CardData, TrialList } from "../trial";
import { longDate } from "../words";
import type { Say } from "../words";

export interface TrialPageProps {
  say: Say;
  page: StoryPage;
  story: Story;
  record: TrialRecord;
  sites: readonly Site[];
  snapshot: Summary["snapshot"];
}

const PLACES_ID = "places";

function OnThisPage({ say, lists }: { say: Say; lists: readonly TrialList[] }) {
  return (
    <nav className="on-page" aria-label={say("on-this-page")}>
      <details className="closed">
        <summary>
          <span>{say("on-this-page")}</span>
          {/* The page's script names the section being read here; without it, this stays empty. */}
          <span className="here" aria-hidden="true" />
        </summary>
        <ul>
          <li>
            <a href={`#${PLACES_ID}`}>{say("places-heading")}</a>
          </li>
          {lists.map(({ list, items }) => {
            const headings = items.flatMap((item) => (item.kind === "heading" ? [item] : []));
            return (
              <li key={list}>
                <a href={`#${list}`}>{say(`list-${list}`)}</a>
                {headings.length > 0 && (
                  <ul>
                    {headings.map(({ heading }) => (
                      <li key={heading.position}>
                        <a className="own" data-quoted="" href={`#${headingId(heading.position)}`}>
                          {heading.text}
                        </a>
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            );
          })}
          <li>
            <a href={`#${QUESTIONS_ID}`}>{say("questions-heading")}</a>
          </li>
        </ul>
      </details>
    </nav>
  );
}

function gapWords(say: Say, from: number, to: number): string {
  if (from === to) return say("gap-one", { number: String(from) });
  return say(to === from + 1 ? "gap-two" : "gap-many", { from: String(from), to: String(to) });
}

interface RulesProps extends Pick<TrialPageProps, "say" | "page" | "story"> {
  nct: string;
  laid: TrialList;
  words: ReadonlyMap<number, readonly Definition[]>;
}

function Rules({ say, page, story, nct, laid, words }: RulesProps) {
  const list: List = laid.list;
  const shared = { say, nct, list, story, name: page.name };
  const one = (card: CardData) => ({ card, words: words.get(card.line.position) ?? [] });
  return (
    <section className="rules" aria-labelledby={list}>
      <h2 id={list}>{say(`list-${list}`)}</h2>
      {laid.items.map((item) => {
        if (item.kind === "gap")
          return (
            <p className="gap" key={`gap-${item.from}`}>
              {gapWords(say, item.from, item.to)}
            </p>
          );
        if (item.kind === "heading") {
          const Heading = item.depth === 0 ? "h3" : "h4";
          const id = headingId(item.heading.position);
          return (
            <Heading className="own-heading" data-quoted="" id={id} key={id}>
              {item.heading.text}
            </Heading>
          );
        }
        const level = (3 + Math.min(item.depth, 2)) as 3 | 4 | 5;
        return <Card key={item.card.number} {...shared} {...one(item.card)} level={level} />;
      })}
      {laid.closed.length > 0 && (
        <details className="closed not-applying">
          <summary>
            <h3>{say("closed-title", { name: page.name })}</h3>
          </summary>
          {laid.closed.map((card) => (
            <Card key={card.number} {...shared} {...one(card)} level={4} />
          ))}
        </details>
      )}
    </section>
  );
}

export function TrialPage({ say, page, story, record, sites, snapshot }: TrialPageProps) {
  const lists = layOutTrial(record);
  const words = firstUses(lists);
  const { nct, title } = record;
  const { name, age, slug } = page;
  const copied = longDate(snapshot.date);
  return (
    <>
      <header className="trial-head">
        <p className="made">{say("trial-beside", { name })}</p>
        <h1 className="trial-title" data-quoted="">
          {title}
        </h1>
        <p className="soft">
          <a className="big-link" href={`https://clinicaltrials.gov/study/${nct}`}>
            {say("trial-record", { nct })}
          </a>
        </p>
        <p className="soft">{say("trial-dates", { copied, processed: longDate(snapshot.dataTimestamp) })}</p>
        <WordHelp say={say} words={[CLINICAL_TRIAL]} />
      </header>
      <Notice say={say} />
      <div className="reminder">
        <p>
          <strong>{`${name}, ${age}.`}</strong> {say(`story-line-${slug}`)}
        </p>
        <p>
          <a className="big-link" href={storyPath(slug)}>
            {say("read-story", { name })}
          </a>
        </p>
      </div>
      <OnThisPage say={say} lists={lists} />
      <section aria-labelledby={PLACES_ID}>
        <h2 id={PLACES_ID}>{say("places-heading")}</h2>
        <Places say={say} sites={sites} copied={copied} />
      </section>
      {lists.map((laid) => (
        <Rules key={laid.list} say={say} page={page} story={story} nct={nct} laid={laid} words={words} />
      ))}
      <Questions say={say} name={name} lists={gatherQuestions(nct, lists)} />
      <Talk say={say} />
      <section className="source" aria-labelledby="source">
        <h2 id="source">{say("source-heading")}</h2>
        <p>{say("source-words")}</p>
        <p>
          {say("source-disclaimer-lead")} <q>{say("source-disclaimer")}</q>{" "}
          <a href="https://clinicaltrials.gov/about-site/disclaimer">{say("source-disclaimer-link")}</a>
        </p>
      </section>
    </>
  );
}
