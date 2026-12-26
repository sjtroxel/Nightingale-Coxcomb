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
import { HomePage, NotFoundPage, PlainPage, StoryPageBody, TrialPage } from "./pages/pages";
import { loadDemo } from "./read/demo";
import { STORIES, fileOf, routesFor } from "./routes";
import type { Route } from "./routes";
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

function parts(route: Route, say: Say, trialTitle: (nct: string) => string): PageParts {
  const site = say("site-name");
  const titled = (title: string) => `${title} | ${site}`;
  switch (route.kind) {
    case "home":
      return {
        title: site,
        line: say("lead-1"),
        picture: "home",
        wide: true,
        body: <HomePage say={say} />,
      };
    case "story": {
      const { name, age } = route.story;
      return {
        title: titled(say("title-story", { name, age })),
        line: say("story-description", { name, age }),
        picture: "story",
        wide: false,
        body: <StoryPageBody say={say} story={route.story} />,
      };
    }
    case "trial": {
      const values = { nct: route.nct, name: route.story.name };
      return {
        title: titled(say("title-trial", values)),
        line: say("trial-description", values),
        picture: "trial",
        wide: true,
        body: <TrialPage say={say} title={trialTitle(route.nct)} />,
      };
    }
    case "help":
      return {
        title: titled(say("heading-help")),
        line: say("help-description"),
        picture: null,
        wide: false,
        body: <PlainPage say={say} heading="heading-help" />,
      };
    case "about":
      return {
        title: titled(say("heading-about")),
        line: say("about-description"),
        picture: null,
        wide: false,
        body: <PlainPage say={say} heading="heading-about" />,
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
  // loadDemo has held every sampled trial to a record.
  const trialTitle = (nct: string) => demo.records.get(nct)!.title;

  return routesFor(sampled).map((route) => {
    const { title, line, picture, wide, body } = parts(route, say, trialTitle);
    const page: PageHead = { title, description: `${short} ${line}` };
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
