/**
 * The site's one function, at /api/beside/ (Phase 6.6 IMPLEMENTATION doc section 8). All it does is hand `serve` what the host
 * gives: the trials' rules and the prompt that the build wrote, the host's cache, its settings and its log.
 */
import { readFileSync } from "node:fs";
import { getCache } from "@vercel/functions";
import type { Counts } from "../src/situation/limits.js";
import type { Prompt } from "../src/situation/request.js";
import type { Packed } from "../src/situation/rules.js";
import { serve } from "../src/situation/serve.js";
import { settingsFrom } from "../src/situation/settings.js";

/** Reads a file of the build's once, when it is first needed, and keeps it while this copy of the function lives. */
function once<T>(name: string): () => T {
  let read: T | null = null;
  return () => (read ??= JSON.parse(readFileSync(new URL(`../build/${name}`, import.meta.url), "utf8")) as T);
}

const { reader, limits } = settingsFrom(process.env, once<Prompt>("prompt.json"));

const counts: Counts = {
  get: (key) => getCache().get(key),
  set: (key, value, options) => getCache().set(key, value, options),
};

export default {
  fetch: serve({
    reader,
    limits,
    counts,
    packed: once<Packed>("rules.json"),
    secret: process.env["ANTHROPIC_API_KEY"] ?? process.env["VERCEL_DEPLOYMENT_ID"] ?? "preview",
    now: () => new Date(),
    print: (line) => console.log(line),
  }),
};
