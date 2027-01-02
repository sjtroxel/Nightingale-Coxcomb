/**
 * Writes every page once, as finished HTML (Phase 6 Part A IMPLEMENTATION doc D1). `renderSite` is a pure function of the
 * repository's files, the build state and the asset names; `scripts/prerender.mjs` writes what it returns, and the
 * tests read what it returns. React's static renderer is used, so no React reaches the reader.
 */
import { renderToStaticMarkup } from "react-dom/server";
import type { ReactElement } from "react";
import type { Build } from "../build";
import { copy as fileCopy } from "../copy";
import type { Copy } from "../copy";
import { Frame } from "./parts/Frame";
import type { Assets, PageHead } from "./parts/Head";
import type { PictureKind } from "./parts/Picture";
import { AboutPage } from "./pages/AboutPage";
import { FinderTrialPage } from "./pages/FinderTrialPage";
import { HelpPage } from "./pages/HelpPage";
import { HomePage } from "./pages/HomePage";
import { MethodsPage } from "./pages/MethodsPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { PrivacyPage } from "./pages/PrivacyPage";
import { ResultsPage } from "./pages/ResultsPage";
import { SiteMethodsPage } from "./pages/SiteMethodsPage";
import { StoryPage } from "./pages/StoryPage";
import { TrialPage } from "./pages/TrialPage";
import type { Preview } from "./preview";
import { loadDemo } from "./read/demo";
import type { Demo } from "./read/demo";
import { formOf, loadFinder } from "./read/finder";
import type { Finder } from "./read/finder";
import { loadMaking } from "./read/making";
import type { Making } from "./read/making";
import { loadRecord } from "./read/record";
import type { TestRecord } from "./read/record";
import { loadResults } from "./read/results";
import type { Results } from "./read/results";
import { STORIES, fileOf, finderPath, previewPath, routesFor } from "./routes";
import type { Route } from "./routes";
import { asShown } from "./story";
import { noticeParts, sayFrom, unfilledFrom } from "./words";
import type { Say } from "./words";

export { BUILD } from "../build";
export { FACES, previewSvg } from "./preview";
export { fileOf, loadFinder, previewPath };
export { livePrompt } from "../situation/prompt";
export { pack } from "../situation/rules";
export { madeUpReader } from "../situation/reader";
export { serve } from "../situation/serve";
export type { Assets };

export interface Rendered {
  /** The address, such as `/stories/nora/`. */
  path: string;
  html: string;
  /** What the page's link-preview image shows. */
  preview: Preview;
}

interface PageParts {
  title: string;
  /** The page's own line; the short notice is put before it, since a shared link's description is cut at the end. */
  line: string;
  picture: PictureKind | null;
  wide: boolean;
  body: ReactElement;
  preview: Pick<Preview, "name" | "kicker" | "title" | "line" | "drawings">;
  follows?: boolean;
  asks?: boolean;
  listens?: boolean;
  searches?: boolean;
}

const ALL_FOUR = STORIES.map((story) => story.id);

/** What the pages are made from, read once. */
interface Made {
  say: Say;
  unfilled: Say;
  copy: Copy;
  demo: Demo;
  finder: Finder;
  results: Results;
  record: TestRecord;
  making: Making;
}

function parts(
  route: Route,
  { say, unfilled, copy, demo, finder, results, record, making }: Made,
): PageParts {
  const site = say("site-name");
  const titled = (title: string) => `${title} | ${site}`;
  switch (route.kind) {
    case "home":
      return {
        title: site,
        line: say("lead"),
        picture: "home",
        wide: true,
        searches: true,
        body: (
          <HomePage
            say={say}
            stories={demo.stories}
            unfilled={unfilled}
            cancers={finder.cancers}
            forms={new Map(finder.trials.map((trial) => [trial.study.nct, formOf(trial)]))}
            speak={finder.trials.flatMap(({ study, stage }) => (stage.length > 0 ? [study.nct] : []))}
          />
        ),
        preview: { name: "home", kicker: null, title: site, line: say("lead"), drawings: ALL_FOUR },
      };
    case "story": {
      const { id, name, age } = route.story;
      return {
        title: titled(say("title-story", { name, age })),
        line: say("story-description", { name, age }),
        picture: "story",
        wide: false,
        // loadDemo has read a story, a selection and a sample for each story of the site.
        body: (
          <StoryPage
            say={say}
            page={route.story}
            story={asShown(id, demo.stories.get(id)!)}
            selection={demo.selections.get(id)!}
            sample={demo.samples.get(id)!}
            snapshot={demo.summary.snapshot}
          />
        ),
        preview: {
          name: route.story.slug,
          kicker: null,
          title: say("title-story", { name, age }),
          line: say(`story-line-${route.story.slug}`),
          drawings: [id],
        },
      };
    }
    case "trial": {
      const values = { nct: route.nct, name: route.story.name };
      return {
        title: titled(say("title-trial", values)),
        line: say("trial-description", values),
        picture: "trial",
        wide: true,
        follows: true,
        // loadDemo has held every sampled trial to a record, and every story to a selection.
        body: (
          <TrialPage
            say={say}
            page={route.story}
            story={asShown(route.story.id, demo.stories.get(route.story.id)!)}
            record={demo.records.get(route.nct)!}
            sites={demo.selections.get(route.story.id)!.studies.find((s) => s.nct === route.nct)!.usSites}
            snapshot={demo.summary.snapshot}
          />
        ),
        preview: {
          name: route.nct,
          kicker: say("trial-beside", { name: route.story.name }),
          title: demo.records.get(route.nct)!.title,
          line: say("trial-record", { nct: route.nct }),
          drawings: [route.story.id],
        },
      };
    }
    case "help":
      return {
        title: titled(say("heading-help")),
        line: say("help-description"),
        picture: null,
        wide: false,
        body: <HelpPage say={say} />,
        preview: {
          name: "help",
          kicker: null,
          title: say("heading-help"),
          line: say("help-description"),
          drawings: ALL_FOUR,
        },
      };
    case "about":
      return {
        title: titled(say("heading-about")),
        line: say("about-description"),
        picture: null,
        wide: false,
        body: <AboutPage say={say} copied={[demo.summary.snapshot.date, finder.snapshot.date]} />,
        preview: {
          name: "about",
          kicker: null,
          title: say("heading-about"),
          line: say("about-description"),
          drawings: ALL_FOUR,
        },
      };
    case "privacy":
      return {
        title: titled(say("heading-privacy")),
        line: say("privacy-description"),
        picture: null,
        wide: false,
        body: <PrivacyPage say={say} />,
        preview: {
          name: "privacy",
          kicker: null,
          title: say("heading-privacy"),
          line: say("privacy-description"),
          drawings: ALL_FOUR,
        },
      };
    case "results": {
      const tell = sayFrom(copy, "results");
      return {
        title: titled(tell("title")),
        line: tell("description"),
        picture: null,
        wide: true,
        body: <ResultsPage say={say} tell={tell} results={results} young={record.children} />,
        preview: {
          name: "results",
          kicker: null,
          title: tell("title"),
          line: tell("description"),
          drawings: ALL_FOUR,
        },
      };
    }
    case "methods": {
      const tell = sayFrom(copy, "methods");
      return {
        title: titled(tell("title")),
        line: tell("description"),
        picture: null,
        wide: true,
        body: (
          <MethodsPage
            say={say}
            tell={tell}
            unfilled={unfilledFrom(copy, "methods")}
            named={sayFrom(copy, "results")}
            results={results}
            record={record}
          />
        ),
        preview: {
          name: "methods",
          kicker: null,
          title: tell("title"),
          line: tell("description"),
          drawings: ALL_FOUR,
        },
      };
    }
    case "site-methods": {
      const tell = sayFrom(copy, "site-methods");
      return {
        title: titled(tell("title")),
        line: tell("description"),
        picture: null,
        wide: true,
        body: (
          <SiteMethodsPage
            say={say}
            tell={tell}
            unfilled={unfilledFrom(copy, "site-methods")}
            demo={demo}
            finder={finder}
            making={making}
            patients={results.patients}
            young={record.children}
          />
        ),
        preview: {
          name: "site-methods",
          kicker: null,
          title: tell("title"),
          line: tell("description"),
          drawings: ALL_FOUR,
        },
      };
    }
    case "not-found":
      return {
        title: titled(say("heading-not-found")),
        line: say("not-found"),
        picture: null,
        wide: false,
        body: <NotFoundPage say={say} />,
        preview: {
          name: "not-found",
          kicker: null,
          title: say("heading-not-found"),
          line: say("not-found"),
          drawings: ALL_FOUR,
        },
      };
  }
}

export interface RenderOptions {
  /** The repository's root, where `demo/` is. */
  root: string;
  build: Build;
  assets: Assets;
  copy?: Copy;
}

/** One page: its parts in the site's frame, with its head and its link-preview image. */
function pageOf(path: string, found: PageParts, say: Say, { build, assets }: RenderOptions): Rendered {
  const { title, line, picture, wide, body, preview: shows } = found;
  const { follows = false, asks = false, listens = false, searches = false } = found;
  const { lead, advice, short } = noticeParts(say);
  const site = say("site-name");
  const preview: Preview = {
    ...shows,
    site: shows.title === site ? null : site,
    notice: { lead, advice },
  };
  // A trial is named by its number here, as in the page's title: its own title is quoted on the page.
  const alt = `${title.split(" | ")[0]}. ${short}`;
  const page: PageHead = {
    title,
    description: `${short} ${line}`,
    image: { path: previewPath(preview.name), alt },
    follows,
    asks,
    listens,
    searches,
  };
  const markup = renderToStaticMarkup(
    <Frame say={say} path={path} page={page} assets={assets} build={build} picture={picture} wide={wide}>
      {body}
    </Frame>,
  );
  const html = markup.startsWith("<!DOCTYPE") ? markup : `<!DOCTYPE html>${markup}`;
  return { path, html, preview };
}

/** The 44 pages that are not the finder's trials. The home page names those, and holds what the search needs of them. */
export function renderSite(options: RenderOptions, finder = loadFinder(options.root)): Rendered[] {
  const demo = loadDemo(
    options.root,
    STORIES.map((story) => story.id),
  );
  const copy = options.copy ?? fileCopy;
  const [say, unfilled] = [sayFrom(copy), unfilledFrom(copy)];
  const sampled = new Map([...demo.samples].map(([id, sample]) => [id, sample.sampled] as const));
  const results = loadResults(options.root);
  const record = loadRecord(options.root, results);
  const making = loadMaking(options.root, demo, finder);
  const made: Made = { say, unfilled, copy, demo, finder, results, record, making };
  return routesFor(sampled).map((route) => pageOf(route.path, parts(route, made), say, options));
}

/**
 * The pages of the trials the finder lists (Phase 6.5 IMPLEMENTATION doc section 6), apart from the rest: there are over
 * 600, and most tests need none of them. They share one link-preview image.
 */
export function renderFinder(options: RenderOptions, finder = loadFinder(options.root)): Rendered[] {
  const say = sayFrom(options.copy ?? fileCopy);
  return finder.trials.map((trial) => {
    const { nct } = trial.study;
    const found: PageParts = {
      title: `${say("title-finder", { nct })} | ${say("site-name")}`,
      line: say(trial.explained ? "finder-description-plain" : "finder-description", { nct }),
      picture: "trial",
      wide: true,
      follows: trial.rules !== null,
      asks: true,
      listens: trial.rules !== null,
      body: <FinderTrialPage say={say} trial={trial} snapshot={finder.snapshot} />,
      preview: {
        name: "trial",
        kicker: null,
        title: say("finder-preview-title"),
        line: say("finder-preview-line"),
        drawings: ALL_FOUR,
      },
    };
    return pageOf(finderPath(nct), found, say, options);
  });
}

/** The files of `dist/` that a built page or stylesheet names: each `href`, `src` and `url()` that is a path of the site. */
export function filesNamed(text: string): string[] {
  const addresses = [...text.matchAll(/(?:\s(?:href|src)="|url\(\s*["']?)(\/(?!\/)[^"')#?]*)/g)].map(
    (match) => match[1]!,
  );
  return [...new Set(addresses.map(fileOf))];
}
