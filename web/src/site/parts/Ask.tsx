import type { ReactNode } from "react";
import type { Say } from "../words";

/** What a card suggests asking the care team. */
export function Ask({ say, children }: { say: Say; children: ReactNode }) {
  return (
    <div className="ask">
      <p className="ask-lead">{say("ask-lead")}</p>
      {children}
    </div>
  );
}
