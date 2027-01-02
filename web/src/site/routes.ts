/**
 * Every address the site has, in one place (Phase 6 Part A IMPLEMENTATION doc section 4): the build, the tests and
 * every link read it, and no other file writes an address by hand. The 32 trials are the sampled ones, handed in from
 * `demo/sample/`, never typed here.
 */
import type { StoryId } from "./drawings";

export interface StoryPage {
  id: StoryId;
  slug: string;
  name: string;
  age: string;
}

/** The four made-up stories, in the site's order. */
export const STORIES: readonly StoryPage[] = [
  { id: "all", slug: "nora", name: "Nora", age: "four" },
  { id: "medullo", slug: "sam", name: "Sam", age: "nine" },
  { id: "osteo", slug: "jess", name: "Jess", age: "fifteen" },
  { id: "nb", slug: "lily", name: "Lily", age: "six" },
];

/** Where the site is served. A shared link's picture needs a whole address; nothing else names the host. */
export const ORIGIN = "https://nightingale-coxcomb.vercel.app";

export const HOME = "/";
export const HELP = "/help/";
export const ABOUT = "/about/";
export const PRIVACY = "/privacy/";
/** What the test of five AI setups found: for a reader who came for that, one link from home (Phase 6 Part B). */
export const RESULTS = "/results/";
/** How that test was run, in enough detail to run it again, with every limit. */
export const METHODS = "/methods/";
/** How this site's own words were made and checked, which the test says nothing about. */
export const SITE_METHODS = "/methods/site/";
/** Vercel serves this file itself for an address the site does not have. */
export const NOT_FOUND = "/404.html";

/** The ids in the pages that links point to. */
export const FIND_ID = "find";
export const STORIES_ID = "stories";
export const MAIN_ID = "main";

export const FIND_LINK = `${HOME}#${FIND_ID}`;
export const STORIES_LINK = `${HOME}#${STORIES_ID}`;

export function storyPath(slug: string): string {
  return `/stories/${slug}/`;
}

export function trialPath(slug: string, nct: string): string {
  return `${storyPath(slug)}${nct}/`;
}

/** On that page, what the trial says of a cancer just found or one that came back. */
export const STAGE_ID = "new-or-returned";

/** The page of a trial the finder lists, read beside no story. The 32 of the stories have one of these too. */
export function finderPath(nct: string): string {
  return `/trials/${nct}/`;
}

export type Route =
  | {
      kind: "home" | "help" | "about" | "privacy" | "results" | "methods" | "site-methods" | "not-found";
      path: string;
    }
  | { kind: "story"; path: string; story: StoryPage }
  | { kind: "trial"; path: string; story: StoryPage; nct: string };

/** The 44 pages: `sampled` holds each story's trials, by story id. */
export function routesFor(sampled: ReadonlyMap<string, readonly string[]>): Route[] {
  const stories = STORIES.flatMap((story): Route[] => {
    const trials = sampled.get(story.id) ?? [];
    return [
      { kind: "story", path: storyPath(story.slug), story },
      ...trials.map((nct): Route => ({ kind: "trial", path: trialPath(story.slug, nct), story, nct })),
    ];
  });
  return [
    { kind: "home", path: HOME },
    ...stories,
    { kind: "help", path: HELP },
    { kind: "about", path: ABOUT },
    { kind: "privacy", path: PRIVACY },
    { kind: "results", path: RESULTS },
    { kind: "methods", path: METHODS },
    { kind: "site-methods", path: SITE_METHODS },
    { kind: "not-found", path: NOT_FOUND },
  ];
}

/** The address of a page's link-preview image, by the image's name. */
export const previewPath = (name: string) => `/previews/${name}.png`;

/** The file of `dist/` that serves an address: a folder's is its `index.html`. */
export function fileOf(path: string): string {
  const inside = path.slice(1);
  return path.endsWith("/") ? `${inside}index.html` : inside;
}
