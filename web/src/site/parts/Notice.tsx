import { noticeParts } from "../words";
import type { Say } from "../words";

/** The full notice, on every page. */
export function Notice({ say }: { say: Say }) {
  const notice = noticeParts(say);
  return (
    <div className="notice">
      <p>
        <strong>{notice.lead}</strong> {notice.advice} {notice.more}
      </p>
    </div>
  );
}
