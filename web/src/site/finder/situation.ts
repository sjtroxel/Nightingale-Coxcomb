/**
 * The script of the box on a finder trial's page where a parent writes what is going on (Phase 6.6 IMPLEMENTATION doc sections 5 to 7).
 * It cuts the text into sentences here, on the reader's device, sends them when the reader says so, and gets back numbers: which
 * sentence goes beside which rule. The words it then shows are its own copy of what the reader wrote, put in as text.
 *
 * What is written stays in the open tab (`sessionStorage`), so that a second trial doesn't mean typing it again, and so do the pairs of
 * numbers that came back, so that a look at another page doesn't lose them. Nothing else is kept.
 * Like page.ts, it is built as a classic script, deferred. It comes after trial.ts.
 */
import { ADDRESS, MAX_CHARACTERS, VERSION, readAnswer } from "../../situation/contract";
import type { Asked, Pair, Reason } from "../../situation/contract";
import { cut } from "../../situation/cut";
import { lookFor } from "../../situation/private";

const KEY = "situation";
/** And, for each trial it was read beside, which sentence went where. */
const PLACED = `${KEY} `;
/** A little longer than the function may take. */
const SECONDS = 65;
/** As many of a rule's own words as its link shows. */
const FIRST_WORDS = 9;

(() => {
  const section = document.querySelector<HTMLElement>(".sit");
  const { nct, sum } = document.querySelector<HTMLElement>(".fresh")?.dataset ?? {};
  // If the rules have changed, trial.ts has put this away already, and it must stay away.
  if (!section || !nct || !sum || document.querySelector(".now:not([hidden])")) return;

  const one = <T extends HTMLElement = HTMLElement>(selector: string) => section.querySelector<T>(selector)!;
  const heading = one("h2");
  const intro = one(".sit-intro");
  const start = one(".sit-start");
  const opener = one<HTMLButtonElement>(".sit-open");
  const form = one<HTMLFormElement>(".sit-form");
  const fields = one(".sit-fields");
  const text = one<HTMLTextAreaElement>("#sit-text");
  const count = one(".sit-count");
  const wipe = one(".sit-wipe");
  const consent = one<HTMLInputElement>("#sit-yes");
  const found = one(".sit-found");
  const go = one<HTMLButtonElement>(".sit-go");
  const state = one(".sit-state");
  const stop = one<HTMLButtonElement>(".sit-stop");
  const result = one(".sit-result");
  const title = heading.textContent;
  const first = opener.textContent;

  /** The cards of the rules the function answers for, by the rule's place in the trial. */
  const cards = new Map(
    [...document.querySelectorAll<HTMLElement>(".card[data-line]")].map((card) => [
      Number(card.dataset.line),
      card,
    ]),
  );

  const make = (tag: string, name: string, words = "") => {
    const element = document.createElement(tag);
    element.className = name;
    element.textContent = words;
    return element;
  };
  /** The reader's own words, as text and never as HTML. */
  const quote = (sentence: string) => {
    const line = make("p", "sit-said");
    line.append(make("q", "", sentence.trim()));
    return line;
  };

  /** What was written before in this tab; null when the browser keeps nothing for the site. */
  function kept(): string | null {
    try {
      return window.sessionStorage.getItem(KEY) ?? "";
    } catch {
      return null;
    }
  }
  function keep(words: string): void {
    try {
      // The numbers count the sentences of the text as it was sent.
      if (words !== kept())
        for (const key of Object.keys(window.sessionStorage))
          if (key.startsWith(PLACED)) window.sessionStorage.removeItem(key);
      if (words === "") window.sessionStorage.removeItem(KEY);
      else window.sessionStorage.setItem(KEY, words);
    } catch {
      // Then a second trial means typing again, and nothing else is lost.
    }
  }

  /** Shows the one line with this name, or none of its kind. */
  function show(kind: "need" | "why" | "after", name: string | null): void {
    for (const line of section!.querySelectorAll<HTMLElement>(`[data-${kind}]`))
      line.hidden = line.dataset[kind] !== name;
  }
  function quiet(): void {
    show("need", null);
    show("why", null);
    show("after", null);
    state.classList.remove("trouble");
    found.hidden = true;
  }
  function trouble(reason: Reason | "failed", after: "still" | "works"): void {
    show("why", section!.querySelector(`[data-why="${reason}"]`) ? reason : "failed");
    show("after", after);
    state.classList.add("trouble");
  }

  function measure(): void {
    count.textContent = count.dataset.count!.replace("#", text.value.length.toLocaleString("en-US"));
    wipe.hidden = text.value === "";
    text.style.height = "auto";
    text.style.height = `${text.scrollHeight + 4}px`;
  }

  /** The part of the panel that is open: the button, the form or the result. */
  function turnTo(part: "start" | "form" | "result"): void {
    start.hidden = part !== "start";
    form.hidden = part !== "form";
    result.hidden = part !== "result";
    intro.hidden = part === "result";
    heading.textContent = part === "result" ? heading.dataset.done! : title;
    // On paper the panel is there only with its result (print.css).
    section!.classList.toggle("sit-done", part === "result");
    if (part === "form") measure();
  }

  /** Takes the reader's words off the cards and the questions. */
  function clean(): void {
    for (const old of document.querySelectorAll(".sit-mine")) old.remove();
    for (const list of section!.querySelectorAll(".sit-list")) list.replaceChildren();
  }

  let asking: AbortController | null = null;
  /** The text the reader chose to send as it is, whatever was found in it. */
  let asItIs: string | null = null;

  function clear(): void {
    const at = form.hidden ? "start" : "form";
    asking?.abort();
    text.value = "";
    keep("");
    asItIs = null;
    consent.checked = false;
    opener.textContent = first;
    quiet();
    clean();
    turnTo(at);
  }

  /** Beside each rule, the sentences that seem to be about it, or a line that nothing seemed to be. */
  function place(sentences: readonly string[], beside: readonly Pair[]): void {
    const { wrote, none, rule } = section!.dataset as Record<string, string>;
    const own = new Map(beside);
    const mine = (name: string, numbers: readonly number[]) => {
      const block = make("div", name);
      block.append(make("p", "sit-wrote", wrote), ...numbers.map((n) => quote(sentences[n - 1]!)));
      return block;
    };

    for (const [line, card] of cards) {
      const numbers = own.get(line);
      card
        .querySelector(".said")!
        .append(numbers ? mine("sit-mine", numbers) : make("p", "sit-mine sit-none", none));
    }
    // The printed questions carry them too. A question can come from several rules.
    for (const item of document.querySelectorAll<HTMLElement>(".questions li")) {
      const lines = [...item.querySelectorAll<HTMLAnchorElement>(".q-from a")].map((link) =>
        Number(document.getElementById(link.hash.slice(1))?.dataset.line),
      );
      const numbers = [...new Set(lines.flatMap((line) => own.get(line) ?? []))].sort((a, b) => a - b);
      if (numbers.length > 0)
        [...item.querySelectorAll(".q-rule")].at(-1)!.after(mine("sit-mine sit-paper", numbers));
    }

    // In the order they were written; the ones that went nowhere stand by themselves, so that no line seems to answer one.
    const loose = one(".sit-loose");
    sentences.forEach((sentence, index) => {
      const item = make("li", "");
      item.append(quote(sentence));
      const links = beside
        .filter(([, numbers]) => numbers.includes(index + 1))
        .map(([line]) => {
          const card = cards.get(line)!;
          const words = [...card.querySelectorAll(".trial p")]
            .map((part) => part.textContent)
            .join(" ")
            .trim()
            .split(/\s+/);
          const link = make("a", "sit-to") as HTMLAnchorElement;
          link.href = `#${card.id}`;
          link.append(
            make("span", "sit-n", rule!.replace("#", card.id.split("-")[1]!)),
            " ",
            make(
              "span",
              "sit-first",
              words.slice(0, FIRST_WORDS).join(" ") + (words.length > FIRST_WORDS ? "\u2026" : ""),
            ),
          );
          return link;
        });
      if (links.length === 0) return loose.append(item);
      const at = make("div", "sit-at");
      at.append(...links);
      item.append(at);
      one(".sit-placed").append(item);
    });
    one(".sit-over").hidden = loose.childElementCount === 0;
  }

  function finish(sentences: readonly string[], beside: readonly Pair[]): void {
    const some = beside.length > 0;
    if (some) place(sentences, beside);
    one(".sit-some").hidden = !some;
    one(".sit-nothing").hidden = some;
    turnTo("result");
  }

  async function ask(sentences: string[], signal: AbortSignal): Promise<ReturnType<typeof readAnswer>> {
    const asked: Asked = { version: VERSION, nct: nct!, sum: sum!, sentences, consent: true };
    const reply = await fetch(ADDRESS, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(asked),
      cache: "no-store",
      signal,
    });
    return readAnswer(await reply.json(), new Set(cards.keys()), sentences.length);
  }

  async function send(): Promise<void> {
    const sentences = cut(text.value);
    const mine = new AbortController();
    asking = mine;
    const timer = setTimeout(() => mine.abort("late"), SECONDS * 1000);
    clean();
    fields.inert = true;
    one(".sit-wait").hidden = false;
    stop.hidden = false;
    stop.focus();
    const answer = await ask(sentences, mine.signal).catch(() => ({ reason: "failed" }) as const);
    clearTimeout(timer);
    asking = null;
    fields.inert = false;
    one(".sit-wait").hidden = true;
    stop.hidden = true;
    // For each time it is sent, the reader says yes again.
    consent.checked = false;
    if (mine.signal.aborted && mine.signal.reason !== "late") return;
    if ("reason" in answer) {
      trouble(answer.reason, "still");
      state.focus();
      return;
    }
    try {
      window.sessionStorage.setItem(PLACED + nct, JSON.stringify({ sum, beside: answer.beside }));
    } catch {
      // Then leaving the page loses the reading, and nothing else.
    }
    finish(sentences, answer.beside);
    heading.focus({ preventScroll: true });
    section!.scrollIntoView();
  }

  function pressed(): void {
    if (asking) return;
    quiet();
    const words = text.value;
    const need = (name: string, at: HTMLElement) => {
      show("need", name);
      at.focus();
    };
    if (words.trim() === "") return need("words", text);
    if (words.length > MAX_CHARACTERS) return need("shorter", text);
    if (!consent.checked) return need("consent", consent);
    const pointed = [...new Set(lookFor(words).map((hit) => hit.words))];
    if (pointed.length > 0 && words !== asItIs) {
      found.querySelector("ul")!.replaceChildren(
        ...pointed.map((hit) => {
          const item = make("li", "");
          item.append(make("q", "", hit));
          return item;
        }),
      );
      found.hidden = false;
      found.focus();
      return;
    }
    void send();
  }

  /** Asked when the reader opens the box, so that nobody writes for ten minutes and then learns that it is closed. */
  async function isOpen(): Promise<void> {
    const before = text.value;
    try {
      const reply = await fetch(ADDRESS, { cache: "no-store" });
      const { reason } = (await reply.json()) as { reason?: Reason };
      if (asking || (reason !== "off" && reason !== "day" && reason !== "month")) return;
      // Whoever has begun to write keeps their words in sight.
      const writing = text.value !== before;
      fields.hidden = !writing;
      trouble(reason, writing ? "still" : "works");
    } catch {
      // No answer to this says nothing about the next one. The button will tell.
    }
  }

  opener.addEventListener("click", () => {
    turnTo("form");
    // Not to the text box: on a phone its keyboard would cover what to leave out.
    form.focus();
    void isOpen();
  });
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    pressed();
  });
  text.addEventListener("input", () => {
    keep(text.value);
    quiet();
    measure();
  });
  consent.addEventListener("change", () => show("need", null));
  one(".sit-as-is").addEventListener("click", () => {
    asItIs = text.value;
    pressed();
  });
  stop.addEventListener("click", () => {
    asking?.abort();
    fields.inert = false;
    go.focus();
  });
  one(".sit-change").addEventListener("click", () => {
    turnTo("form");
    text.focus();
  });
  for (const button of section.querySelectorAll<HTMLElement>(".sit-clear"))
    button.addEventListener("click", () => {
      clear();
      (form.hidden ? opener : text).focus();
    });

  /** What was written on another trial's page of this tab, or that it was cleared there. */
  function fromTab(): void {
    const words = kept();
    if (words === null || words === text.value) return;
    if (words === "") clear();
    else text.value = words;
    if (words !== "") opener.textContent = opener.dataset.again!;
    if (!form.hidden) measure();
  }
  window.addEventListener("pageshow", (event) => {
    if (event.persisted) fromTab();
  });
  fromTab();

  /** A reading of this very text that was made here before the reader went to another page. It is held to the same check. */
  function again(): void {
    try {
      const saved = JSON.parse(window.sessionStorage.getItem(PLACED + nct) ?? "null") as {
        sum: string;
        beside: unknown;
      } | null;
      if (saved === null || saved.sum !== sum || text.value === "") return;
      const sentences = cut(text.value);
      const answer = readAnswer(
        { version: VERSION, beside: saved.beside },
        new Set(cards.keys()),
        sentences.length,
      );
      if ("beside" in answer) finish(sentences, answer.beside);
    } catch {
      // Nothing usable was kept.
    }
  }
  again();

  section.hidden = false;
  for (const entry of document.querySelectorAll<HTMLElement>(".on-page [data-own]")) entry.hidden = false;
})();
