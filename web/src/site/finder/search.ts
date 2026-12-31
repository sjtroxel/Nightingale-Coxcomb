/**
 * The home page's script (Phase 6.5 IMPLEMENTATION doc section 5): the search, and its results, which take the page over (section
 * 13.3 item 7). The three choices stay on the device, in the browser's own history of this tab and nowhere else: not in the
 * address, not in storage, and not in what is asked (ask.ts). So the browser's Back brings the results back, by asking again.
 *
 * Like page.ts, it is built as a classic script, deferred.
 */
import { askFor, askForGroup, liveList } from "./ask";
import type { Answer } from "./ask";
import type { Cancer, Group } from "./cancers";
import { adults, button, fold, link, make, nci, places, setAside, trouble } from "./found";
import type { Drawing, Tell } from "./found";
import type { Form, FoundWord, Handover } from "./handover";
import { ABROAD } from "./states";
import { sortFound, sortWider } from "./sort";

/** What this tab's history remembers of an entry. */
interface Kept {
  view: "search" | "results";
  cancer: string;
  age: string;
  state: string;
  /** Where the reader was when they went to read a trial: how far down, what was open, and the trial. */
  y?: number;
  open?: string[];
  at?: string;
}

(() => {
  const form = document.querySelector<HTMLFormElement>("#finder");
  const results = document.querySelector<HTMLElement>("#results");
  const band = document.querySelector<HTMLElement>(".band");
  const notice = document.querySelector<HTMLElement>(".notice");
  const template = document.querySelector<HTMLTemplateElement>("#found-words");
  if (!form || !results || !band || !notice || !template) return;

  const [cancerBox, ageBox, stateBox] = ["cancer", "age", "state"].map((id) =>
    form.querySelector<HTMLSelectElement>(`#${id}`),
  ) as [HTMLSelectElement, HTMLSelectElement, HTMLSelectElement];
  const { cancers, groups, pages, speak } = JSON.parse(results.dataset.finder!) as Handover;
  const forms = new Map(
    Object.entries(pages).flatMap(([its, digits]) =>
      digits === "" ? [] : digits.split(" ").map((one): [string, Form] => [`NCT${one}`, its as Form]),
    ),
  );
  const speaking = new Set(speak.split(" ").map((one) => `NCT${one}`));
  const words = new Map(
    [...template.content.querySelectorAll<HTMLElement>("[data-key]")].map((line) => [
      line.dataset.key,
      line.textContent!,
    ]),
  );
  const tell: Tell = (key, values = {}) =>
    words.get(key)!.replace(/\{(\w+)\}/g, (_whole, name: string) => values[name]!);

  const showing = () => document.body.classList.contains("showing");
  /** Stops what is being asked for, and marks anything still to come from it as not wanted. */
  let current = new AbortController();
  let wideLoaded: Promise<void> | null = null;

  function heading(text: string): HTMLHeadingElement {
    const made = make("h2", "", text);
    made.id = "results-h";
    made.tabIndex = -1;
    return made;
  }

  /** Puts these in the results. A reader who has already moved on to something else keeps their place. */
  function draw(focus: boolean, ...parts: (Node | null)[]): void {
    const free = document.activeElement === document.body || results!.contains(document.activeElement);
    results!.replaceChildren(...parts.filter((part) => part !== null));
    if (focus && free) results!.querySelector<HTMLElement>("#results-h")?.focus({ preventScroll: true });
  }

  const noticeAgain = () => notice.cloneNode(true);

  function drawBand({ cancer, age, state }: Kept): void {
    const wordsOf = (box: HTMLSelectElement, value: string) =>
      [...box.options].find((option) => option.value === value)!.text;
    const years = age === "0" ? wordsOf(ageBox, age) : tell("found-age", { age });
    band!.replaceChildren(
      make(
        "p",
        "",
        make("span", "", tell("found-search")),
        make("strong", "", wordsOf(cancerBox, cancer)),
        make("span", "", `${years}. ${wordsOf(stateBox, state)}.`),
      ),
      button("", tell("found-change"), () => history.back()),
    );
  }

  /** The wider list is a search of its own, and is asked for only when the reader opens it. */
  function wider(drawing: Drawing, cancer: Cancer, group: Group, age: number): HTMLDetailsElement {
    const { signal } = current;
    const inside = make("div", "");
    const box = fold(
      drawing,
      "wide",
      3,
      tell("wide-heading"),
      make("p", "lead", tell("wide-words", { groups: tell(`wide-${group.id}` as FoundWord) })),
      inside,
    );
    async function load(): Promise<void> {
      const wait = make("p", "soft", tell("found-asking"));
      wait.setAttribute("role", "status");
      inside.replaceChildren(wait);
      let answer: Answer;
      try {
        answer = await askForGroup(group.wide_search, age, signal);
      } catch {
        if (signal.aborted) return;
        const again = () => {
          wideLoaded = load();
          box.querySelector("summary")!.focus();
        };
        inside.replaceChildren(trouble(drawing, liveList(group.wide_search, age), again));
        return;
      }
      if (signal.aborted) return;
      const found = sortWider(answer.studies, cancer, group, age, drawing.state);
      const lists = [
        ...places(drawing, found.young, "wide-others", 4),
        ...adults(drawing, found, "wide-adults", 4),
      ];
      inside.replaceChildren(...(lists.length > 0 ? lists : [make("p", "", tell("wide-none"))]));
    }
    const start = () => {
      if (box.open) wideLoaded ??= load();
    };
    box.addEventListener("toggle", start);
    start();
    return box;
  }

  async function show(kept: Kept, fresh: boolean): Promise<void> {
    current.abort();
    current = new AbortController();
    wideLoaded = null;
    const { signal } = current;
    const age = Number(kept.age);
    const abroad = kept.state === ABROAD;
    const state = abroad || kept.state === "" ? null : kept.state;
    const drawing: Drawing = { tell, forms, speak: speaking, state, open: new Set(fresh ? [] : kept.open) };

    document.body.classList.add("showing");
    results!.hidden = band!.hidden = false;
    drawBand(kept);
    if (fresh) {
      window.scrollTo(0, 0);
      // The button just pressed is put away now, and would keep the focus from the heading for a moment more.
      (document.activeElement as HTMLElement | null)?.blur();
    }

    const cancer = cancers.find(({ id }) => id === kept.cancer) as Cancer | undefined;
    if (cancer === undefined) {
      draw(
        fresh,
        heading(tell("other-heading")),
        make("p", "lead", tell("other-words")),
        ...nci(drawing),
        make("p", "", link("big-link", liveList("childhood cancer", age, abroad), tell("other-live"))),
        noticeAgain(),
      );
      return;
    }
    const group = groups.find(({ id }) => id === cancer.group) as Group;

    const wait = make("p", "soft", tell("found-asking"));
    wait.setAttribute("role", "status");
    draw(fresh, heading(tell("found-asking-heading")), wait);
    let answer: Awaited<ReturnType<typeof askFor>>;
    try {
      answer = await askFor(cancer.search, age, signal);
    } catch {
      if (signal.aborted) return;
      draw(
        true,
        heading(tell("trouble-heading")),
        trouble(drawing, liveList(cancer.search, age, abroad), () => void show(kept, true)),
        noticeAgain(),
      );
      return;
    }
    if (signal.aborted) return;

    const found = sortFound(answer.studies, cancer, age, state);
    const { count } = found;
    const many = (key: "found" | "found-heading") =>
      `${key}-${count === 0 ? "none" : count === 1 ? "one" : "many"}` as FoundWord;
    const old = found.adults.here.length + found.adults.elsewhere.length;
    const ages = age === 0 ? tell("found-ages-babies") : tell("found-ages", { age: String(age) });
    const day = new Date(`${answer.processed}Z`).toLocaleDateString("en-US", {
      dateStyle: "long",
      timeZone: "UTC",
    });
    const nowhere =
      state !== null && count > 0 && found.young.here.length + found.adults.here.length === 0
        ? make("p", "lead", tell("place-none", { state }))
        : null;
    draw(
      true,
      heading(tell(many("found-heading"), { count: String(count) })),
      make(
        "p",
        "lead",
        tell(many("found"), { count: String(count), ages }),
        old > 0 && ` ${tell(old === 1 ? "found-adults-one" : "found-adults-many", { count: String(old) })}`,
      ),
      abroad
        ? make(
            "p",
            "lead",
            make("strong", "", tell("found-abroad")),
            " ",
            link("", liveList(cancer.search, age, true), tell("found-abroad-link")),
          )
        : null,
      noticeAgain(),
      count > 0 ? make("p", "lead", tell("found-not-advice")) : null,
      make("p", "", link("big-link", liveList(cancer.search, age), tell("found-live"))),
      count > 0 ? make("p", "lead", tell("stage-lead")) : null,
      nowhere,
      ...places(drawing, found.young, "others", 3),
      ...adults(drawing, found, "adults", 3),
      count > 0 ? make("p", "soft order", tell("found-order", { day })) : null,
      wider(drawing, cancer, group, age),
      setAside(drawing, found, answer.unread),
      make(
        "div",
        "missed",
        make("p", "", make("strong", "", tell("miss-lead")), ` ${tell("miss-words")}`),
        ...nci(drawing),
      ),
    );
    if (fresh || kept.y === undefined) return;
    // The reader is back from a trial: to where they were, once all that was open is there again.
    await wideLoaded;
    if (signal.aborted) return;
    window.scrollTo(0, kept.y);
    [...results!.querySelectorAll("a")]
      .find((one) => one.getAttribute("href") === kept.at)
      ?.focus({ preventScroll: true });
  }

  function putAway(): void {
    current.abort();
    document.body.classList.remove("showing");
    results!.hidden = band!.hidden = true;
    results!.replaceChildren();
  }

  /** The entry's own choices, if they are choices this page has: a newer page may have left one out. */
  function keptIn(state: unknown): Kept | null {
    const kept = state as Kept | null;
    if (kept?.view !== "search" && kept?.view !== "results") return null;
    const has = (box: HTMLSelectElement, value: string) =>
      [...box.options].some((option) => option.value === value);
    const known =
      has(cancerBox, kept.cancer) &&
      has(ageBox, kept.age) &&
      has(stateBox, kept.state) &&
      kept.cancer &&
      kept.age;
    return known ? kept : null;
  }

  function choose({ cancer, age, state }: Kept): void {
    [cancerBox.value, ageBox.value, stateBox.value] = [cancer, age, state];
  }

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const chosen = { cancer: cancerBox.value, age: ageBox.value, state: stateBox.value };
    const kept: Kept = { ...chosen, view: "results" };
    history.replaceState({ ...chosen, view: "search" } satisfies Kept, "");
    history.pushState(kept, "");
    void show(kept, true);
  });

  window.addEventListener("popstate", (event) => {
    const kept = keptIn(event.state);
    if (kept !== null) choose(kept);
    if (kept?.view === "results") {
      void show(kept, false);
      return;
    }
    if (!showing()) return;
    putAway();
    if (kept !== null) {
      document.querySelector("#find")!.scrollIntoView();
      cancerBox.focus({ preventScroll: true });
    }
    // A link in the header to a part of this page, which was put away when the browser looked for it.
    else if (location.hash !== "") document.getElementById(location.hash.slice(1))?.scrollIntoView();
  });

  // With the results showing, "Skip to content" means the results, and must not leave them.
  document.querySelector(".skip")?.addEventListener("click", (event) => {
    if (!showing()) return;
    event.preventDefault();
    results.querySelector<HTMLElement>("#results-h")?.focus();
  });

  // Where the reader was, kept in this tab's history for when they come back from a trial.
  window.addEventListener("pagehide", () => {
    const kept = keptIn(history.state);
    if (!showing() || kept === null) return;
    const open = [...results.querySelectorAll<HTMLElement>("details[open]")].map((one) => one.dataset.fold!);
    const at = document.activeElement?.closest("#results a")?.getAttribute("href") ?? undefined;
    const place: Kept = { ...kept, y: window.scrollY, open, ...(at === undefined ? {} : { at }) };
    history.replaceState(place, "");
  });

  form.hidden = false;
  const kept = keptIn(history.state);
  if (kept !== null) choose(kept);
  if (kept?.view === "results") void show(kept, false);
})();
