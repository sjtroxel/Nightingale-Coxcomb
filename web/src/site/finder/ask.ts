/**
 * Asking ClinicalTrials.gov for the trials of a cancer or of its wider group (Phase 6.5 IMPLEMENTATION doc section 5.4). It is
 * told the search words and whether the child is under 18, never the age itself, and never the state.
 *
 * Anything but the answer it has always given is a failure, and so is an answer that is short of its own count: a list
 * with trials missing would look like a whole one.
 */
import { ADULT, StudyError, readStudy } from "./rules";
import type { Study } from "./rules";

const API = "https://clinicaltrials.gov/api/v2/";
const SECONDS = 15;
/** Far more than any cancer has: a page holds a thousand trials. */
const MOST_PAGES = 10;
/** What `readStudy` reads. The text of the rules is not asked for: it is most of a record. */
const FIELDS = [
  ...["NCTId", "BriefTitle", "OfficialTitle", "Condition", "Keyword", "MinimumAge", "MaximumAge"],
  ...["StudyType", "DesignPrimaryPurpose"],
  ...["LocationFacility", "LocationCity", "LocationState", "LocationCountry", "LocationStatus"],
].join(",");

export interface Answer {
  studies: Study[];
  /** The numbers of trials whose records are not of the form they have always had. */
  unread: string[];
}

/** The same search as a page of ClinicalTrials.gov's own, for the reader to open. */
export function liveList(search: string, age: number | null, everywhere = false): string {
  const parameters = new URLSearchParams({ cond: search });
  if (!everywhere) parameters.set("locn", "United States");
  parameters.set("aggFilters", age !== null && age >= ADULT ? "status:rec" : "status:rec,ages:child");
  return `https://clinicaltrials.gov/search?${parameters}`;
}

async function get(address: string, signal: AbortSignal): Promise<Record<string, unknown>> {
  // No cookie is sent or kept, and no answer is left among the browser's saved files.
  const reply = await fetch(`${API}${address}`, { credentials: "omit", cache: "no-store", signal });
  if (!reply.ok) throw new Error("no answer");
  const body: unknown = await reply.json();
  if (typeof body !== "object" || body === null) throw new Error("not an answer");
  return body as Record<string, unknown>;
}

/** One time limit for everything asked at once. `given` gives up early, when the reader has moved on. */
async function within<T>(given: AbortSignal, ask: (signal: AbortSignal) => Promise<T>): Promise<T> {
  const limit = new AbortController();
  const stop = () => limit.abort();
  const timer = setTimeout(stop, SECONDS * 1000);
  given.addEventListener("abort", stop);
  if (given.aborted) stop();
  try {
    return await ask(limit.signal);
  } finally {
    clearTimeout(timer);
    given.removeEventListener("abort", stop);
  }
}

async function listOf(search: string, age: number, signal: AbortSignal): Promise<Answer> {
  const studies = new Map<string, Study>();
  const unread = new Set<string>();
  let token: unknown;
  let total: unknown;
  for (let page = 0; page < MOST_PAGES; page += 1) {
    const parameters = new URLSearchParams({
      "query.cond": search,
      "query.locn": "United States",
      "filter.overallStatus": "RECRUITING",
      fields: FIELDS,
      pageSize: "1000",
      countTotal: "true",
    });
    if (age < ADULT) parameters.set("aggFilters", "ages:child");
    if (typeof token === "string") parameters.set("pageToken", token);
    const body = await get(`studies?${parameters}`, signal);
    if (!Array.isArray(body.studies)) throw new Error("not an answer");
    if (page === 0) total = body.totalCount;
    for (const record of body.studies as unknown[]) {
      try {
        const study = readStudy(record);
        studies.set(study.nct, study);
      } catch (error) {
        // One odd record is named on the page, among those set aside. One with no number cannot be.
        if (!(error instanceof StudyError) || error.nct === null) throw error;
        unread.add(error.nct);
      }
    }
    token = body.nextPageToken;
    if (token === undefined) {
      // No search of the finder's has ever returned nothing, so nothing is a fault and not an answer.
      if (studies.size === 0 || typeof total !== "number" || studies.size + unread.size < total)
        throw new Error("a list with trials missing");
      return { studies: [...studies.values()], unread: [...unread] };
    }
  }
  throw new Error("a list that does not end");
}

/** The trials, and the day ClinicalTrials.gov last processed its data, which its terms ask to be shown. */
export const askFor = (
  search: string,
  age: number,
  given: AbortSignal,
): Promise<Answer & { processed: string }> =>
  within(given, async (signal) => {
    const [answer, version] = await Promise.all([listOf(search, age, signal), get("version", signal)]);
    const processed = version.dataTimestamp;
    if (typeof processed !== "string") throw new Error("not an answer");
    return { ...answer, processed };
  });

export const askForGroup = (search: string, age: number, given: AbortSignal): Promise<Answer> =>
  within(given, (signal) => listOf(search, age, signal));
