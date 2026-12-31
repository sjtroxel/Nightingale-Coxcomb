/**
 * Whether a trial is for a cancer just found or one that came back, only in the words of its own titles (Phase 6.5
 * IMPLEMENTATION doc section 13.10). Nothing is sorted or left out by it. "Refractory" is neither: treatment did not stop that
 * cancer. So the words are quoted, never turned into a kind.
 */
import { plain } from "./rules";
import type { Study } from "./rules";

const NEW = ["newly diagnosed", "previously untreated"];
const NOT_NEW = ["relapsed", "relapse", "refractory", "recurrent", "progressive", "progressed"];

/** The words a title has, in its own order. */
function wordsIn(title: string): string[] {
  const text = plain(title);
  const at = (word: string): number => {
    // "Steroid-refractory" is said of a transplant's side effect, and a prophylactic treatment is for no relapse yet.
    if (word === "relapse" && text.includes(" prophylactic ")) return -1;
    return word === "refractory"
      ? text.replaceAll(" steroid refractory ", " steroid ********** ").indexOf(` ${word} `)
      : text.indexOf(` ${word} `);
  };
  return [...NEW, ...NOT_NEW].filter((word) => at(word) !== -1).sort((a, b) => at(a) - at(b));
}

/** True when the words are of both kinds, as when a trial takes one cancer newly found and another that came back. */
const areBoth = (words: readonly string[]) =>
  words.some((word) => NEW.includes(word)) && words.some((word) => NOT_NEW.includes(word));

export interface TitleSays {
  words: string[];
  /** The words are from the longer, official title, which the list and the page do not show. */
  full: boolean;
  both: boolean;
}

/** The official title is read only when the shown one says nothing, or only half of what the official one does. */
export function titleSays({ title, official }: Pick<Study, "title" | "official">): TitleSays {
  const [shown, whole] = [wordsIn(title), wordsIn(official ?? "")];
  const full = shown.length === 0 ? whole.length > 0 : !areBoth(shown) && areBoth(whole);
  const words = full ? whole : shown;
  return { words, full, both: areBoth(words) };
}

/** “a”, “a” and “b”, or “a”, “b” and “c”. */
export function quoted(words: readonly string[]): string {
  const each = words.map((word) => `\u201c${word}\u201d`);
  return each.length < 2 ? each.join("") : `${each.slice(0, -1).join(", ")} and ${each.at(-1)}`;
}
