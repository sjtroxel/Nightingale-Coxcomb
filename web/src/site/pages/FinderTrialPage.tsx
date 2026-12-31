/**
 * The page of a trial the finder lists (Phase 6.5 IMPLEMENTATION doc section 6): the trial's rules with no story and no
 * label. It has three forms: rules on their two lists with plain words beside them, the same without plain words, and the
 * whole text of a trial whose rules this site couldn't separate.
 */
import { CLINICAL_TRIAL, firstUses } from "../definitions";
import type { Definition } from "../definitions";
import { agesOf, kindOf } from "../finder/facts";
import { asksOf } from "../finder/asks";
import type { ListAsks } from "../finder/asks";
import { linesOf } from "../finder/text";
import { FinderCard } from "../parts/FinderCard";
import { Fresh } from "../parts/Fresh";
import { Notice } from "../parts/Notice";
import { OnThisPage, PLACES_ID } from "../parts/OnThisPage";
import { OwnHeading } from "../parts/OwnHeading";
import { Places } from "../parts/Places";
import { RulesToAsk } from "../parts/RulesToAsk";
import { Situation } from "../parts/Situation";
import { Source } from "../parts/Source";
import { Stage } from "../parts/Stage";
import { Talk } from "../parts/Talk";
import { WordHelp } from "../parts/WordHelp";
import type { Finder, FinderTrial } from "../read/finder";
import { layOutTrial } from "../trial";
import type { TrialList } from "../trial";
import { longDate } from "../words";
import type { Say } from "../words";

/** More of the trial's conditions than this wait behind a count that opens: some records list thirty. */
const CONDITIONS_SHOWN = 8;

interface FactsProps {
  say: Say;
  trial: FinderTrial;
  lists: readonly TrialList[] | null;
}

function Facts({ say, trial, lists }: FactsProps) {
  const { study, conditions } = trial;
  const more = conditions.length - CONDITIONS_SHOWN;
  return (
    <dl className="facts">
      {conditions.length > 0 && (
        <div>
          <dt>{say("fact-studies")}</dt>
          <dd>
            <span data-quoted="">{conditions.slice(0, CONDITIONS_SHOWN).join("; ")}</span>
            {more > 0 && (
              <details>
                <summary>{say("fact-more", { count: String(more) })}</summary>
                <span data-quoted="">{conditions.slice(CONDITIONS_SHOWN).join("; ")}</span>
              </details>
            )}
          </dd>
        </div>
      )}
      <div>
        <dt>{say("fact-kind")}</dt>
        <dd>{say(kindOf(study))}</dd>
      </div>
      <div>
        <dt>{say("fact-ages")}</dt>
        <dd>{say(...agesOf(study))}</dd>
      </div>
      <Stage say={say} study={study} lists={lists} positions={trial.stage} />
    </dl>
  );
}

interface RulesProps {
  say: Say;
  nct: string;
  laid: TrialList;
  words: ReadonlyMap<number, readonly Definition[]>;
  asks: ListAsks;
  explained: boolean;
}

function Rules({ say, nct, laid: { list, items }, words, asks, explained }: RulesProps) {
  return (
    <section className="rules" aria-labelledby={list}>
      <h2 id={list}>{say(`list-people-${list}`)}</h2>
      {!items.some(({ kind }) => kind === "card") && <p className="soft">{say("no-rules")}</p>}
      {items.map((item) => {
        // Nothing is closed on this page, so there is no gap to mark.
        if (item.kind === "gap") return null;
        if (item.kind === "heading") return <OwnHeading key={item.id} item={item} />;
        const level = (3 + Math.min(item.depth, 2)) as 3 | 4 | 5;
        const { card } = item;
        return (
          <FinderCard
            key={`rule-${card.number}`}
            say={say}
            nct={nct}
            list={list}
            card={card}
            level={level}
            words={words.get(card.line.position) ?? []}
            asked={asks.idOf.get(card.number)}
            explained={explained}
          />
        );
      })}
    </section>
  );
}

interface InListsProps {
  say: Say;
  nct: string;
  lists: readonly TrialList[];
  explained: boolean;
}

function InLists({ say, nct, lists, explained }: InListsProps) {
  const words = firstUses(lists);
  const asks = lists.map(asksOf);
  return (
    <>
      <p className="soft" data-ours="">
        {say(explained ? "finder-explained" : "finder-unexplained")}
      </p>
      {lists.map((laid, index) => (
        <Rules
          key={laid.list}
          say={say}
          nct={nct}
          laid={laid}
          words={words}
          asks={asks[index]!}
          explained={explained}
        />
      ))}
      <RulesToAsk say={say} asks={asks} explained={explained} />
    </>
  );
}

function Whole({ say, nct, criteria }: { say: Say; nct: string; criteria: string }) {
  return (
    <section data-ours="" aria-labelledby="rules">
      <h2 id="rules">{say("whole-heading")}</h2>
      <p className="soft">{say("whole-lead")}</p>
      <blockquote className="whole" cite={`https://clinicaltrials.gov/study/${nct}`}>
        {linesOf(criteria).map((words, index) => (
          <p key={index}>{words}</p>
        ))}
      </blockquote>
    </section>
  );
}

interface FinderTrialPageProps {
  say: Say;
  trial: FinderTrial;
  snapshot: Finder["snapshot"];
}

export function FinderTrialPage({ say, trial, snapshot }: FinderTrialPageProps) {
  const { study, criteria, rules, explained } = trial;
  const { nct, title } = study;
  const lists = rules === null ? null : layOutTrial(rules, { through: true });
  const copied = longDate(snapshot.date);
  return (
    <>
      <header className="trial-head">
        <p className="made">{say("finder-kicker")}</p>
        <h1 className="trial-title" data-quoted="">
          {title}
        </h1>
        <p className="soft">
          <a className="big-link" href={`https://clinicaltrials.gov/study/${nct}`}>
            {say("trial-record", { nct })}
          </a>
        </p>
        <Facts say={say} trial={trial} lists={lists} />
        <p className="soft">{say("trial-dates", { copied, processed: longDate(snapshot.dataTimestamp) })}</p>
        <WordHelp say={say} words={[CLINICAL_TRIAL]} />
      </header>
      <Fresh say={say} nct={nct} criteria={criteria} copied={copied} />
      <Notice say={say} holds={explained ? "plain-words" : "neither"} trial />
      {lists !== null && (
        <OnThisPage
          say={say}
          lists={lists}
          nameOf={(list) => say(`list-people-${list}`)}
          questions={say(explained ? "questions-heading" : "choose-heading")}
          own={say("own-heading")}
        />
      )}
      <section aria-labelledby={PLACES_ID}>
        <h2 id={PLACES_ID}>{say("places-heading")}</h2>
        <Places say={say} sites={trial.sites} copied={copied} />
      </section>
      {lists !== null && <Situation say={say} explained={explained} />}
      {/* If the rules have changed, the page's script puts today's here and hides everything made from the old ones. */}
      <section className="now" aria-labelledby="now" hidden>
        <h2 id="now">{say("now-heading")}</h2>
        <blockquote className="whole" cite={`https://clinicaltrials.gov/study/${nct}`} />
      </section>
      {lists === null ? (
        <Whole say={say} nct={nct} criteria={criteria} />
      ) : (
        <InLists say={say} nct={nct} lists={lists} explained={explained} />
      )}
      <Talk say={say} />
      <Source say={say}>
        <p data-ours="">{say(lists === null ? "source-words-whole" : "source-words")}</p>
      </Source>
    </>
  );
}
