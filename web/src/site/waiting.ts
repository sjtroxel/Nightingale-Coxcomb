/**
 * The waiting-period rules (Phase 6 Part A IMPLEMENTATION doc section 15, D6): rules labeled "May stand in the way" that
 * only ask for time to pass, so their cards also ask when that wait would be over. The records' own `timing` flag is not
 * used, because it is wrong too often (section 3 item 7). Claude read all 18 lines that carry it and show that label, and the
 * unflagged ones that name a length of time, on 2026-12-26; these three are waits. A test holds each to its record.
 *
 * Not on the list, for example: a rule that treatment must *start* within 45 days or before day 29 (a deadline, not a
 * wait), one that treatment must be finished first, and one that names a scan's age.
 */
export interface Waiting {
  nct: string;
  position: number;
  reason: string;
}

export const WAITING: readonly Waiting[] = [
  { nct: "NCT03125642", position: 48, reason: "At least 4 weeks since the last chemotherapy." },
  { nct: "NCT06395103", position: 18, reason: "4 weeks, or 5 half-lives, since the last cancer drug." },
  { nct: "NCT07085325", position: 5, reason: "5 or more years since radiation began." },
];

export function isWaiting(nct: string, position: number): boolean {
  return WAITING.some((rule) => rule.nct === nct && rule.position === position);
}
