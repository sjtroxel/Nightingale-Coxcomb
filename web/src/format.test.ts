import { describe, expect, it } from "vitest";
import {
  formatCount,
  formatDollars,
  formatInterval,
  formatLevel,
  formatPercent,
  formatPoints,
  formatSeconds,
  percentTenths,
} from "./format";

describe("formatCount", () => {
  it.each([
    [0, "0"],
    [7, "7"],
    [999, "999"],
    [1000, "1,000"],
    [1015, "1,015"],
    [12345, "12,345"],
    [123456, "123,456"],
    [1000000, "1,000,000"],
  ])("writes %d as %s, with a comma for thousands done by hand", (n, expected) => {
    expect(formatCount(n)).toBe(expected);
  });

  it.each([-1, 1.5, Number.NaN, Number.POSITIVE_INFINITY, 2 ** 60])("refuses %s", (n) => {
    expect(() => formatCount(n)).toThrow(/not a non-negative integer/);
  });
});

describe("formatPercent", () => {
  // The page file's values have six places; the percent is read off them to one decimal, half up, on integers.
  it.each([
    [0.872906, "87.3%"],
    [0.834101, "83.4%"],
    [0.906578, "90.7%"],
    [0.873, "87.3%"],
    [0.8345, "83.5%"], // half up: a float toFixed can round this the other way
    [0.8355, "83.6%"],
    [0.0005, "0.1%"],
    [0.00049, "0.0%"],
    [0.9995, "100.0%"],
    [0.0, "0.0%"],
    [1.0, "100.0%"],
  ])("writes %s as %s", (value, expected) => {
    expect(formatPercent(value)).toBe(expected);
  });

  it.each([-0.1, 1.000001, Number.NaN, Number.POSITIVE_INFINITY])("refuses %s", (value) => {
    expect(() => formatPercent(value)).toThrow(/not a proportion/);
  });

  it("is the tenths of a percent, rounded half up", () => {
    expect(percentTenths(0.872906)).toBe(873);
    expect(percentTenths(0.8345)).toBe(835);
    expect(percentTenths(1)).toBe(1000);
  });
});

describe("formatLevel", () => {
  it.each([
    [0.95, "95%"],
    [0.9, "90%"],
    [0.99, "99%"],
    [0.983, "98.3%"],
    [0.9835, "98.4%"],
  ])("writes %s as %s, with no decimal when it is whole", (value, expected) => {
    expect(formatLevel(value)).toBe(expected);
  });

  it("refuses what is not a proportion", () => {
    expect(() => formatLevel(1.5)).toThrow(/not a proportion/);
  });
});

describe("formatInterval", () => {
  it("writes the two ends, each to one decimal place", () => {
    expect(formatInterval(0.834101, 0.906578)).toBe("83.4% to 90.7%");
    expect(formatInterval(0, 1)).toBe("0.0% to 100.0%");
  });
});

describe("formatPoints, formatDollars and formatSeconds", () => {
  it.each([
    [0.119917, "12.0"],
    [-0.153285, "\u221215.3"],
    [0.014189, "1.4"],
    [-0.0004, "0.0"],
    [0, "0.0"],
  ])("writes a difference of %s as %s points", (value, expected) => {
    expect(formatPoints(value)).toBe(expected);
  });

  it.each([
    [1.9810239833, "$1.98"],
    [0.0934505214, "$0.09"],
    [0.1869010428, "$0.19"],
    [3.56, "$3.56"],
    [1234.5, "$1,234.50"],
    [0.999, "$1.00"],
  ])("writes %s as %s", (value, expected) => {
    expect(formatDollars(value)).toBe(expected);
  });

  it.each([
    [3.593654, "3.6"],
    [9.96, "10.0"],
    [16.411018, "16"],
    [170, "170"],
  ])("writes %s seconds as %s", (value, expected) => {
    expect(formatSeconds(value)).toBe(expected);
  });

  it("refuse what is not a sum or a time", () => {
    expect(() => formatDollars(-1)).toThrow();
    expect(() => formatSeconds(Number.NaN)).toThrow();
  });
});
