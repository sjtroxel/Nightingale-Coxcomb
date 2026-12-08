import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import type { ViteUserConfig } from "vitest/config";

// The policy and the headers the deploy serves (Phase 1.5 IMPLEMENTATION doc section 12.5), word for word. They are
// stated again in vercel.json, which is what Vercel reads; a test (src/headers.test.ts) holds the two sets equal.
// `npm run preview` serves the production build under this set, so a request or inline style the policy forbids shows
// up here, not after a deploy.
const CONTENT_SECURITY_POLICY = [
  "default-src 'none'",
  "script-src 'self'",
  "style-src 'self'",
  "img-src 'self'",
  "base-uri 'none'",
  "form-action 'none'",
  "frame-ancestors 'none'",
].join("; ");

export const SECURITY_HEADERS: Record<string, string> = {
  "X-Robots-Tag": "noindex",
  "Content-Security-Policy": CONTENT_SECURITY_POLICY,
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
};

export type Git = (args: string[]) => string;

export interface BuildState {
  /** The full SHA of HEAD. */
  commit: string;
  /** True when `git status --porcelain` lists anything: a change, a staged file or an untracked file. */
  dirty: boolean;
}

const root = fileURLToPath(new URL(".", import.meta.url));

/** Runs git in this folder (`web/`), which sits inside the repository. */
const runGit: Git = (args) =>
  execFileSync("git", args, { cwd: root, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] });

/**
 * The commit the page is built from, and whether the tree was clean (IMPLEMENTATION doc section 12.5). The page shows
 * both. A build with no commit to show is refused: a page that did not say what it was built from would break the
 * promise that every public number can be traced to its code.
 */
export function readBuildState(git: Git): BuildState {
  let head: string;
  let status: string;
  try {
    head = git(["rev-parse", "HEAD"]).trim();
    status = git(["status", "--porcelain"]);
  } catch (error) {
    const reason = error instanceof Error ? error.message.split("\n")[0] : String(error);
    throw new Error(
      "The page shows the commit it was built from, and there is none to show: this folder is not inside a " +
        `git checkout, or git is not available (${reason}). Build from a clone of the repository.`,
    );
  }
  if (!/^[0-9a-f]{40}$/.test(head)) {
    throw new Error(
      `git rev-parse HEAD did not return a commit SHA; the page cannot say what it was built from.`,
    );
  }
  return { commit: head, dirty: status.trim() !== "" };
}

/** The whole configuration, from the git state it is given (so a test can hand it a made-up one). */
export function configFor(git: Git): ViteUserConfig {
  const state = readBuildState(git);
  return {
    plugins: [react()],
    // Two constants, replaced at build time (src/build.ts reads them). Tests never read the real git state through
    // the page: they hand the page a made-up one.
    define: {
      __BUILD_COMMIT__: JSON.stringify(state.commit),
      __BUILD_DIRTY__: JSON.stringify(state.dirty),
    },
    build: {
      // Nothing is inlined as a data: URI, and no preload polyfill (the polyfill is an inline script).
      assetsInlineLimit: 0,
      modulePreload: { polyfill: false },
      cssCodeSplit: false,
      sourcemap: false,
    },
    preview: { headers: SECURITY_HEADERS },
    test: {
      environment: "jsdom",
      include: ["src/**/*.test.ts", "src/**/*.test.tsx"],
      css: false,
    },
  };
}

export default defineConfig(() => configFor(runGit));
