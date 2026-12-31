import type { ReactNode } from "react";
import type { Say } from "../words";

/** What a card suggests asking the care team. */
export function Ask({
  say,
  lead = "ask-lead",
  children,
}: {
  say: Say;
  /** Which words stand over it. */
  lead?: "ask-lead" | "ask-lead-any";
  children: ReactNode;
}) {
  return (
    <div className="ask">
      <p className="ask-lead">{say(lead)}</p>
      {children}
    </div>
  );
}
