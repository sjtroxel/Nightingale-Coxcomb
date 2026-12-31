import { noticeParts } from "../words";
import type { Say } from "../words";

export interface NoticeProps {
  say: Say;
  /** What the page holds that the notice must speak of: the made-up children, an AI model's plain words only, or neither. */
  holds?: "stories" | "plain-words" | "neither";
  /** On a trial's page: many rules say which medicines must be stopped, and when. */
  trial?: boolean;
}

/** The notice, on every page. */
export function Notice({ say, holds = "stories", trial = false }: NoticeProps) {
  const notice = noticeParts(say);
  return (
    <div className="notice">
      <p>
        <strong>{notice.lead}</strong> {notice.advice}
        {holds === "stories" && ` ${notice.more}`}
        {/* Put away with the plain words themselves, if the rules have changed. */}
        {holds === "plain-words" && <span data-ours=""> {say("notice-plain")}</span>}
      </p>
      {trial && <p className="medicine">{say("notice-medicine")}</p>}
    </div>
  );
}
