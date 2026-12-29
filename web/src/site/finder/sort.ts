/**
 * Which list each trial goes on (Phase 6.5 IMPLEMENTATION doc section 5.5), by the rules in rules.ts and nothing else. Every trial
 * that ClinicalTrials.gov returned is on exactly one. Within a list the order is that of the trials' numbers, which says
 * nothing about them.
 */
import type { Cancer, Group } from "./cancers";
import { adultsOnly, names, namesGroup, takesAge, treats } from "./rules";
import type { Study } from "./rules";

/** One list, by place: the state chosen, if any trial has a place there, and everywhere else. */
export interface ByPlace {
  here: Study[];
  elsewhere: Study[];
}

export interface Sorted {
  /** Trials that take people under 18. */
  young: ByPlace;
  /** Trials only for people 18 and older, which this site has no page for. */
  adults: ByPlace;
}

export interface Found extends Sorted {
  /** How many are in `young` and `adults` together. */
  count: number;
  aside: { ages: Study[]; places: Study[]; names: Study[] };
}

const inOrder = (studies: readonly Study[]): Study[] => [...studies].sort((a, b) => (a.nct < b.nct ? -1 : 1));

export const isIn = (study: Study, state: string): boolean =>
  study.places.some((place) => place.state === state);

function byPlace(studies: readonly Study[], state: string | null): ByPlace {
  const isHere = (study: Study) => state !== null && isIn(study, state);
  return { here: studies.filter(isHere), elsewhere: studies.filter((study) => !isHere(study)) };
}

function sorted(studies: readonly Study[], state: string | null): Sorted {
  return {
    young: byPlace(
      studies.filter((study) => !adultsOnly(study)),
      state,
    ),
    adults: byPlace(studies.filter(adultsOnly), state),
  };
}

/** `state` is null when the reader chose none, or another country. */
export function sortFound(
  studies: readonly Study[],
  cancer: Cancer,
  age: number,
  state: string | null,
): Found {
  const all = inOrder(studies);
  const named = all.filter((study) => names(study, cancer));
  const right = named.filter((study) => takesAge(study, age));
  const listed = right.filter((study) => study.places.length > 0);
  return {
    ...sorted(listed, state),
    count: listed.length,
    aside: {
      ages: named.filter((study) => !takesAge(study, age)),
      places: right.filter((study) => study.places.length === 0),
      names: all.filter((study) => !names(study, cancer)),
    },
  };
}

/** The trials that name the wider group and not the cancer. Those that name neither are not shown again. */
export function sortWider(
  studies: readonly Study[],
  cancer: Cancer,
  group: Group,
  age: number,
  state: string | null,
): Sorted {
  const wider = inOrder(studies).filter(
    (study) =>
      !names(study, cancer) && namesGroup(study, group) && takesAge(study, age) && study.places.length > 0,
  );
  return sorted(wider, state);
}

/** Studies that test a treatment, then the others. */
export const byKind = (studies: readonly Study[]): [Study[], Study[]] => [
  studies.filter(treats),
  studies.filter((study) => !treats(study)),
];
