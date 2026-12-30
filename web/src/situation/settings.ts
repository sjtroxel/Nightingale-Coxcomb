/** What the host's settings say (Phase 6.6 IMPLEMENTATION doc section 9). Anything but a value named here means "off". */
import { LIMITS } from "./limits.js";
import type { Limits } from "./limits.js";
import { madeUpReader } from "./reader.js";
import type { Reader } from "./reader.js";

export interface Settings {
  reader: Reader | null;
  limits: Limits;
}

/**
 * `SITUATION` is the switch. `made-up` answers without a model, and only where the public can't come. A preview may also
 * lower the limits with `SITUATION_LIMITS` ("3,2": three a day, two from an address), so that each can be reached on purpose.
 */
export function settingsFrom(env: Readonly<Record<string, string | undefined>>): Settings {
  const isPublic = env["VERCEL_ENV"] === "production";
  const reader = env["SITUATION"] === "made-up" && !isPublic ? madeUpReader : null;
  const lower = /^(\d{1,3}),(\d{1,3})$/.exec(env["SITUATION_LIMITS"] ?? "");
  if (isPublic || lower === null) return { reader, limits: LIMITS };
  return {
    reader,
    limits: {
      day: Math.min(LIMITS.day, Number(lower[1])),
      address: Math.min(LIMITS.address, Number(lower[2])),
    },
  };
}
