import { STORIES, storyPath } from "../routes";
import type { StoryPage } from "../routes";
import { Framed } from "./Framed";

/** The stories as small drawings, each a link: the other three on a story's page, all four on the page that is not there. */
export function StoryLinks({ stories = STORIES }: { stories?: readonly StoryPage[] }) {
  return (
    <ul className="others">
      {stories.map((story) => (
        <li key={story.id}>
          <a href={storyPath(story.slug)}>
            <Framed page={story} />
            <span>{`${story.name}, ${story.age}`}</span>
          </a>
        </li>
      ))}
    </ul>
  );
}
