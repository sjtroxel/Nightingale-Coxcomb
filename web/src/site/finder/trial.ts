/**
 * The script of a finder trial's page (Phase 6.5 IMPLEMENTATION doc sections 7 and 8), in two parts. First, it asks
 * ClinicalTrials.gov for this one trial and says whether the rules on the page are still the trial's. If they are not,
 * everything made from the old ones is put away and today's text stands in its place. Second, choosing a rule from its
 * card, and a note under each chosen rule.
 *
 * The one request names the trial and nothing else. Notes live in the open page: nothing is stored, and nothing is sent.
 * Like page.ts, it is built as a classic script, deferred.
 */
import { linesOf, sumOf } from "./text";

const SECONDS = 15;

(() => {
  const status = document.querySelector<HTMLElement>(".fresh");
  const { nct, sum } = status?.dataset ?? {};
  if (!status || !nct || !sum) return;

  /** Shows these lines, and only these. */
  function say(...ids: string[]): void {
    for (const line of status!.querySelectorAll<HTMLElement>("[data-fresh]"))
      line.hidden = !ids.includes(line.dataset.fresh!);
    status!.classList.toggle("warn", ids.includes("changed") || ids.includes("closed"));
  }

  /** The trial's rules and status today. Anything but the answer it has always given is a failure, never a guess. */
  async function ask(): Promise<{ rules: string; recruiting: boolean }> {
    const giveUp = new AbortController();
    const timer = setTimeout(() => giveUp.abort(), SECONDS * 1000);
    try {
      const reply = await fetch(
        `https://clinicaltrials.gov/api/v2/studies/${nct}?fields=NCTId,OverallStatus,EligibilityCriteria`,
        // No cookie is sent or kept, and "today" must not be an answer the browser saved.
        { credentials: "omit", cache: "no-store", signal: giveUp.signal },
      );
      if (!reply.ok) throw new Error("no answer");
      const { protocolSection: found } = await reply.json();
      const rules: unknown = found.eligibilityModule.eligibilityCriteria;
      const now: unknown = found.statusModule.overallStatus;
      if (found.identificationModule.nctId !== nct || typeof rules !== "string" || typeof now !== "string")
        throw new Error("not an answer");
      if (rules.trim() === "" || now === "") throw new Error("not an answer");
      return { rules, recruiting: now === "RECRUITING" };
    } finally {
      clearTimeout(timer);
    }
  }

  say("asking");
  ask().then(
    ({ rules, recruiting }) => {
      const changed = sumOf(rules) !== sum;
      if (changed) {
        const now = document.querySelector<HTMLElement>(".now")!;
        // As text, never as HTML.
        const lines = linesOf(rules).map((words) => {
          const line = document.createElement("p");
          line.textContent = words;
          return line;
        });
        now.querySelector("blockquote")!.replaceChildren(...lines);
        for (const old of document.querySelectorAll<HTMLElement>(".on-page, .rules, .questions, [data-ours]"))
          old.hidden = true;
        now.hidden = false;
      }
      const today = { year: "numeric", month: "long", day: "numeric" } as const;
      status.querySelector(".today")!.textContent = new Date().toLocaleDateString("en-US", today);
      say(...(recruiting ? [] : ["closed"]), ...(changed ? ["changed"] : recruiting ? ["same"] : []));
    },
    () => say("none"),
  );
})();

(() => {
  const section = document.querySelector<HTMLElement>(".questions[data-note]");
  if (!section) return;

  /** The space for a note under a rule, made the first time it is checked and kept, with its words, after that. */
  function noteOf(item: HTMLElement): HTMLElement {
    const found = item.querySelector<HTMLElement>(".note");
    if (found) return found;
    const [note, label, text, paper] = (["div", "label", "textarea", "p"] as const).map((tag) =>
      document.createElement(tag),
    ) as [HTMLDivElement, HTMLLabelElement, HTMLTextAreaElement, HTMLParagraphElement];
    note.className = "note";
    paper.className = "note-paper";
    text.id = `note-${item.id}`;
    text.rows = 3;
    text.setAttribute("autocomplete", "off");
    // Some browsers can send what is typed to a spelling service.
    text.setAttribute("spellcheck", "false");
    label.htmlFor = text.id;
    label.textContent = section!.dataset.note!;
    text.addEventListener("input", () => {
      // It grows with its words. On paper a text box would cut them off, so there a paragraph holds them.
      text.style.height = "auto";
      text.style.height = `${text.scrollHeight + 4}px`;
      const words = text.value.trim();
      paper.textContent = words === "" ? "" : `${section!.dataset.notePrinted} ${words}`;
    });
    note.append(label, text, paper);
    item.append(note);
    return note;
  }

  /** The link on the rule's own card, which says whether the rule is on the reader's list. */
  const links = new Map(
    [...document.querySelectorAll<HTMLAnchorElement>("a.mark")].map((link) => [link.hash.slice(1), link]),
  );
  const first = new Map([...links].map(([id, link]) => [id, link.textContent]));

  section.addEventListener("change", (event) => {
    const box = event.target as HTMLInputElement;
    const item = box.closest<HTMLElement>("li");
    if (box.type !== "checkbox" || !item) return;
    if (box.checked || item.querySelector(".note")) noteOf(item).hidden = !box.checked;
    const link = links.get(item.id);
    if (link) link.textContent = (box.checked ? link.dataset.on : first.get(item.id)) ?? "";
  });

  // The first press marks the rule and leaves the reader where they are; the next one goes to it.
  for (const [id, link] of links)
    link.addEventListener("click", (event) => {
      const box = document.getElementById(id)?.querySelector("input");
      if (!box || box.checked) return;
      event.preventDefault();
      box.click();
    });
})();
