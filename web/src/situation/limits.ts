/**
 * The counts the function keeps (Phase 6.6 IMPLEMENTATION doc section 9): readings in a day, and readings from one address in ten
 * minutes. Numbers only, in the host's own cache. They can run a little low, because two readings at one moment may count as
 * one and the cache may drop an entry. What holds whatever happens here is the monthly maximum on the key itself.
 */
import { createHmac } from "node:crypto";

/** The part of Vercel's runtime cache that is used. */
export interface Counts {
  get(key: string): Promise<unknown>;
  set(key: string, value: number, options: { ttl: number }): Promise<void>;
}

export interface Limits {
  /** Readings in one day, everyone together. */
  day: number;
  /** Readings from one address in ten minutes. A hospital's visitors share one. */
  address: number;
}
export const LIMITS: Limits = { day: 250, address: 10 };

const WINDOW_SECONDS = 600;
const DAY_SECONDS = 86_400;
/** After Anthropic said that it will answer nobody for now, the box stays closed this long before it tries again. */
const REST_SECONDS = 3_600;

/** The day in New York, so that "tomorrow" on the page is the reader's own, or within a few hours of it. */
export const dayOf = (now: Date): string =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York", dateStyle: "short" }).format(now);

const dayKey = (now: Date) => `situation-day-${dayOf(now)}`;
const REST_KEY = "situation-rest";
/** Why it rests: the month's maximum is met, or the key was turned off or has no money behind it. The cache holds numbers only. */
const RESTS = { month: 1, off: 2 } as const;
export type Rest = keyof typeof RESTS;

/** An address as it is counted. Someone with one IPv6 address has a whole block of them, so the block counts as one. */
export function blockOf(address: string): string {
  if (!address.includes(":")) return address;
  const [head = "", tail] = address.toLowerCase().split("::");
  const front = head === "" ? [] : head.split(":");
  const back = tail === undefined || tail === "" ? [] : tail.split(":");
  const gap = tail === undefined ? 0 : Math.max(0, 8 - front.length - back.length);
  return [...front, ...Array<string>(gap).fill("0"), ...back]
    .slice(0, 4)
    .map((part) => part.replace(/^0+(?=.)/, ""))
    .join(":");
}

/** The address is never written down: only a scrambled form of it, which needs the secret, and for ten minutes. */
const addressKey = (address: string, now: Date, secret: string) => {
  const window = Math.floor(now.getTime() / 1000 / WINDOW_SECONDS);
  return `situation-from-${createHmac("sha256", secret)
    .update(`${window} ${blockOf(address)}`)
    .digest("hex")
    .slice(0, 32)}`;
};

const countOf = (value: unknown): number => (typeof value === "number" && value > 0 ? value : 0);

/** Why the box is closed for everyone now, or null when it is open. */
export async function closed(counts: Counts, limits: Limits, now: Date): Promise<"day" | Rest | null> {
  const [rest, day] = await Promise.all([counts.get(REST_KEY), counts.get(dayKey(now))]);
  if (rest === RESTS.month) return "month";
  if (rest === RESTS.off) return "off";
  return countOf(day) >= limits.day ? "day" : null;
}

/** Counts one reading and says null, or says which limit leaves no room for it, and then counts nothing. */
export async function take(
  counts: Counts,
  limits: Limits,
  { address, now, secret }: { address: string; now: Date; secret: string },
): Promise<"day" | "address" | Rest | null> {
  const mine = addressKey(address, now, secret);
  const [shut, from, day] = await Promise.all([
    closed(counts, limits, now),
    counts.get(mine),
    counts.get(dayKey(now)),
  ]);
  if (shut !== null) return shut;
  if (countOf(from) >= limits.address) return "address";
  await Promise.all([
    counts.set(mine, countOf(from) + 1, { ttl: WINDOW_SECONDS }),
    counts.set(dayKey(now), countOf(day) + 1, { ttl: DAY_SECONDS }),
  ]);
  return null;
}

/** Remembers for an hour why nobody gets an answer, so that the next reader is told before they write. */
export const rest = (counts: Counts, why: Rest): Promise<void> =>
  counts.set(REST_KEY, RESTS[why], { ttl: REST_SECONDS });
