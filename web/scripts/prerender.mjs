// Writes the pages (Phase 6 Part A IMPLEMENTATION doc section 4). The third step of `npm run build`, after the Vite build
// of the stylesheet, fonts, pictures and script (into dist/) and the SSR build of src/site/render.tsx. TypeScript does
// not check this file, so it stays thin: what the pages hold is render.tsx's, and Vitest tests it there. The build stops
// if a page or the stylesheet names a file that dist/ does not hold.
import { existsSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { assertFaces, makeMeasure, rasterize } from "./preview-render.mjs";

const WEB = fileURLToPath(new URL("../", import.meta.url));
const ROOT = join(WEB, "..");
const DIST = join(WEB, "dist");

const {
  BUILD,
  FACES,
  fileOf,
  filesNamed,
  livePrompt,
  pack,
  previewPath,
  previewSvg,
  renderFinder,
  renderSite,
  loadFinder,
} = await import(pathToFileURL(join(WEB, "node_modules/.site-build/render.js")).href);

const manifest = JSON.parse(readFileSync(join(DIST, ".vite/manifest.json"), "utf8"));
rmSync(join(DIST, ".vite"), { recursive: true });

/** The hashed address of a source file in the manifest. */
function address(source) {
  const entry = manifest[source];
  if (entry === undefined) throw new Error(`prerender: the build wrote nothing for ${source}`);
  return `/${entry.file}`;
}

const assets = {
  stylesheet: address("src/site/site.css"),
  printStylesheet: address("src/site/print.css"),
  script: address("src/site/mode.ts"),
  pageScript: address("src/site/page.ts"),
  finderScript: address("src/site/finder/trial.ts"),
  situationScript: address("src/site/finder/situation.ts"),
  searchScript: address("src/site/finder/search.ts"),
  // The two upright fonts are fetched first.
  fonts: [
    address("src/site/fonts/atkinson-hyperlegible-next.woff2"),
    address("src/site/fonts/eb-garamond.woff2"),
  ],
};

const options = { root: ROOT, build: BUILD, assets };
const finder = loadFinder(ROOT);
const pages = [...renderSite(options, finder), ...renderFinder(options, finder)];
for (const page of pages) {
  const file = join(DIST, fileOf(page.path));
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, page.html);
}

// The rules the site's one function carries (api/beside.ts), from the trials the pages above were made from. Not in dist/, which
// is what readers can fetch: vercel.json packs this file with the function.
const packed = pack(finder.trials);
mkdirSync(join(WEB, "build"), { recursive: true });
writeFileSync(join(WEB, "build/rules.json"), JSON.stringify(packed));
// And the prompt it asks with. The build stops if it isn't the one that was measured.
writeFileSync(join(WEB, "build/prompt.json"), JSON.stringify(livePrompt(ROOT)));

// The picture a shared link to each page shows. The finder's trials share one.
assertFaces(Object.values(FACES));
const measure = makeMeasure(FACES);
mkdirSync(join(DIST, "previews"), { recursive: true });
const previews = new Map(pages.map(({ preview }) => [preview.name, preview]));
for (const preview of previews.values())
  writeFileSync(join(DIST, fileOf(previewPath(preview.name))), rasterize(previewSvg(preview, measure)));

const texts = [...pages.map((page) => page.html), readFileSync(join(DIST, assets.stylesheet), "utf8")];
for (const file of new Set(texts.flatMap(filesNamed))) {
  if (!existsSync(join(DIST, file))) throw new Error(`prerender: a page names /${file}, which dist/ lacks`);
}

console.log(
  `prerender: ${pages.length} pages and ${previews.size} preview images written; rules of ${Object.keys(packed).length} trials for the function`,
);
