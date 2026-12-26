import type { Say } from "../words";

export type PictureKind = "home" | "story" | "trial";

/**
 * The lit window's still picture behind a page: the kitchen table (home and story pages) or the printed page (trials).
 * It is a CSS background set beside the colors, so that only the one in use is fetched and the switch changes it; a
 * `<picture>` element could not follow the switch. The words say what it shows in both morning and night.
 */
export function Picture({ say, kind }: { say: Say; kind: PictureKind }) {
  return (
    <div
      className={`picture picture-${kind}`}
      role="img"
      aria-label={say(kind === "trial" ? "picture-page" : "picture-table")}
    />
  );
}
