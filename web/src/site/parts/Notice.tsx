import { noticeParts } from "../words";
import type { Say } from "../words";

/**
 * The notice, on every page. Its last part speaks of the made-up children and of plain words, so a page that has neither
 * (a trial the finder lists, before its rules are explained) leaves that part out.
 */
export function Notice({ say, aboutStories = true }: { say: Say; aboutStories?: boolean }) {
  const notice = noticeParts(say);
  return (
    <div className="notice">
      <p>
        <strong>{notice.lead}</strong> {notice.advice}
        {aboutStories && ` ${notice.more}`}
      </p>
    </div>
  );
}
