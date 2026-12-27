// What the link-preview images need from resvg (Phase 6 Part A IMPLEMENTATION doc section 9): the width of a word, the PNG of
// a drawing, and a check that every face is one of the committed TTFs. The method is Horizon Compact's. Plain Node, so
// that the build and the tests use the same code. System fonts are off, so a missing font cannot be replaced in silence.
//
// resvg draws a face it cannot find with the first font it loaded. So a face is looked for with the fonts loaded in one
// order and then in the other: a found face has the same width both times, and a missing one changes.
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { Resvg } from "@resvg/resvg-js";

// `import.meta.dirname`, not `import.meta.url`: under jsdom the URL is not a file's.
const FONTS = join(import.meta.dirname, "..", "fonts", "previews");

export const fontFiles = () =>
  readdirSync(FONTS)
    .filter((name) => name.endsWith(".ttf"))
    .sort()
    .map((name) => join(FONTS, name));

const options = (files) => ({ font: { loadSystemFonts: false, fontFiles: files } });

const escape = (text) => text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");

function widthOf(text, { family, weight }, files) {
  const svg =
    '<svg xmlns="http://www.w3.org/2000/svg" width="4000" height="200">' +
    `<text x="10" y="120" font-family="${family}" font-weight="${weight}" font-size="100">${escape(text)}</text></svg>`;
  return new Resvg(svg, options(files)).getBBox()?.width ?? 0;
}

/** Throws unless each face draws with a font of its own. */
export function assertFaces(faces, files = fontFiles()) {
  const reversed = [...files].reverse();
  const probe = "Hamburgefonstiv 0123";
  const found = (face) => widthOf(probe, face, files) === widthOf(probe, face, reversed);
  if (found({ family: "No such family", weight: 400 }))
    throw new Error("preview-render: these fonts cannot tell a missing face from a found one");
  for (const face of faces)
    if (!found(face)) throw new Error(`preview-render: no font for ${face.family} ${face.weight}`);
}

/** How far a word moves the pen at 100 px, each measured once: between two letters, since a word's own box leaves out
 * the white at its sides. */
export function makeMeasure(faces) {
  const files = fontFiles();
  const kept = new Map();
  return (word, face) => {
    const key = `${face} ${word}`;
    if (!kept.has(key))
      kept.set(key, widthOf(`H${word}H`, faces[face], files) - widthOf("HH", faces[face], files));
    return kept.get(key);
  };
}

export const rasterize = (svg) => new Resvg(svg, options(fontFiles())).render().asPng();
