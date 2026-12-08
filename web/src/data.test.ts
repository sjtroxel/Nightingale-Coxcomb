import { describe, expect, it } from "vitest";
import { PAGE_SCHEMA, PageDataError, page, readPage } from "./data";
import { formatPercent } from "./format";

/** A valid page file, built here by hand so no test depends on what `make score` last wrote. */
function good(): Record<string, unknown> {
  return {
    schema: PAGE_SCHEMA,
    gpt4_all_judgments: {
      count: 886,
      interval: { high: 0.906578, level: 0.95, low: 0.834101 },
      left_out: 0,
      of: 1015,
      value: 0.872906,
    },
    published_accuracy: 0.873,
  };
}

/** `good()` with one change made by `edit`. */
function changed(edit: (file: Record<string, unknown>, figure: Record<string, unknown>) => void) {
  const file = good();
  edit(file, file["gpt4_all_judgments"] as Record<string, unknown>);
  return file;
}

describe("the real page file", () => {
  it("is read, and holds the re-scored figure", () => {
    expect(page.figure.count).toBe(886);
    expect(page.figure.of).toBe(1015);
    expect(page.figure.value).toBe(0.872906);
    expect(page.figure.interval).toEqual({ low: 0.834101, high: 0.906578, level: 0.95 });
  });

  it("shows a percent that, as a proportion to three places, is the figure NIH published", () => {
    const shown = formatPercent(page.figure.value); // "87.3%"
    const tenths = Number(shown.replace("%", "").replace(".", ""));
    expect(tenths / 1000).toBe(page.publishedAccuracy);
  });
});

describe("readPage", () => {
  it("reads a valid file", () => {
    expect(readPage(good())).toEqual({
      figure: {
        count: 886,
        of: 1015,
        value: 0.872906,
        interval: { low: 0.834101, high: 0.906578, level: 0.95 },
      },
      publishedAccuracy: 0.873,
    });
  });

  it("does not need the keys the page does not show", () => {
    const file = good();
    expect("gpt4_after_exclusions" in file).toBe(false);
    expect("labels" in file).toBe(false);
    expect("instrument" in file).toBe(false);
    expect(() => readPage(file)).not.toThrow();
  });

  it.each([
    ["null", null, "(file)"],
    ["a list", [], "(file)"],
    ["a string", "page", "(file)"],
  ])("refuses %s as the file", (_name, value, path) => {
    expect(() => readPage(value)).toThrow(path);
  });

  it.each([
    ["a missing schema", changed((file) => delete file["schema"]), '"schema" is missing'],
    ["another schema", changed((file) => (file["schema"] = "nightingale-coxcomb/page/v2")), '"schema"'],
    [
      "a missing figure",
      changed((file) => delete file["gpt4_all_judgments"]),
      '"gpt4_all_judgments" is missing',
    ],
    [
      "a figure that is not an object",
      changed((file) => (file["gpt4_all_judgments"] = 886)),
      "must be an object",
    ],
    [
      "a missing count",
      changed((_f, figure) => delete figure["count"]),
      '"gpt4_all_judgments.count" is missing',
    ],
    ["a missing of", changed((_f, figure) => delete figure["of"]), '"gpt4_all_judgments.of" is missing'],
    [
      "a missing value",
      changed((_f, figure) => delete figure["value"]),
      '"gpt4_all_judgments.value" is missing',
    ],
    [
      "a missing interval",
      changed((_f, figure) => delete figure["interval"]),
      '"gpt4_all_judgments.interval" is missing',
    ],
    [
      "a missing published figure",
      changed((file) => delete file["published_accuracy"]),
      '"published_accuracy" is missing',
    ],
  ])("refuses %s", (_name, file, message) => {
    expect(() => readPage(file)).toThrow(PageDataError);
    expect(() => readPage(file)).toThrow(message);
  });

  it("refuses a figure with no interval, and says so by name (a null is a refusal, not a shorter sentence)", () => {
    const file = changed((_f, figure) => (figure["interval"] = null));
    expect(() => readPage(file)).toThrow('"gpt4_all_judgments.interval" is null');
  });

  it.each([
    ["an interval that is not an object", (figure: Record<string, unknown>) => (figure["interval"] = 0.9)],
    [
      "a missing low",
      (figure: Record<string, unknown>) =>
        delete (figure["interval"] as object as Record<string, unknown>)["low"],
    ],
    [
      "a missing high",
      (figure: Record<string, unknown>) =>
        delete (figure["interval"] as object as Record<string, unknown>)["high"],
    ],
  ])("refuses %s", (_name, edit) => {
    const file = changed((_f, figure) => edit(figure));
    expect(() => readPage(file)).toThrow(/gpt4_all_judgments\.interval/);
  });

  it.each([
    ["a count that is a string", "count", "886", "gpt4_all_judgments.count"],
    ["a count with a fraction", "count", 886.5, "gpt4_all_judgments.count"],
    ["a negative count", "count", -1, "gpt4_all_judgments.count"],
    ["an of that is a string", "of", "1015", "gpt4_all_judgments.of"],
    ["a value that is a string", "value", "0.87", "gpt4_all_judgments.value"],
    ["a value above 1", "value", 1.2, "gpt4_all_judgments.value"],
    ["a value that is not a number", "value", Number.NaN, "gpt4_all_judgments.value"],
  ])("refuses %s", (_name, key, wrong, path) => {
    const file = changed((_f, figure) => (figure[key] = wrong));
    expect(() => readPage(file)).toThrow(path);
  });

  it("refuses an of of zero and a count above its of", () => {
    expect(() => readPage(changed((_f, figure) => ((figure["of"] = 0), (figure["count"] = 0))))).toThrow(
      "count 0 of 0",
    );
    expect(() => readPage(changed((_f, figure) => (figure["count"] = 1016)))).toThrow("count 1016 of 1015");
  });

  // The level fills the slot {level} (added 2026-12-08, Opus's review of step 5).
  it.each([
    ["missing", undefined, '"gpt4_all_judgments.interval.level" is missing'],
    ["a string", "0.95", "gpt4_all_judgments.interval.level"],
    ["0", 0, "gpt4_all_judgments.interval.level"],
    ["1", 1, "gpt4_all_judgments.interval.level"],
    ["above 1", 1.5, "gpt4_all_judgments.interval.level"],
  ])("refuses an interval level that is %s, naming it", (_name, level, message) => {
    const file = changed((_f, figure) => {
      const interval = figure["interval"] as Record<string, unknown>;
      if (level === undefined) delete interval["level"];
      else interval["level"] = level;
    });
    expect(() => readPage(file)).toThrow(message);
  });

  it("refuses an interval whose low is above its high", () => {
    const file = changed((_f, figure) => (figure["interval"] = { low: 0.9, high: 0.8 }));
    expect(() => readPage(file)).toThrow("low 0.9 above high 0.8");
  });

  it("refuses an interval end outside 0 to 1", () => {
    const file = changed((_f, figure) => (figure["interval"] = { low: 0.8, high: 1.1 }));
    expect(() => readPage(file)).toThrow("gpt4_all_judgments.interval.high");
  });

  it("refuses a value that is not its count over its total", () => {
    const file = changed((_f, figure) => (figure["value"] = 0.9));
    expect(() => readPage(file)).toThrow("is not 886 of 1015");
  });

  it("refuses a published figure outside 0 to 1", () => {
    const file = changed((file) => (file["published_accuracy"] = 87.3));
    expect(() => readPage(file)).toThrow("published_accuracy");
  });
});
