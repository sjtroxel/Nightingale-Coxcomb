// @vitest-environment node
import { describe, expect, it } from "vitest";
import { STORY_IDS } from "./drawings";
import { NOT_FOUND, STORIES, fileOf, routesFor, storyPath, trialPath } from "./routes";

const sampled = new Map(STORIES.map((story) => [story.id, ["NCT1", "NCT2"]]));

describe("the addresses", () => {
  it("have the four stories in the site's order", () => {
    expect(STORIES.map((s) => [s.id, s.slug, s.name, s.age])).toEqual([
      ["all", "nora", "Nora", "four"],
      ["medullo", "sam", "Sam", "nine"],
      ["osteo", "jess", "Jess", "fifteen"],
      ["nb", "lily", "Lily", "six"],
    ]);
    expect(STORIES.map((s) => s.id)).toEqual([...STORY_IDS]);
  });

  it("end in a slash, apart from the page Vercel serves for an address it lacks", () => {
    for (const route of routesFor(sampled)) {
      if (route.path !== NOT_FOUND) expect(route.path).toMatch(/^\/(?:.*\/)?$/);
    }
  });

  it("put each sampled trial under its story", () => {
    const paths = routesFor(sampled).map((route) => route.path);
    expect(paths).toHaveLength(4 + 4 * 2 + 4);
    expect(paths).toContain(trialPath("nora", "NCT1"));
    expect(trialPath("nora", "NCT1")).toBe(`${storyPath("nora")}NCT1/`);
    expect(new Set(paths).size).toBe(paths.length);
  });

  it("are files of dist/: a folder's index.html, and 404.html at the top", () => {
    expect(fileOf("/")).toBe("index.html");
    expect(fileOf("/stories/nora/")).toBe("stories/nora/index.html");
    expect(fileOf(NOT_FOUND)).toBe("404.html");
  });
});
