/**
 * What the home page hands to its script (Phase 6.5 IMPLEMENTATION doc section 5): the words, in a `<template>` where every check
 * of the site's words reads them, and in one attribute the cancers and which trials have a page here. All of it is in the page,
 * so the search asks ClinicalTrials.gov and nobody else.
 */
import type { Cancer, Cancers, Group } from "./cancers";

/** Every sentence and label of the results, by its key in copy.json. */
export const FOUND_WORDS = [
  "found-search",
  "found-age",
  "found-change",
  "found-asking-heading",
  "found-asking",
  "found-heading-none",
  "found-heading-one",
  "found-heading-many",
  "found-none",
  "found-one",
  "found-many",
  "found-ages",
  "found-ages-babies",
  "found-adults-one",
  "found-adults-many",
  "found-abroad",
  "found-abroad-link",
  "found-not-advice",
  "found-live",
  "found-order",
  "place-here",
  "place-none",
  "place-others",
  "place-all",
  "group-treats",
  "group-others",
  "group-others-what",
  "row-place",
  "row-places-state",
  "row-places-states",
  "row-more",
  "row-facts",
  "stage-lead",
  "row-stage-title",
  "row-stage-full",
  "stage-both",
  "row-stage-silent",
  "row-stage-rules",
  "row-stage-whole",
  "row-stage-none",
  "have-words",
  "have-rules",
  "have-whole",
  "have-none",
  "have-adults",
  "adults-heading",
  "adults-words",
  "wide-heading",
  "wide-words",
  "wide-blood",
  "wide-lymphoma",
  "wide-brain",
  "wide-bone-soft",
  "wide-solid",
  "wide-none",
  "set-aside-heading",
  "set-aside-lead",
  "set-aside-ages",
  "set-aside-places",
  "set-aside-names",
  "set-aside-unread",
  "miss-lead",
  "miss-words",
  "nci-search",
  "trouble-heading",
  "trouble-words",
  "trouble-again",
  "trouble-live",
  "other-heading",
  "other-words",
  "other-live",
  "kind-treats",
  "kind-watches",
  "kind-other",
  "ages-range",
  "ages-from",
  "ages-to",
  "ages-any",
  "talk-call",
] as const;
export type FoundWord = (typeof FOUND_WORDS)[number];

/** How a trial's page here shows its rules: with plain words, without, or whole. */
export type Form = "words" | "rules" | "whole";

export interface Handover {
  groups: readonly Pick<Group, "id" | "wide" | "wide_search">[];
  cancers: readonly Pick<Cancer, "id" | "group" | "search" | "names" | "exact">[];
  /** The digits of the trials' numbers, with a space between. */
  pages: Readonly<Record<Form, string>>;
  /** The same digits, of the trials with a rule that speaks of a cancer just found or one that came back. */
  speak: string;
}

const digitsOf = (trials: readonly string[]) => trials.map((nct) => nct.slice("NCT".length)).join(" ");

export function handOver(
  { groups, cancers }: Cancers,
  forms: ReadonlyMap<string, Form>,
  speak: readonly string[],
): Handover {
  const digits = (form: Form) => digitsOf([...forms].flatMap(([nct, its]) => (its === form ? [nct] : [])));
  return {
    groups: groups.map(({ id, wide, wide_search }) => ({ id, wide, wide_search })),
    cancers: cancers.map(({ id, group, search, names, exact }) => ({ id, group, search, names, exact })),
    pages: { words: digits("words"), rules: digits("rules"), whole: digits("whole") },
    speak: digitsOf(speak),
  };
}
