import type { Say } from "../words";

/** Where a trial's words come from, and what ClinicalTrials.gov says of the studies it lists. */
export function Source({ say, children }: { say: Say; children: React.ReactNode }) {
  return (
    <section className="source" aria-labelledby="source">
      <h2 id="source">{say("source-heading")}</h2>
      {children}
      <p>
        {say("source-disclaimer-lead")} <q>{say("source-disclaimer")}</q>{" "}
        <a href="https://clinicaltrials.gov/about-site/disclaimer">{say("source-disclaimer-link")}</a>
      </p>
    </section>
  );
}
