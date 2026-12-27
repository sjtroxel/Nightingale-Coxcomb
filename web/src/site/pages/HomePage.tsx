/**
 * The home page (Phase 6 Part A IMPLEMENTATION doc sections 6.1 and 14.1), in the look he picked, the window: the opening
 * paragraph, the notice, the four stories in rows, and who to talk to. No numbers. Its main heading is the site's name,
 * in the header. The door to the showcase comes with the showcase (Part C).
 */
import { Framed } from "../parts/Framed";
import { Notice } from "../parts/Notice";
import { Talk } from "../parts/Talk";
import type { Story } from "../read/stories";
import { STORIES, STORIES_ID, storyPath } from "../routes";
import type { StoryPage } from "../routes";
import { asShown, blurbOf } from "../story";
import { typeset } from "../words";
import type { Say } from "../words";

function StoryRow({ say, page, story }: { say: Say; page: StoryPage; story: Story }) {
  const { name, age, slug } = page;
  return (
    <li>
      <Framed page={page} />
      <div>
        <p className="made">{say("made-up-story")}</p>
        <h3>{`${name}, ${age}`}</h3>
        <p>{say(`story-line-${slug}`)}</p>
        <p className="blurb">
          <q>{typeset(blurbOf(page.id, asShown(page.id, story)))}</q>
        </p>
        {/* The link covers its whole row (site.css), and its own words are all a screen reader has to say. */}
        <a href={storyPath(slug)}>{say("read-story", { name })}</a>
      </div>
    </li>
  );
}

export function HomePage({ say, stories }: { say: Say; stories: ReadonlyMap<string, Story> }) {
  return (
    <>
      <p className="opening">
        {say("lead-1")} {say("lead-2")}
      </p>
      <Notice say={say} />
      <section id={STORIES_ID} aria-labelledby="four">
        <h2 id="four">{say("stories-heading")}</h2>
        <ul className="rows">
          {STORIES.map((page) => (
            // loadDemo has read a story for each page of the site.
            <StoryRow key={page.id} say={say} page={page} story={stories.get(page.id)!} />
          ))}
        </ul>
      </section>
      <Talk say={say} />
    </>
  );
}
