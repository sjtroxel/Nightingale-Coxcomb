// @vitest-environment node
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { SECURITY_HEADERS, configFor } from "../vite.config";

const VERCEL = JSON.parse(
  readFileSync(fileURLToPath(new URL("../vercel.json", import.meta.url)), "utf8"),
) as {
  framework: string;
  buildCommand: string;
  outputDirectory: string;
  trailingSlash: boolean;
  headers: { source: string; headers: { key: string; value: string }[] }[];
};

// The policy of IMPLEMENTATION doc section 12.5, written out here a third time so that a change to it has to be
// made on purpose in all three places.
const POLICY =
  "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self' https://clinicaltrials.gov; base-uri 'none'; form-action 'none'; frame-ancestors 'none'";

const git = (args: string[]) => (args[0] === "rev-parse" ? "0".repeat(40) : "");

describe("the headers", () => {
  it("are the same set in vercel.json and in the preview server", () => {
    expect(VERCEL.headers).toHaveLength(1);
    const deployed = Object.fromEntries(VERCEL.headers[0]!.headers.map((h) => [h.key, h.value]));
    expect(VERCEL.headers[0]!.headers).toHaveLength(Object.keys(deployed).length); // no key twice
    const previewed = configFor(git).preview?.headers;
    expect(previewed).toEqual(deployed);
    expect(SECURITY_HEADERS).toEqual(deployed);
  });

  it("apply to every path", () => {
    expect(VERCEL.headers[0]!.source).toBe("/(.*)");
  });

  it("are exactly the four the doc names, with the policy word for word", () => {
    expect(SECURITY_HEADERS).toEqual({
      "X-Robots-Tag": "noindex",
      "Content-Security-Policy": POLICY,
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "no-referrer",
    });
  });

  it("sit beside the build settings that keep the build from depending on the dashboard", () => {
    expect(VERCEL.framework).toBe("vite");
    expect(VERCEL.buildCommand).toBe("npm run build");
    expect(VERCEL.outputDirectory).toBe("dist");
    // An address typed without its last slash goes to the page (his phone, 2026-12-27).
    expect(VERCEL.trailingSlash).toBe(true);
  });
});
