/** Made-up parts for the tests: a cache that remembers what was asked of it. */
import type { Counts } from "./limits";

export function madeUpCounts(): Counts & { kept: Map<string, { value: number; ttl: number }> } {
  const kept = new Map<string, { value: number; ttl: number }>();
  return {
    kept,
    get: async (key) => kept.get(key)?.value ?? null,
    set: async (key, value, { ttl }) => void kept.set(key, { value, ttl }),
  };
}
