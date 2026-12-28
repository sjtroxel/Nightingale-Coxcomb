/**
 * The cancers a reader can pick, as `demo/finder/cancers.json` has them (Phase 6.5 IMPLEMENTATION doc section 5.1).
 * `nightingale_coxcomb.finder.cancers` checks the file, in `make demo-check`; here it only has a shape.
 */
export interface Group {
  id: string;
  name: string;
  /** Phrases that name the group and no one cancer of it. */
  wide: readonly string[];
  wide_search: string;
}

export interface Cancer {
  id: string;
  group: string;
  name: string;
  /** What ClinicalTrials.gov is asked for. */
  search: string;
  /** Phrases, as `plain` writes a text. */
  names: readonly string[];
  /** Names that count only as a whole condition or keyword, as written. */
  exact: readonly string[];
  /** NCI's page for families, where it has one. */
  nci: string | null;
}

export interface Cancers {
  groups: readonly Group[];
  cancers: readonly Cancer[];
}
