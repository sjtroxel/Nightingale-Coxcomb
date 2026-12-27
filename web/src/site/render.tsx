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
import { HelpPage } from "./pages/HelpPage";
import { HomePage } from "./pages/HomePage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { StoryPage } from "./pages/StoryPage";
import { TrialPage } from "./pages/TrialPage";
import { loadDemo } from "./read/demo";
import type { Demo } from "./read/demo";
import { STORIES, fileOf, routesFor } from "./routes";
import type { Route } from "./routes";
import { asShown } from "./story";
import { noticeParts, sayFrom } from "./words";
import type { Say } from "./words";

export { BUILD } from "../build";
export { fileOf };
export type { Assets };

export interface Rendered {
  /** The address, such as `/stories/nora/`. */
  path: string;
  html: string;
}

interface PageParts {
  title: string;
  /** The page's own line; the short notice is put before it, since a shared link's description is cut at the end. */
  line: string;
  picture: PictureKind | null;
  wide: boolean;
  body: ReactElement;
}

function parts(route: Route, say: Say, demo: Demo): PageParts {
  const site = say("site-name");
  const titled = (title: string) => `${title} | ${site}`;
  switch (route.kind) {
    case "home":
      return {
        title: site,
        line: say("lead-1"),
        picture: "home",
        wide: true,
        body: <HomePage say={say} stories={demo.stories} />,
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
      };
    }
    case "trial": {
      const values = { nct: route.nct, name: route.story.name };
      return {
        title: titled(say("title-trial", values)),
        line: say("trial-description", values),
        picture: "trial",
        wide: true,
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
      };
    }
    case "help":
      return {
        title: titled(say("heading-help")),
        line: say("help-description"),
        picture: null,
        wide: false,
        body: <HelpPage say={say} />,
      };
    case "about":
      return {
        title: titled(say("heading-about")),
        line: say("about-description"),
        picture: null,
        wide: false,
        body: <AboutPage say={say} snapshot={demo.summary.snapshot} />,
      };
    case "not-found":
      return {
        title: titled(say("heading-not-found")),
        line: say("not-found"),
        picture: null,
        wide: false,
        body: <NotFoundPage say={say} />,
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

export function renderSite({ root, build, assets, copy = fileCopy }: RenderOptions): Rendered[] {
  const demo = loadDemo(
    root,
    STORIES.map((story) => story.id),
  );
  const say = sayFrom(copy);
  const short = noticeParts(say).short;
  const sampled = new Map([...demo.samples].map(([id, sample]) => [id, sample.sampled] as const));

  return routesFor(sampled).map((route) => {
    const { title, line, picture, wide, body } = parts(route, say, demo);
    const page: PageHead = { title, description: `${short} ${line}`, follows: route.kind === "trial" };
    const markup = renderToStaticMarkup(
      <Frame
        say={say}
        path={route.path}
        page={page}
        assets={assets}
        build={build}
        picture={picture}
        wide={wide}
      >
        {body}
      </Frame>,
    );
    const html = markup.startsWith("<!DOCTYPE") ? markup : `<!DOCTYPE html>${markup}`;
    return { path: route.path, html };
  });
}

/** The files of `dist/` that a built page or stylesheet names: each `href`, `src` and `url()` that is a path of the site. */
export function filesNamed(text: string): string[] {
  const addresses = [...text.matchAll(/(?:\s(?:href|src)="|url\(\s*["']?)(\/(?!\/)[^"')#?]*)/g)].map(
    (match) => match[1]!,
  );
  return [...new Set(addresses.map(fileOf))];
}
