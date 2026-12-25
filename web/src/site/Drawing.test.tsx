// @vitest-environment node
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Drawing } from "./Drawing";
import { DRAWINGS, STORY_IDS } from "./drawings";

const STORIES = fileURLToPath(new URL("../../../demo/stories/", import.meta.url));
const CSS = readFileSync(fileURLToPath(new URL("./drawings.css", import.meta.url)), "utf8");
const markup = STORY_IDS.map((story) => renderToStaticMarkup(<Drawing story={story} />));

describe("the crayon drawings", () => {
  it("are one for each frozen story, and no more", () => {
    const folders = readdirSync(STORIES).filter((name) => existsSync(`${STORIES}${name}/story-v1.json`));
    expect([...STORY_IDS].sort()).toEqual(folders.sort());
    expect(Object.keys(DRAWINGS).sort()).toEqual(folders.sort());
  });

  it("each say what they show, and none says it shows a child", () => {
    for (const { alt } of Object.values(DRAWINGS)) {
      expect(alt).toMatch(/^A drawing of .+\.$/);
      expect(alt).not.toMatch(/\b(child|girl|boy|kid|hospital|Nora|Sam|Jess|Lily)\b/i);
    }
  });

  it("carry no inline style, no script and nothing from another host", () => {
    for (const svg of markup) {
      expect(svg).not.toMatch(/\sstyle=|<script|<image|href=/i);
      expect(svg.match(/url\([^)]*\)/g)!.every((u) => u.startsWith("url(#crayon-"))).toBe(true);
    }
  });

  it("can share a page: no id is used twice, and every one asked for exists", () => {
    const page = markup.join("");
    const ids = [...page.matchAll(/\sid="([^"]+)"/g)].map((m) => m[1]!);
    expect(new Set(ids).size).toBe(ids.length);
    for (const [, used] of page.matchAll(/url\(#([^)]+)\)/g)) expect(ids).toContain(used);
  });

  it("have a rule in the stylesheet for every class they use", () => {
    const classes = new Set(
      [...markup.join("").matchAll(/class="([^"]+)"/g)].flatMap((m) => m[1]!.split(" ")),
    );
    for (const name of classes) expect(CSS).toMatch(new RegExp(`\\.${name}[\\s,{]`));
  });
});
