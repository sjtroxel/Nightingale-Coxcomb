/** The places a reader can choose, as ClinicalTrials.gov writes them. It lists Puerto Rico as a country (rules.ts). */
export const STATES: readonly string[] = [
  ...["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware"],
  ...["District of Columbia", "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa"],
  ...["Kansas", "Kentucky", "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota"],
  ...["Mississippi", "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey"],
  ...["New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon"],
  ...["Pennsylvania", "Puerto Rico", "Rhode Island", "South Carolina", "South Dakota", "Tennessee"],
  ...["Texas", "Utah", "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"],
];

/** Choices that are no cancer of the list, and no state. */
export const OTHER = "other";
export const ABROAD = "abroad";
