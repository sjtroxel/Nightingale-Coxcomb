import { execFileSync } from "node:child_process";
import { readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";
import type { ViteUserConfig } from "vitest/config";
import type { Plugin } from "vite";

// The policy and the headers the deploy serves (Phase 1.5 IMPLEMENTATION doc section 12.5), word for word. They are
// stated again in vercel.json, which is what Vercel reads; a test (src/headers.test.ts) holds the two sets equal.
// `npm run preview` serves the production build under this set, so a request or inline style the policy forbids shows
// up here, not after a deploy.
const CONTENT_SECURITY_POLICY = [
  "default-src 'none'",
  "script-src 'self'",
  "style-src 'self'",
  "img-src 'self'",
  "font-src 'self'",
  // The one other host a reader's browser may ask, and only from the finder and its trials' pages (Phase 6.5).
  "connect-src 'self' https://clinicaltrials.gov",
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

/**
 * `vite preview` answers an address it does not have with an empty 404. Vercel serves `404.html` for one, so this does the
 * same, under the same headers. And an address typed without its last slash (`/help`) goes to the page, as Vercel does
 * with `trailingSlash` in vercel.json.
 */
function notFoundPage(): Plugin {
  return {
    name: "not-found-page",
    configurePreviewServer(server) {
      const dist = join(server.config.root, server.config.build.outDir);
      server.middlewares.use((request, response, next) => {
        const [address, query] = (request.url ?? "/").split("?");
        if (!/^\/(?:[^/]+\/)*[^/.]+$/.test(address!)) return next();
        response.statusCode = 308;
        for (const [name, value] of Object.entries(SECURITY_HEADERS)) response.setHeader(name, value);
        response.setHeader("Location", `${address}/${query === undefined ? "" : `?${query}`}`);
        response.end();
      });
      // Run after Vite's own lookup of folders' index.html, and before it gives up.
      return () => {
        server.middlewares.use((request, response, next) => {
          const address = (request.url ?? "/").split(/[?#]/)[0]!;
          const file = join(dist, address.endsWith("/") ? `${address}index.html` : address);
          if (statSync(file, { throwIfNoEntry: false })?.isFile()) return next();
          response.statusCode = 404;
          for (const [name, value] of Object.entries(SECURITY_HEADERS)) response.setHeader(name, value);
          response.setHeader("Content-Type", "text/html; charset=utf-8");
          response.end(readFileSync(join(dist, "404.html")));
        });
      };
    },
  };
}

/**
 * Puts each of the reader's scripts in a function of its own. They are classic scripts, so their outermost names are the page's:
 * two on one page, each shortened to `e`, broke each other (2026-12-31).
 */
function eachOnItsOwn(): Plugin {
  return {
    name: "each-on-its-own",
    generateBundle(_, bundle) {
      for (const file of Object.values(bundle))
        if (file.type === "chunk") file.code = `(()=>{${file.code.trim()}\n})();\n`;
    },
  };
}

/** More than any browser check asks for: the limits are tried on a preview and in the tests, not here. */
const NO_LIMIT = { day: Infinity, address: Infinity };

/**
 * `vite preview` answers `/api/beside/` with the site's own function (src/situation/serve.ts) and its made-up reader, as the build
 * left them, so that the whole box can be used on a laptop and in CI. It asks no model and nobody else.
 */
function situationFunction(): Plugin {
  return {
    name: "situation-function",
    configurePreviewServer(server) {
      const { root: web } = server.config;
      let run: Promise<(request: Request) => Promise<Response>> | null = null;
      const load = async () => {
        const site = await import(pathToFileURL(join(web, "node_modules/.site-build/render.js")).href);
        const packed = JSON.parse(readFileSync(join(web, "build/rules.json"), "utf8"));
        return site.serve({
          reader: site.madeUpReader,
          packed: () => packed,
          counts: { get: async () => null, set: async () => {} },
          limits: NO_LIMIT,
          secret: "a laptop",
          now: () => new Date(),
          print: () => {},
        });
      };
      server.middlewares.use((request, response, next) => {
        if (request.url !== "/api/beside/") return next();
        const answer = async () => {
          const parts: Buffer[] = [];
          for await (const part of request) parts.push(part as Buffer);
          const { method = "GET" } = request;
          const reply = await (
            await (run ??= load())
          )(
            new Request(`http://${request.headers.host}/api/beside/`, {
              method,
              headers: Object.entries(request.headers).map(([name, value]) => [name, String(value)]),
              ...(method === "POST" && { body: Buffer.concat(parts) }),
            }),
          );
          response.statusCode = reply.status;
          for (const [name, value] of [...Object.entries(SECURITY_HEADERS), ...reply.headers])
            response.setHeader(name, value);
          response.end(await reply.text());
        };
        answer().catch(next);
      });
    },
  };
}

/**
 * The whole configuration, from the git state it is given (so a test can hand it a made-up one). `npm run build` runs it
 * twice: once for the stylesheet, its fonts and pictures and the reader's scripts, and once, as an SSR build, for the
 * code that writes the pages (src/site/render.tsx), which `scripts/prerender.mjs` then runs.
 */
export function configFor(git: Git, isSsrBuild = false): ViteUserConfig {
  const state = readBuildState(git);
  return {
    plugins: [react(), ...(isSsrBuild ? [] : [eachOnItsOwn()]), situationFunction(), notFoundPage()],
    // Pages are files in folders, not one app: an unknown address is a 404, never the home page.
    appType: "mpa",
    // Two constants, replaced at build time (src/build.ts reads them). Tests never read the real git state through
    // the page: they hand the page a made-up one.
    define: {
      __BUILD_COMMIT__: JSON.stringify(state.commit),
      __BUILD_DIRTY__: JSON.stringify(state.dirty),
    },
    build: isSsrBuild
      ? { outDir: "node_modules/.site-build", emptyOutDir: true, copyPublicDir: false, sourcemap: false }
      : {
          // Nothing is inlined as a data: URI, and no preload polyfill (the polyfill is an inline script).
          assetsInlineLimit: 0,
          modulePreload: { polyfill: false },
          sourcemap: false,
          // scripts/prerender.mjs reads the hashed names from the manifest and then removes it: it does not ship.
          manifest: true,
          rolldownOptions: {
            input: {
              site: "src/site/site.css",
              print: "src/site/print.css",
              mode: "src/site/mode.ts",
              page: "src/site/page.ts",
              trial: "src/site/finder/trial.ts",
              situation: "src/site/finder/situation.ts",
              search: "src/site/finder/search.ts",
            },
          },
        },
    preview: { headers: SECURITY_HEADERS },
    test: {
      environment: "jsdom",
      // Each worker holds whole pages in memory. With one for every core, 22 of them brought down a laptop with 16 GB, which
      // Windows and Linux share (2026-12-28). So there are few, and each has to clear up after itself.
      maxWorkers: process.env["CI"] ? 4 : 2,
      execArgv: ["--max-old-space-size=768"],
      // An accessibility check of a long page took over 5 seconds on a slow CI machine, and the 26 after it then failed too,
      // because axe was still running (2026-12-28).
      testTimeout: 60_000,
      include: ["src/**/*.test.ts", "src/**/*.test.tsx"],
      // Only the stylesheets that code reads as text (src/site/preview.tsx); the rest are left out.
      css: { include: /\?raw$/ },
    },
  };
}

export default defineConfig(({ isSsrBuild }) => configFor(runGit, isSsrBuild));
