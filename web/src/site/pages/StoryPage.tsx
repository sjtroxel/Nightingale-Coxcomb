/**
 * A story page (Phase 6 Part A IMPLEMENTATION doc section 6.2), in the look he picked, the letter (section 14.1): the drawing and
 * the story, the notice, the live search before anything of ours, the eight trials that were drawn, then every trial set
 * aside with its reasons. No trial is ranked, and no label is counted.
 */
import { CLINICAL_TRIAL } from "../definitions";
import { Drawing } from "../Drawing";
import { Notice } from "../parts/Notice";
import { Places } from "../parts/Places";
import { WordHelp } from "../parts/WordHelp";
import type { Sample, Selection } from "../read/selection";
import type { Story } from "../read/stories";
import type { Summary } from "../read/summary";
import { HELP, STORIES, storyPath, trialPath } from "../routes";
import type { StoryPage as Page } from "../routes";
import { TELLINGS, liveSearch, paragraphsOf, trialsOf } from "../story";
import type { SetAside, StoryTrials } from "../story";
import { curly, longDate, typeset } from "../words";
import type { Say } from "../words";

export interface StoryPageProps {
  say: Say;
  page: Page;
  story: Story;
  selection: Selection;
  sample: Sample;
  snapshot: Summary["snapshot"];
}

/** A drawing in its frame. The frame's name lets the browser carry a drawing from one page to the next (site.css). */
function Framed({ page }: { page: Page }) {
  return (
    <span className={`drawn drawn-${page.slug}`}>
      <Drawing story={page.id} />
    </span>
  );
}

interface TrialsProps extends Pick<StoryPageProps, "say" | "page" | "snapshot"> {
  trials: StoryTrials;
  cancer: string;
}

function DrawnTrials({ say, page, snapshot, trials, cancer }: TrialsProps) {
  const { name, slug } = page;
  const { passed, drawn } = trials;
  const copied = longDate(snapshot.date);
  return (
    <section aria-labelledby="trials">
      <h2 id="trials">{say("drawn-heading", { name })}</h2>
      <p>{say("drawn-checks", { passed: String(passed), name, cancer })}</p>
      <p>{say("drawn-chance", { name, rest: String(passed - drawn.length) })}</p>
      <p>
        {say("drawn-order")} {say("trial-dates", { copied, processed: longDate(snapshot.dataTimestamp) })}
      </p>
      <ol className="drawn-trials">
        {drawn.map((study) => (
          <li key={study.nct}>
            <h3 data-quoted="">
              <a href={trialPath(slug, study.nct)}>{study.briefTitle}</a>
            </h3>
            <p className="soft">{study.nct}</p>
            <Places say={say} sites={study.usSites} copied={copied} brief />
          </li>
        ))}
      </ol>
    </section>
  );
}

function Group({ say, group, cancer }: { say: Say; group: SetAside; cancer: string }) {
  return (
    <details className="closed">
      <summary>
        <h3>{say(`aside-${group.rule}`, group.rule === 2 ? { cancer } : {})}</h3>
        <span className="count">{group.studies.length}</span>
      </summary>
      <ul>
        {group.studies.map((study) => (
          <li key={study.nct}>
            <a data-quoted="" href={`https://clinicaltrials.gov/study/${study.nct}`}>
              {study.briefTitle}
            </a>
            <p>{curly(study.reasons.map((reason) => reason.words).join("; "))}</p>
          </li>
        ))}
      </ul>
    </details>
  );
}

function SetAsideTrials({ say, page, trials, cancer }: Omit<TrialsProps, "snapshot">) {
  const { fetched, setAside, groups } = trials;
  return (
    <section className="set-aside" aria-labelledby="set-aside">
      <h2 id="set-aside">{say("aside-heading", { count: String(setAside) })}</h2>
      <p>{say("aside-words", { fetched: String(fetched), name: page.name })}</p>
      <div className="set-aside-groups">
        {groups.map((group) => (
          <Group key={group.rule} say={say} group={group} cancer={cancer} />
        ))}
      </div>
    </section>
  );
}

export function StoryPage({ say, page, story, selection, sample, snapshot }: StoryPageProps) {
  const { name, age, id, slug } = page;
  const { cancer, paragraphs } = TELLINGS[id];
  const trials = trialsOf(selection, sample);
  return (
    <>
      <header className="story-head">
        <div>
          <p className="made">{say("made-up-story")}</p>
          <h1>{`${name}, ${age}`}</h1>
          <p>{say(`story-line-${slug}`)}</p>
        </div>
        <Framed page={page} />
      </header>
      <div className="letter">
        {paragraphsOf(story, paragraphs).map((paragraph) => (
          <p key={paragraph}>{typeset(paragraph)}</p>
        ))}
      </div>
      <p className="soft">{say("story-made", { name })}</p>
      <Notice say={say} />
      <section aria-labelledby="live">
        <h2 id="live">{say("live-heading")}</h2>
        <p>{say("live-words")}</p>
        <p>
          <a className="button" href={liveSearch(cancer)}>
            {say("live-link", { cancer })}
          </a>
        </p>
        <WordHelp say={say} words={[CLINICAL_TRIAL]} />
      </section>
      <DrawnTrials say={say} page={page} snapshot={snapshot} trials={trials} cancer={cancer} />
      <SetAsideTrials say={say} page={page} trials={trials} cancer={cancer} />
      <section aria-labelledby="talk">
        <h2 id="talk">{say("talk-heading")}</h2>
        <p>{say("talk-start")}</p>
        <p>
          <a className="big-link" href={HELP}>
            {say("talk-more")}
          </a>
        </p>
      </section>
      <section aria-labelledby="others">
        <h2 id="others">{say("others-heading")}</h2>
        <ul className="others">
          {STORIES.filter((other) => other.id !== id).map((other) => (
            <li key={other.id}>
              <a href={storyPath(other.slug)}>
                <Framed page={other} />
                <span>{`${other.name}, ${other.age}`}</span>
              </a>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
