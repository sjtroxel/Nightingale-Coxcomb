/**
 * What a trial's rules are compared by, and how its whole text is shown (Phase 6.5 IMPLEMENTATION doc section 8). The
 * build and the reader's browser both use these, so there is one version of each.
 */

/**
 * A short sum of a text: its length and a 32-bit FNV-1a over its UTF-16 units. It notices a change; nobody is being
 * defended against, and `crypto.subtle` does not exist on a page served over plain http.
 */
export function sumOf(text: string): string {
  let hash = 0x811c9dc5;
  for (let at = 0; at < text.length; at += 1) hash = Math.imul(hash ^ text.charCodeAt(at), 0x01000193);
  return `${text.length}-${(hash >>> 0).toString(16)}`;
}

/**
 * The lines of a trial's text as a person wrote them: without the marks that ClinicalTrials.gov's format puts before a
 * sign, and with the spaces that say which line belongs to which.
 */
export function linesOf(text: string): string[] {
  return text
    .replace(/<!--.*?-->/g, "")
    .replace(/\\([!-/:-@[-`{-~])/g, "$1")
    .replaceAll("&lt;", "<")
    .replaceAll("&gt;", ">")
    .replaceAll("&amp;", "&")
    .split("\n")
    .map((line) => line.trimEnd())
    .filter((line) => line !== "");
}
