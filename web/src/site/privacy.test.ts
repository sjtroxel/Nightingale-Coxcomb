// @vitest-environment node
import { describe, expect, it } from "vitest";
import { ALLOWED, findPrivate } from "../../scripts/privacy.mjs";
import { ALSF, CRISIS, EMERGENCY, NCI } from "./contacts";

const kinds = (text: string) => findPrivate(text).map((hit) => hit.kind);

describe("the search for private details", () => {
  it.each([
    "write to someone@example.org today",
    "call (573) 555-0100",
    "call 573-555-0100.",
    "call +1 573 555 0100",
    "call 1.573.555.0100",
    "call 1-800-4-FLOWERS",
    "call 1-800-422-6238",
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

  // A number joins this list only after someone reads it on its owner's own site, that day.
  it("allows the two services on the help page and the 988 Lifeline and 911, and nothing else", () => {
    const { phone, digits, dial, email } = NCI;
    expect([...ALLOWED].sort()).toEqual(
      [
        ...[phone, digits, dial, dial.replace("tel:", ""), email],
        ...[ALSF.phone, ALSF.dial, ALSF.dial.replace("tel:", ""), ALSF.email],
        CRISIS.dial,
        EMERGENCY.dial,
      ].sort(),
    );
    expect(kinds(`<a href="${NCI.dial}">Call ${NCI.phone}</a>`)).toEqual([]);
    expect(kinds('<a href="tel:+18004226238">Call 1-800-4-CANCEL</a>').length).toBeGreaterThan(1);
  });

  it("knows an allowed number with words after it, and still finds one run on into another", () => {
    expect(kinds(`Call ${NCI.phone} (${NCI.digits})`)).toEqual([]);
    expect(kinds(`${NCI.phone} 555`).length).toBeGreaterThan(0);
  });

  it("dials what the letters spell", () => {
    const keys = ["ABC", "DEF", "GHI", "JKL", "MNO", "PQRS", "TUV", "WXYZ"];
    const digits = NCI.phone
      .replaceAll("-", "")
      .replace(/[A-Z]/g, (letter) => String(keys.findIndex((key) => key.includes(letter)) + 2));
    expect(NCI.dial).toBe(`tel:+${digits}`);
    expect(NCI.digits.replaceAll("-", "")).toBe(digits);
    expect(ALSF.dial).toBe(`tel:+1${ALSF.phone.replaceAll("-", "")}`);
  });
});
