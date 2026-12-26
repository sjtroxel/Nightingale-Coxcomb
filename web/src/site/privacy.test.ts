// @vitest-environment node
import { describe, expect, it } from "vitest";
import { ALLOWED, findPrivate } from "../../scripts/privacy.mjs";

const kinds = (text: string) => findPrivate(text).map((hit) => hit.kind);

describe("the search for private details", () => {
  it.each([
    "write to someone@example.org today",
    "call (573) 555-0100",
    "call 573-555-0100.",
    "call +1 573 555 0100",
    "call 1.573.555.0100",
    "call 1-800-4-CANCER",
    "call 1-800-422-6237",
    "+44 20 7946 0958",
    '<a href="tel:5735550100">',
  ])("finds %s", (text) => {
    expect(kinds(text).length).toBeGreaterThan(0);
  });

  it.each([
    "NCT01853631",
    "copied on 2026-12-21 at 2026-12-21T10:00:04",
    "ANC 1000-1500 and platelets 75,000-100,000",
    "at least 100 - 200 - 1000 cells",
    "0123456789abcdef0123456789abcdef01234567",
    "/assets/eb-garamond-BH7YY5zq.woff2",
    "aged 1 to 21 years",
  ])("leaves %s alone", (text) => {
    expect(kinds(text)).toEqual([]);
  });

  it("allows nothing yet: the help page's numbers come in step 5", () => {
    expect(ALLOWED).toEqual([]);
  });
});
