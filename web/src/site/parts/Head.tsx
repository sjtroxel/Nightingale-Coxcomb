import type { Build } from "../../build";
import { PREVIEW_HEIGHT, PREVIEW_WIDTH } from "../preview";
import { ORIGIN } from "../routes";
import { THEME_COLOR } from "./colors";

/** The hashed files a page names, as the Vite build left them. */
export interface Assets {
  stylesheet: string;
  /** The page on paper (src/site/print.css). */
  printStylesheet: string;
  script: string;
  /** The trial pages' own script (src/site/page.ts). */
  pageScript: string;
  /** The script of a trial the finder lists (src/site/finder/trial.ts). */
  finderScript: string;
  /** The box on such a page where a reader writes (src/site/finder/situation.ts). */
  situationScript: string;
  /** The home page's own, the search (src/site/finder/search.ts). */
  searchScript: string;
  /** The fonts to fetch first: the two upright ones. */
  fonts: readonly string[];
}

export interface PageHead {
  title: string;
  description: string;
  /** The picture a shared link shows, and what it says to a reader who cannot see it. */
  image: { path: string; alt: string };
  /** Whether the page has a list that follows the reader. */
  follows: boolean;
  /** Whether the page asks ClinicalTrials.gov if its rules have changed. */
  asks: boolean;
  /** Whether the page has the box where a reader writes about their own situation. */
  listens: boolean;
  /** Whether the page has the search. */
  searches: boolean;
}

/**
 * The script comes last and is neither deferred nor a module, so that it runs before the body is drawn and the page
 * never flashes the wrong colors. The theme-color tags come before it, so that it finds them. A trial page has a second script, which waits until the page has been read.
 */
export function Head({ page, assets, build }: { page: PageHead; assets: Assets; build: Build }) {
  return (
    <head>
      <meta charSet="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1" />
      <meta name="robots" content="noindex" />
      <title>{page.title}</title>
      <meta name="description" content={page.description} />
      <meta property="og:title" content={page.title} />
      <meta property="og:description" content={page.description} />
      <meta property="og:type" content="website" />
      <meta property="og:image" content={`${ORIGIN}${page.image.path}`} />
      <meta property="og:image:width" content={String(PREVIEW_WIDTH)} />
      <meta property="og:image:height" content={String(PREVIEW_HEIGHT)} />
      <meta property="og:image:alt" content={page.image.alt} />
      <meta name="twitter:card" content="summary_large_image" />
      <meta
        name="theme-color"
        media="(prefers-color-scheme: light)"
        content={THEME_COLOR.morning}
        data-mode="morning"
      />
      <meta
        name="theme-color"
        media="(prefers-color-scheme: dark)"
        content={THEME_COLOR.night}
        data-mode="night"
      />
      <link rel="icon" href="/favicon.ico" sizes="32x32" />
      <link rel="icon" href="/favicon.svg" type="image/svg+xml" />
      <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
      {assets.fonts.map((font) => (
        <link key={font} rel="preload" href={font} as="font" type="font/woff2" crossOrigin="anonymous" />
      ))}
      <link rel="stylesheet" href={assets.stylesheet} />
      <link rel="stylesheet" href={assets.printStylesheet} media="print" />
      <meta name="build-commit" content={build.commit} />
      {build.dirty && <meta name="build-dirty" content="true" />}
      <script src={assets.script} />
      {page.follows && <script src={assets.pageScript} defer />}
      {page.asks && <script src={assets.finderScript} defer />}
      {page.listens && <script src={assets.situationScript} defer />}
      {page.searches && <script src={assets.searchScript} defer />}
    </head>
  );
}
