/**
 * What a story page shows, worked out from the committed files (Phase 6 Part A IMPLEMENTATION doc sections 6.2 and 14.1):
 * the story in paragraphs, the live search, the eight trials that were drawn, and the trials set aside. Nothing here
 * ranks a trial or counts a label.
 */
import type { StoryId } from "./drawings";
import type { Sample, Selection, Study } from "./read/selection";
import type { Story } from "./read/stories";

interface Telling {
  /** The cancer, as the search asked for it and as the page names it. */
  cancer: string;
  /** The first sentence of each paragraph. The breaks are for reading; no word of a story changes. */
  paragraphs: readonly number[];
}

export const TELLINGS: Record<StoryId, Telling> = {
  all: { cancer: "acute lymphoblastic leukemia", paragraphs: [0, 2, 6, 9, 12] },
  medullo: { cancer: "medulloblastoma", paragraphs: [0, 3, 7, 11] },
  osteo: { cancer: "osteosarcoma", paragraphs: [0, 3, 5, 9, 12] },
  nb: { cancer: "neuroblastoma", paragraphs: [0, 3, 5, 9, 12] },
};

/**
 * Where a page says the child's name and the frozen story says "she" or "he" (his, 2026-12-26: a parent would use the name more
 * than once). By sentence: the frozen words, then the words shown. Only the page changes: the models read the frozen story, which
 * stays as it is, and the sentences keep their numbers. A test holds that nothing but a name differs.
 */
const NAMED: Record<StoryId, Readonly<Record<number, readonly [string, string]>>> = {
  all: {
    2: ["she just wasn't", "Nora just wasn't"],
    9: ["She's in", "Nora is in"],
    13: ["Her brother", "Nora's brother"],
  },
  medullo: {
    2: ["He started", "Sam started"],
    7: ["hard on him", "hard on Sam"],
    13: ["When he has", "When Sam has"],
  },
  osteo: {
    3: ["She had an X-ray", "Jess had an X-ray"],
    9: ["She has been", "Jess has been"],
    12: ["She plays", "Jess plays"],
  },
  nb: {
    5: ["Her first treatment", "Lily's first treatment"],
    10: ["Her team", "Lily's team"],
    14: ["She loves", "Lily loves"],
  },
};

/** The frozen story as every page shows it. */
export function asShown(id: StoryId, story: Story): Story {
  const sentences = [...story.sentences];
  for (const [position, [frozen, shown]] of Object.entries(NAMED[id])) {
    const parts = sentences[Number(position)]?.split(frozen) ?? [];
    if (parts.length !== 2)
      throw new Error(`sentence ${position} of story "${id}" is not the one a name goes in`);
    sentences[Number(position)] = parts.join(shown);
  }
  return { ...story, sentences, text: sentences.join(" ") };
}

/**
 * What the home page quotes of each story, by sentence: how the child is doing, and the thing in the drawing (he kept these on
 * 2026-12-25, section 14.1). Whole sentences only, with an ellipsis where some are skipped.
 */
const BLURBS: Record<StoryId, readonly number[]> = {
  all: [12, 13],
  medullo: [10, 13],
  osteo: [10, 12],
  nb: [12, 14],
};

export function blurbOf(id: StoryId, shown: Story): string {
  return BLURBS[id]
    .map((position, index, all) => {
      const sentence = shown.sentences[position];
      if (sentence === undefined) throw new Error(`story "${id}" has no sentence ${position}`);
      const skipped = index > 0 && position !== all[index - 1]! + 1;
      return skipped ? `\u2026 ${sentence}` : sentence;
    })
    .join(" ");
}

/** The page's heading says eight in words. */
export const SAMPLED = 8;

export function paragraphsOf(story: Story, starts: readonly number[]): string[] {
  const inOrder = starts.every((start, index) => index === 0 || start > starts[index - 1]!);
  if (starts[0] !== 0 || !inOrder || starts.at(-1)! >= story.sentences.length)
    throw new Error(`the paragraphs of story "${story.id}" do not fit its sentences`);
  return starts.map((start, index) => story.sentences.slice(start, starts[index + 1]).join(" "));
}

/** ClinicalTrials.gov's own search for recruiting studies: the form he checked in a browser on 2026-12-21. */
export function liveSearch(cancer: string): string {
  return `https://clinicaltrials.gov/search?cond=${encodeURIComponent(cancer)}&aggFilters=status:rec`;
}

export interface SetAside {
  /** The check that set these aside first, 1 to 4. */
  rule: number;
  studies: Study[];
}

export interface StoryTrials {
  fetched: number;
  passed: number;
  setAside: number;
  /** The drawn trials, in the order of their ID numbers. */
  drawn: Study[];
  /** Each trial set aside, once, under its first reason. */
  groups: SetAside[];
}

export function trialsOf(selection: Selection, sample: Sample): StoryTrials {
  const { counts, studies } = selection;
  const stop = (what: string) => new Error(`the trials of story "${selection.storyId}": ${what}`);
  const byNct = new Map(studies.map((study) => [study.nct, study]));
  const drawn = sample.sampled.map((nct) => {
    const study = byNct.get(nct);
    if (study === undefined || !study.passed) throw stop(`${nct} was drawn and did not pass`);
    return study;
  });
  if (drawn.length !== SAMPLED) throw stop(`${drawn.length} were drawn, not ${SAMPLED}`);
  if (sample.sampled.some((nct, index) => index > 0 && nct <= sample.sampled[index - 1]!))
    throw stop("the drawn ones are not in the order of their ID numbers");

  const aside = studies.filter((study) => !study.passed);
  const groups = [1, 2, 3, 4].map((rule) => ({
    rule,
    studies: aside.filter((study) => study.reasons[0]?.rule === rule),
  }));
  const grouped = groups.reduce((sum, group) => sum + group.studies.length, 0);
  if (grouped !== aside.length) throw stop("one was set aside for no known reason");
  if (
    aside.length !== counts.setAside ||
    studies.length !== counts.fetched ||
    studies.length - aside.length !== counts.passed ||
    sample.passed !== counts.passed
  )
    throw stop("the counts do not agree with the list");
  return { ...counts, drawn, groups: groups.filter((group) => group.studies.length > 0) };
}
