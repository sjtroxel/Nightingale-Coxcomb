import { Drawing } from "../Drawing";
import type { StoryPage } from "../routes";

/** A drawing in its frame. The frame's name lets the browser carry a drawing from one page to the next (site.css). */
export function Framed({ page }: { page: StoryPage }) {
  return (
    <span className={`drawn drawn-${page.slug}`}>
      <Drawing story={page.id} />
    </span>
  );
}
