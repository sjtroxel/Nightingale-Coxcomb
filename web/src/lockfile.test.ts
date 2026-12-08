// @vitest-environment node
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

/**
 * Added 2026-12-08 after C5's CI run failed (Phase 1.5 IMPLEMENTATION doc section 14a, the C5 fix). npm 11 on his
 * laptop wrote a lock file that left out two packages one optional package names (`@emnapi/core` and
 * `@emnapi/runtime`, under Rolldown's WebAssembly fallback); npm 10.9.3, the npm that ships with CI's Node 22.20.0,
 * refuses such a lock in `npm ci`. Local `npm ci` (npm 11) passed it, so only CI saw the failure. This test is the
 * check npm 10 makes: every dependency of every package in the lock is itself in the lock, where Node would find it.
 * The lock is written with `npx npm@10.9.3 install` from web/.
 */
interface LockPackage {
  dependencies?: Record<string, string>;
  optionalDependencies?: Record<string, string>;
  devDependencies?: Record<string, string>;
}

const lock = JSON.parse(readFileSync(new URL("../package-lock.json", import.meta.url), "utf8")) as {
  lockfileVersion: number;
  packages: Record<string, LockPackage>;
};

/** Where Node would look for `name` from the package at `path`: its own node_modules, then each parent's. */
function resolves(path: string, name: string): boolean {
  let at = path;
  for (;;) {
    const candidate = at === "" ? `node_modules/${name}` : `${at}/node_modules/${name}`;
    if (candidate in lock.packages) return true;
    if (at === "") return false;
    const cut = at.lastIndexOf("/node_modules/");
    at = cut === -1 ? "" : at.slice(0, cut);
  }
}

describe("package-lock.json", () => {
  it("is lockfile version 3", () => {
    expect(lock.lockfileVersion).toBe(3);
  });

  it("holds every dependency of every package it lists (what npm 10's `npm ci` checks)", () => {
    const missing: string[] = [];
    for (const [path, entry] of Object.entries(lock.packages)) {
      const names = {
        ...entry.dependencies,
        ...entry.optionalDependencies,
        ...(path === "" ? entry.devDependencies : {}),
      };
      for (const name of Object.keys(names)) {
        if (!resolves(path, name)) missing.push(`${path || "(root)"} -> ${name}`);
      }
    }
    expect(missing).toEqual([]);
  });
});
