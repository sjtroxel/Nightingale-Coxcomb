/**
 * The site's one function, at /api/beside/ (Phase 6.6 IMPLEMENTATION doc section 8). All it does is hand `serve` what the host
 * gives: the trials' rules that the build wrote, the host's cache, its settings and its log.
 */
import { readFileSync } from "node:fs";
import { getCache } from "@vercel/functions";
import type { Counts } from "../src/situation/limits.js";
import type { Packed } from "../src/situation/rules.js";
import { serve } from "../src/situation/serve.js";
import { settingsFrom } from "../src/situation/settings.js";

let packed: Packed | null = null;
const { reader, limits } = settingsFrom(process.env);

const counts: Counts = {
  get: (key) => getCache().get(key),
  set: (key, value, options) => getCache().set(key, value, options),
};

export default {
  fetch: serve({
    reader,
    limits,
    counts,
    // Read once, when first needed, and kept while this copy of the function lives.
    packed: () =>
      (packed ??= JSON.parse(
        readFileSync(new URL("../build/rules.json", import.meta.url), "utf8"),
      ) as Packed),
    secret: process.env["ANTHROPIC_API_KEY"] ?? process.env["VERCEL_DEPLOYMENT_ID"] ?? "preview",
    now: () => new Date(),
    print: (line) => console.log(line),
  }),
};
