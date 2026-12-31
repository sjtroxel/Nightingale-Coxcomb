// @vitest-environment node
import { describe, expect, it } from "vitest";
import { LIMITS, blockOf, closed, dayOf, rest, take } from "./limits";
import { madeUpCounts } from "./testing";

const secret = "a secret";
const at = (time: string) => new Date(time);
const noon = at("2027-01-20T17:00:00Z");

describe("the counts", () => {
  it("stop one address at its limit, and nobody else", async () => {
    const counts = madeUpCounts();
    const from = (address: string, now = noon) => take(counts, LIMITS, { address, now, secret });
    for (let i = 0; i < LIMITS.address; i += 1) expect(await from("203.0.113.7")).toBeNull();
    expect(await from("203.0.113.7")).toBe("address");
    expect(await from("203.0.113.8")).toBeNull();
    // Ten minutes later there is room again.
    expect(await from("203.0.113.7", at("2027-01-20T17:10:00Z"))).toBeNull();
  });

  it("stop everyone at the day's limit, until the next day", async () => {
    const counts = madeUpCounts();
    const limits = { day: 3, address: 10 };
    for (const n of [1, 2, 3])
      expect(await take(counts, limits, { address: `203.0.113.${n}`, now: noon, secret })).toBeNull();
    expect(await closed(counts, limits, noon)).toBe("day");
    expect(await take(counts, limits, { address: "203.0.113.4", now: noon, secret })).toBe("day");
    expect(await closed(counts, limits, at("2027-01-21T17:00:00Z"))).toBeNull();
  });

  it("don't count a reading that was refused", async () => {
    const counts = madeUpCounts();
    const limits = { day: 5, address: 1 };
    await take(counts, limits, { address: "203.0.113.7", now: noon, secret });
    for (let i = 0; i < 9; i += 1) await take(counts, limits, { address: "203.0.113.7", now: noon, secret });
    expect(await closed(counts, limits, noon)).toBeNull();
  });

  it.each(["month", "off"] as const)("stay closed once Anthropic answers nobody: %s", async (why) => {
    const counts = madeUpCounts();
    await rest(counts, why);
    expect(await closed(counts, LIMITS, noon)).toBe(why);
    expect(await take(counts, LIMITS, { address: "203.0.113.7", now: noon, secret })).toBe(why);
  });

  it("hold no address, whole or in part, and nothing but numbers", async () => {
    const counts = madeUpCounts();
    await take(counts, LIMITS, { address: "203.0.113.7", now: noon, secret });
    await take(counts, LIMITS, { address: "2001:db8:1:2:3:4:5:6", now: noon, secret });
    const kept = JSON.stringify([...counts.kept]);
    expect(kept).not.toMatch(/203|113|2001|db8/);
    for (const value of counts.kept.values()) expect(typeof value.value).toBe("number");
    // The same address under another secret is another key: without the secret nobody can look one up.
    const others = madeUpCounts();
    await take(others, LIMITS, { address: "203.0.113.7", now: noon, secret: "another" });
    const from = (c: typeof counts) => [...c.kept.keys()].filter((key) => key.includes("from"));
    expect(from(counts)).not.toContain(from(others)[0]);
  });

  it("are let go of: an address after ten minutes, a day after a day", async () => {
    const counts = madeUpCounts();
    await take(counts, LIMITS, { address: "203.0.113.7", now: noon, secret });
    const ttl = Object.fromEntries([...counts.kept].map(([key, { ttl }]) => [key.split("-")[1], ttl]));
    expect(ttl).toEqual({ from: 600, day: 86_400 });
  });
});

describe("a day", () => {
  it("is New York's", () => {
    expect(dayOf(at("2027-01-20T04:59:00Z"))).toBe("2027-01-19");
    expect(dayOf(at("2027-01-20T05:00:00Z"))).toBe("2027-01-20");
  });
});

describe("an address", () => {
  it.each([
    ["203.0.113.7", "203.0.113.7"],
    ["2001:db8:1:2:3:4:5:6", "2001:db8:1:2"],
    ["2001:DB8:1:2::9", "2001:db8:1:2"],
    ["2001:0db8:0001:0002:0:0:0:1", "2001:db8:1:2"],
    ["2001:db8::1", "2001:db8:0:0"],
    ["::1", "0:0:0:0"],
    ["", ""],
  ])("%s counts as %s", (address, block) => {
    expect(blockOf(address)).toBe(block);
  });
});
