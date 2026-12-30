// @vitest-environment node
import { fileURLToPath } from "node:url";
import { getFileInfo } from "prettier";
import { describe, expect, it } from "vitest";

const WEB = fileURLToPath(new URL("..", import.meta.url));
const ignoreFile = `${WEB}.prettierignore`;

/** Whether Prettier, run from web/ with its ignore file, leaves this path alone. */
async function ignored(path: string): Promise<boolean> {
  return (await getFileInfo(`${WEB}${path}`, { ignorePath: ignoreFile })).ignored;
}

describe(".prettierignore", () => {
  // `make score` writes src/data/page.json and `make score-check` compares it byte for byte (Phase 1.5
  // IMPLEMENTATION doc section 11). Today's file happens to be in Prettier's own layout, so a reformat would change
  // nothing; this test is what keeps it that way if the file's shape ever grows past that.
  it("leaves the page's data file alone", async () => {
    expect(await ignored("src/data/page.json")).toBe(true);
  });

  it("leaves npm's lock file, the build and the installed packages alone", async () => {
    expect(await ignored("package-lock.json")).toBe(true);
    expect(await ignored("dist/index.html")).toBe(true);
    expect(await ignored("build/rules.json")).toBe(true);
    expect(await ignored("node_modules/react/index.js")).toBe(true);
  });

  // Added 2026-12-08: after `vercel link` and `make deploy-check`, web/.vercel/output holds Vercel's build, which
  // Prettier would otherwise check and fail on.
  it("leaves Vercel's folder alone", async () => {
    expect(await ignored(".vercel/output/static/index.html")).toBe(true);
    expect(await ignored(".vercel/project.json")).toBe(true);
  });

  it("does not ignore the page's own source", async () => {
    expect(await ignored("src/App.tsx")).toBe(false);
    expect(await ignored("src/copy.json")).toBe(false);
    expect(await ignored("vercel.json")).toBe(false);
  });
});
