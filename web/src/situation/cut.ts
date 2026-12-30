/**
 * Cuts what a parent wrote into the numbered sentences that are sent (Phase 6.6 IMPLEMENTATION doc section 6). The page does it on
 * the reader's device and keeps the pieces, so that a number coming back names words the page already has. The pieces
 * joined together are the text, to the character.
 */
import { MAX_SENTENCES } from "./contract.js";

/** A longer piece is cut again: writing without full stops would otherwise be one sentence. */
export const MAX_PIECE = 300;

/** Short forms whose full stop doesn't end a sentence, though a capital or a number may follow. */
const SHORT = /(?:^|[\s("'“‘])(?:Dr|Mr|Mrs|Ms|Mx|St|Prof|vs)\.\s*$/i;

const isBlank = (text: string) => text.trim() === "";

/** Each line with the line breaks after it. */
const linesOf = (text: string): string[] => text.match(/[^\n]+\n*|\n+/g) ?? [];

/** Where the browser is too old to know sentences: at the space after a full stop, a question or an exclamation mark. */
const byMarks = (line: string): string[] => line.match(/.+?(?:[.!?]+["”’)]*\s+|$)/gs) ?? [];

function bySentence(line: string): string[] {
  if (typeof Intl === "undefined" || !("Segmenter" in Intl)) return byMarks(line);
  const segmenter = new Intl.Segmenter("en", { granularity: "sentence" });
  return [...segmenter.segment(line)].map(({ segment }) => segment);
}

/** Where to cut a piece that is too long: after its last comma or before its last "and" that fits, or else at a space. */
function placeIn(piece: string): number {
  const fits = piece.slice(0, MAX_PIECE);
  const last = (pattern: RegExp) => [...fits.matchAll(pattern)].at(-1);
  const comma = last(/,\s+(?=\S)/g);
  const and = last(/\s(?=(?:and|y)\s)/gi);
  const best = Math.max(
    comma === undefined ? 0 : comma.index + comma[0].length,
    and === undefined ? 0 : and.index + 1,
  );
  if (best > 0) return best;
  const space = last(/\s+(?=\S)/g);
  if (space !== undefined && space.index > 0) return space.index + space[0].length;
  // One unbroken run of characters. Two halves of one character must stay together.
  return /[\uD800-\uDBFF]$/.test(fits) ? MAX_PIECE - 1 : MAX_PIECE;
}

function shorter(piece: string): string[] {
  const pieces: string[] = [];
  let rest = piece;
  while (rest.trimEnd().length > MAX_PIECE) {
    const at = placeIn(rest);
    pieces.push(rest.slice(0, at));
    rest = rest.slice(at);
  }
  return [...pieces, rest];
}

/** Joins a piece to the one before it wherever `with_` says so. */
function joined(pieces: readonly string[], with_: (before: string, piece: string) => boolean): string[] {
  const out: string[] = [];
  for (const piece of pieces) {
    const before = out.at(-1);
    if (before !== undefined && with_(before, piece)) out[out.length - 1] = before + piece;
    else out.push(piece);
  }
  return out;
}

/** The text's sentences, in order. None when nothing was written. */
export function cut(text: string): string[] {
  if (isBlank(text)) return [];
  const sentences = linesOf(text).flatMap((line) =>
    joined(bySentence(line), (before) => SHORT.test(before)).flatMap(shorter),
  );
  // Blank lines belong to the sentence before them, and at the very start to the one after.
  const pieces = joined(sentences, (before, piece) => isBlank(piece) || isBlank(before));
  while (pieces.length > MAX_SENTENCES) {
    let at = 0;
    const together = (n: number) => pieces[n]!.length + pieces[n + 1]!.length;
    for (let n = 1; n < pieces.length - 1; n += 1) if (together(n) < together(at)) at = n;
    pieces.splice(at, 2, pieces[at]! + pieces[at + 1]!);
  }
  return pieces;
}
