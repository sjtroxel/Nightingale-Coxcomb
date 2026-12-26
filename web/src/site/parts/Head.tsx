import type { Build } from "../../build";
import { THEME_COLOR } from "./colors";

/** The hashed files a page names, as the Vite build left them. */
export interface Assets {
  stylesheet: string;
  script: string;
  /** The trial pages' own script (src/site/page.ts). */
  pageScript: string;
  /** The fonts to fetch first: the two upright ones. */
  fonts: readonly string[];
}

export interface PageHead {
  title: string;
  description: string;
  /** Whether the page has a list that follows the reader. */
  follows: boolean;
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
      <meta name="build-commit" content={build.commit} />
      {build.dirty && <meta name="build-dirty" content="true" />}
      <script src={assets.script} />
      {page.follows && <script src={assets.pageScript} defer />}
    </head>
  );
}
