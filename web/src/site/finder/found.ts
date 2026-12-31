/**
 * The results, as elements of the page (Phase 6.5 IMPLEMENTATION doc section 5.5). Whatever comes from ClinicalTrials.gov is put in
 * as text, never as HTML. Every word of the site's own comes from the page's template (handover.ts).
 */
import { NCI } from "../contacts";
import { STAGE_ID, finderPath } from "../routes";
import { agesOf, kindOf } from "./facts";
import type { Form, FoundWord } from "./handover";
import { adultsOnly, statesOf, treats } from "./rules";
import type { Study } from "./rules";
import { byKind } from "./sort";
import type { ByPlace, Found, Sorted } from "./sort";
import { quoted, titleSays } from "./stage";

export type Tell = (key: FoundWord, values?: Readonly<Record<string, string>>) => string;

export interface Drawing {
  tell: Tell;
  /** The trials with a page here. */
  forms: ReadonlyMap<string, Form>;
  /** Those with a rule that speaks of a cancer just found or one that came back. */
  speak: ReadonlySet<string>;
  /** The state chosen, or null. */
  state: string | null;
  /** The sections the reader had open, by id, when they went to read a trial. */
  open: ReadonlySet<string>;
}

type Part = Node | string | null | false;

export function make<K extends keyof HTMLElementTagNameMap>(
  tag: K,
  name: string,
  ...parts: Part[]
): HTMLElementTagNameMap[K] {
  const made = document.createElement(tag);
  if (name !== "") made.className = name;
  made.append(...parts.filter((part) => part !== null && part !== false));
  return made;
}

export function link(name: string, address: string, ...parts: Part[]): HTMLAnchorElement {
  const made = make("a", name, ...parts);
  made.href = address;
  return made;
}

export function button(name: string, words: string, press: () => void): HTMLButtonElement {
  const made = make("button", name, words);
  made.type = "button";
  made.addEventListener("click", press);
  return made;
}

/** A heading as deep in the page as it is in the results: the results' own is the second. */
const heading = (level: number, name: string, ...parts: Part[]) =>
  make(`h${Math.min(level, 6)}` as "h3", name, ...parts);

export const recordOf = (nct: string): string => `https://clinicaltrials.gov/study/${nct}`;

/** A section that starts closed. Its id is how it is found open again. */
export function fold(
  { open }: Drawing,
  id: string,
  level: number,
  words: string,
  ...parts: Part[]
): HTMLDetailsElement {
  const made = make(
    "details",
    "closed",
    make("summary", "", heading(level, "", words)),
    make("div", "in", ...parts),
  );
  made.dataset.fold = id;
  made.open = open.has(id);
  return made;
}

/** Up to two of a trial's places in the state chosen, by name; elsewhere only how many there are. */
function whereOf({ tell, state }: Drawing, study: Study): string {
  const nameOf = (parts: readonly (string | null)[]) => parts.filter((part) => part !== null).join(", ");
  const here = state === null ? [] : study.places.filter((place) => place.state === state);
  if (state !== null && here.length > 0) {
    const named = here.slice(0, 2).map(({ facility, city }) => nameOf([facility, city]));
    const more = here.length - named.length;
    return [...named, ...(more > 0 ? [tell("row-more", { count: String(more), state })] : [])].join("; ");
  }
  const [first] = study.places;
  if (study.places.length === 1 && first !== undefined)
    return tell("row-place", { place: nameOf([first.facility, first.city, first.state]) });
  const states = statesOf(study);
  const count = String(study.places.length);
  return states.length === 1
    ? tell("row-places-state", { count, state: states[0]! })
    : tell("row-places-states", { count, states: String(states.length) });
}

/** Whether the trial is for a cancer just found or one that came back, in its title's words, or where its rules say. */
function stageOf({ tell, forms, speak }: Drawing, study: Study): HTMLParagraphElement | null {
  const line = (...parts: Part[]) => make("p", "stage", ...parts);
  const { words, full, both } = titleSays(study);
  if (words.length > 0)
    return line(
      tell(full ? "row-stage-full" : "row-stage-title", { words: quoted(words) }),
      both && ` ${tell("stage-both")}`,
    );
  // Of a trial with no page here only the titles were read, so there is nothing to say of its rules.
  const form = forms.get(study.nct);
  if (form === undefined) return null;
  if (speak.has(study.nct)) {
    const rules = link("", `${finderPath(study.nct)}#${STAGE_ID}`, tell("row-stage-rules"));
    rules.setAttribute("aria-label", `${tell("row-stage-rules")}: ${study.title}`);
    return line(tell("row-stage-silent"), " ", rules);
  }
  return treats(study) ? line(tell(form === "whole" ? "row-stage-whole" : "row-stage-none")) : null;
}

function row(drawing: Drawing, study: Study): HTMLLIElement {
  const { tell, forms } = drawing;
  const form = forms.get(study.nct);
  const have =
    form !== undefined ? (`have-${form}` as const) : adultsOnly(study) ? "have-adults" : "have-none";
  const [ages, values] = agesOf(study);
  return make(
    "li",
    "",
    make(
      "p",
      "title",
      link("", form === undefined ? recordOf(study.nct) : finderPath(study.nct), study.title),
    ),
    stageOf(drawing, study),
    make("p", "", whereOf(drawing, study)),
    make(
      "p",
      "soft",
      tell("row-facts", {
        ages: tell(ages as FoundWord, values),
        kind: tell(kindOf(study) as FoundWord),
      }),
    ),
    make("p", form === "words" ? "have" : "soft", tell(have)),
  );
}

function kinds(drawing: Drawing, studies: readonly Study[], level: number): Node[] {
  const { tell } = drawing;
  const [treat, others] = byKind(studies);
  const listOf = (some: readonly Study[]) => make("ul", "found", ...some.map((study) => row(drawing, study)));
  const count = (some: readonly Study[]) => ({ count: String(some.length) });
  return [
    ...(treat.length > 0 ? [heading(level, "kind", tell("group-treats", count(treat))), listOf(treat)] : []),
    ...(others.length > 0
      ? [
          heading(level, "kind", tell("group-others", count(others))),
          make("p", "soft", tell("group-others-what")),
          listOf(others),
        ]
      : []),
  ];
}

/** The state chosen first, and the other states folded below it: on a phone they made the page five times as long. */
export function places(drawing: Drawing, { here, elsewhere }: ByPlace, id: string, level: number): Node[] {
  const { tell, state } = drawing;
  const count = String(elsewhere.length);
  return [
    ...(here.length > 0 && state !== null
      ? [
          heading(level, "place", tell("place-here", { state, count: String(here.length) })),
          ...kinds(drawing, here, level + 1),
        ]
      : []),
    ...(elsewhere.length === 0
      ? []
      : here.length > 0
        ? [fold(drawing, id, level, tell("place-others", { count }), ...kinds(drawing, elsewhere, level + 1))]
        : [
            heading(level, "place", tell(state === null ? "place-all" : "place-others", { count })),
            ...kinds(drawing, elsewhere, level + 1),
          ]),
  ];
}

const size = ({ here, elsewhere }: ByPlace) => here.length + elsewhere.length;

export function adults(drawing: Drawing, { adults: found }: Sorted, id: string, level: number): Node[] {
  if (size(found) === 0) return [];
  const { tell } = drawing;
  return [
    fold(
      drawing,
      id,
      level,
      tell("adults-heading", { count: String(size(found)) }),
      make("p", "lead", tell("adults-words")),
      ...places(drawing, found, `${id}-others`, level + 1),
    ),
  ];
}

/** What ClinicalTrials.gov returned and the list above does not have, each trial with its reason. */
export function setAside(
  drawing: Drawing,
  { aside }: Found,
  unread: readonly string[],
): HTMLDetailsElement | null {
  const { tell } = drawing;
  const count = aside.ages.length + aside.places.length + aside.names.length + unread.length;
  if (count === 0) return null;
  const group = (key: FoundWord, trials: readonly [nct: string, words: string, after?: string][]) =>
    trials.length === 0
      ? []
      : [
          heading(4, "kind", tell(key, { count: String(trials.length) })),
          make(
            "ul",
            "reason",
            ...trials.map(([nct, words, after]) =>
              make("li", "", link("", recordOf(nct), words), after !== undefined && make("p", "soft", after)),
            ),
          ),
        ];
  const titled = ({ nct, title }: Study): [string, string] => [nct, title];
  const aged = (study: Study): [string, string, string] => {
    const [key, values] = agesOf(study);
    return [study.nct, study.title, tell(key as FoundWord, values)];
  };
  return fold(
    drawing,
    "aside",
    3,
    tell("set-aside-heading", { count: String(count) }),
    make("p", "lead", tell("set-aside-lead")),
    ...group("set-aside-ages", aside.ages.map(aged)),
    ...group("set-aside-places", aside.places.map(titled)),
    ...group("set-aside-names", aside.names.map(titled)),
    ...group(
      "set-aside-unread",
      unread.map((nct) => [nct, nct]),
    ),
  );
}

/** Whom to call instead: at the end of every list, and wherever there is none. */
export const nci = ({ tell }: Drawing): Node[] => [
  make("p", "", tell("nci-search")),
  make("p", "", link("big-link", NCI.dial, tell("talk-call", { phone: NCI.phone }))),
];

/** What stands where a list would, when it did not load: never an empty list. */
export function trouble(drawing: Drawing, live: string, again: () => void): HTMLDivElement {
  const { tell } = drawing;
  return make(
    "div",
    "trouble",
    make("p", "", tell("trouble-words")),
    make("p", "", button("button", tell("trouble-again"), again)),
    make("p", "", link("big-link", live, tell("trouble-live"))),
    ...nci(drawing),
  );
}
