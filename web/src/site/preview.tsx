/**
 * The picture a shared link shows (Phase 6 Part A IMPLEMENTATION doc section 9): 1200 by 630, one for each page, drawn when
 * the site is built from the same words as the page. The short notice is always in it, a story's says it is made up, and a
 * trial's never shows a label or anything the model wrote. A pure function: scripts/preview-render.mjs measures the words
 * and turns the drawing into a PNG.
 */
import { renderToStaticMarkup } from "react-dom/server";
import { Drawing } from "./Drawing";
import type { StoryId } from "./drawings";
import drawingsCss from "./drawings.css?raw";
import siteCss from "./site.css?raw";

export const PREVIEW_WIDTH = 1200;
export const PREVIEW_HEIGHT = 630;

export interface Preview {
  /** The file's name under /previews/, without its ending. */
  name: string;
  /** A line above the title. */
  kicker: string | null;
  title: string;
  /** A line under the title. */
  line: string | null;
  notice: { lead: string; advice: string };
  /** The site's name, unless the title is that. */
  site: string | null;
  /** One drawing beside the words, or several in a row under them. */
  drawings: readonly StoryId[];
}

export type Face = "serif" | "sans" | "strong";
/** How far a word, or a space, moves the pen at 100 px. */
export type Measure = (word: string, face: Face) => number;

/** As the files in web/fonts/previews/ name themselves. */
export const FACES: Readonly<Record<Face, { family: string; weight: number }>> = {
  serif: { family: "EB Garamond", weight: 500 },
  sans: { family: "Atkinson Hyperlegible Next", weight: 400 },
  strong: { family: "Atkinson Hyperlegible Next", weight: 600 },
};

const EDGE = 64;
const INSIDE = PREVIEW_WIDTH - 2 * EDGE;

/** The morning's colors: the first `:root` block of a stylesheet. */
function morning(css: string): Record<string, string> {
  const block = /:root \{([^}]*)\}/.exec(css);
  if (block === null) throw new Error("preview: a stylesheet has no :root block");
  return Object.fromEntries(
    [...block[1]!.matchAll(/(--[\w-]+):\s*(#[0-9a-f]{6})/g)].map((m) => [m[1]!, m[2]!]),
  );
}

const COLORS = { ...morning(siteCss), ...morning(drawingsCss) };

function color(name: string): string {
  const found = COLORS[name];
  if (found === undefined) throw new Error(`preview: no color ${name}`);
  return found;
}

/** color-mix(in srgb, a share%, b), which the drawing program does not know. */
function mixed(a: string, share: number, b: string): string {
  const parts = (hex: string) => [1, 3, 5].map((at) => Number.parseInt(hex.slice(at, at + 2), 16));
  const other = parts(b);
  const mix = parts(a).map((part, index) => Math.round((part * share + other[index]! * (100 - share)) / 100));
  return `#${mix.map((part) => part.toString(16).padStart(2, "0")).join("")}`;
}

/** drawings.css with every color worked out, because the drawing program knows no custom properties. */
function drawingStyles(): string {
  return drawingsCss
    .slice(drawingsCss.indexOf(".crayon-line"))
    .replace(/\/\*[\s\S]*?\*\//g, "")
    .replace(/color-mix\(in srgb, var\((--[\w-]+)\) (\d+)%, var\((--[\w-]+)\)\)/g, (_, a, share, b) =>
      mixed(color(a as string), Number(share), color(b as string)),
    )
    .replace(/var\((--[\w-]+)\)/g, (_, name) => color(name as string));
}

export function escapeXml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

interface Piece {
  text: string;
  face: Face;
  color: string;
}

interface Setting {
  x: number;
  /** The first line's baseline. */
  y: number;
  width: number;
  size: number;
  leading: number;
}

/** Words set in lines no wider than the setting. Each line is a list of runs, each in one face. */
function wrap(pieces: readonly Piece[], { width, size }: Pick<Setting, "width" | "size">, measure: Measure) {
  const wide = (word: string, face: Face) => (measure(word, face) * size) / 100;
  const lines: { piece: Piece; words: string[]; x: number; end: number }[][] = [[]];
  let end = 0;
  for (const piece of pieces) {
    const space = wide(" ", piece.face);
    let fresh = true;
    for (const word of piece.text.split(/\s+/).filter((w) => w !== "")) {
      let line = lines.at(-1)!;
      const start = line.length === 0 ? 0 : end + space;
      if (start > 0 && start + wide(word, piece.face) > width) {
        line = [];
        lines.push(line);
        fresh = true;
      }
      const x = line.length === 0 ? 0 : end + space;
      if (fresh) line.push({ piece, words: [word], x, end: 0 });
      else line.at(-1)!.words.push(word);
      fresh = false;
      end = x + wide(word, piece.face);
      line.at(-1)!.end = end;
    }
  }
  return lines;
}

function draw(lines: ReturnType<typeof wrap>, { x, y, size, leading }: Setting): string {
  return lines
    .flatMap((line, index) =>
      line.map(({ piece, words, x: from }) => {
        const { family, weight } = FACES[piece.face];
        return (
          `<text x="${(x + from).toFixed(1)}" y="${(y + index * size * leading).toFixed(1)}" font-family="${family}" ` +
          `font-weight="${weight}" font-size="${size}" fill="${piece.color}">${escapeXml(words.join(" "))}</text>`
        );
      }),
    )
    .join("");
}

function drawing(story: StoryId, x: number, y: number, width: number): string {
  const markup = renderToStaticMarkup(<Drawing story={story} />);
  return markup.replace(
    /^<svg class="crayon"[^>]*>/,
    `<svg x="${x}" y="${y}" width="${width}" height="${width * 0.75}" viewBox="0 0 240 180">`,
  );
}

/** The title at the largest of these sizes that leaves room for it, whole: a trial's is up to 227 characters. */
const TITLE_SIZES = [84, 72, 64, 56, 50, 45, 41, 37, 34];

export function previewSvg(preview: Preview, measure: Measure): string {
  const { kicker, title, line, notice, site, drawings } = preview;
  const beside = drawings.length === 1;
  const width = beside ? 740 : INSIDE;
  const ink = color("--ink");
  const soft = color("--soft");
  const wood = color("--wood");
  let out = "";
  let y = EDGE;

  if (site !== null) {
    y += 24;
    const setting = { x: EDGE, y, width: INSIDE, size: 32, leading: 1.2 };
    out += draw(wrap([{ text: site, face: "serif", color: soft }], setting, measure), setting);
    y += 24;
  }

  // The notice sits at the foot, so what is above it is laid out in what is left.
  const foot = { x: EDGE + 24, y: 0, width: INSIDE - 24, size: 25, leading: 1.36 };
  const words = wrap(
    [
      { text: notice.lead, face: "strong", color: ink },
      { text: notice.advice, face: "sans", color: ink },
    ],
    foot,
    measure,
  );
  const tall = words.length * foot.size * foot.leading;
  const footTop = PREVIEW_HEIGHT - EDGE + 10 - tall;
  out += `<rect x="${EDGE}" y="${footTop}" width="4" height="${tall}" fill="${wood}"/>`;
  out += draw(words, { ...foot, y: footTop + foot.size * 1.02 });

  const above = { x: EDGE, y: 0, width, size: 27, leading: 1.36 };
  const kickerLines =
    kicker === null ? [] : wrap([{ text: kicker, face: "strong", color: wood }], above, measure);
  const lineLines = line === null ? [] : wrap([{ text: line, face: "sans", color: ink }], above, measure);
  const row = beside || drawings.length === 0 ? 0 : 178;
  const room =
    footTop - 34 - y - row - (kickerLines.length + lineLines.length) * above.size * above.leading - 46;
  const piece: Piece = { text: title, face: "serif", color: ink };
  const size = TITLE_SIZES.find((s) => {
    const lines = wrap([piece], { width, size: s }, measure);
    const fits = lines.every((l) => l.every(({ end }) => end <= width));
    return fits && lines.length * s * 1.12 <= room;
  });
  if (size === undefined) throw new Error(`preview ${preview.name}: the title does not fit`);

  if (kickerLines.length > 0) {
    y += 14 + above.size;
    out += draw(kickerLines, { ...above, y });
    y += (kickerLines.length - 1) * above.size * above.leading + 20;
  }
  // Even lines, as the page's headings have: the narrowest setting that takes no more lines than the widest.
  let titleLines = wrap([piece], { width, size }, measure);
  for (let narrow = width - 10; narrow > 200; narrow -= 10) {
    const lines = wrap([piece], { width: narrow, size }, measure);
    if (lines.length > titleLines.length || lines.some((l) => l.some(({ end }) => end > narrow))) break;
    titleLines = lines;
  }
  const setTitle = { x: EDGE, y: y + size * 0.9, width, size, leading: 1.12 };
  out += draw(titleLines, setTitle);
  y += titleLines.length * size * 1.12;
  if (lineLines.length > 0) {
    y += 14 + above.size;
    out += draw(lineLines, { ...above, y });
    y += (lineLines.length - 1) * above.size * above.leading;
  }

  if (beside) out += drawing(drawings[0]!, 836, 140, 300);
  else {
    const each = 210;
    const gap = (INSIDE - each * drawings.length) / Math.max(1, drawings.length - 1);
    const top = footTop - 26 - each * 0.75;
    drawings.forEach((story, index) => {
      out += drawing(story, EDGE + index * (each + gap), top, each);
    });
  }

  return (
    `<svg xmlns="http://www.w3.org/2000/svg" width="${PREVIEW_WIDTH}" height="${PREVIEW_HEIGHT}">` +
    `<style>${drawingStyles()}</style>` +
    `<rect width="100%" height="100%" fill="${color("--paper")}"/>${out}</svg>`
  );
}
