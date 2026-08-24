import { describe, expect, it } from "vitest";

import { activeTab, parseRoute, routeHash } from "../src/navigation";

describe("parseRoute", () => {
  it("opens on the scan tab", () => {
    expect(parseRoute("")).toEqual({ name: "scan" });
    expect(parseRoute("#/")).toEqual({ name: "scan" });
    expect(parseRoute("#/nonsense")).toEqual({ name: "scan" });
  });

  it("reads the tabs", () => {
    expect(parseRoute("#/history")).toEqual({ name: "history" });
    expect(parseRoute("#/guide")).toEqual({ name: "guide" });
  });

  it("reads a diagnosis by scan id", () => {
    expect(parseRoute("#/diagnosis/1755950-abc")).toEqual({
      name: "diagnosis",
      id: "1755950-abc",
    });
  });

  it("falls back to history when a diagnosis has no id", () => {
    expect(parseRoute("#/diagnosis")).toEqual({ name: "history" });
  });

  it("round-trips through routeHash", () => {
    for (const route of [
      { name: "scan" },
      { name: "history" },
      { name: "guide" },
      { name: "diagnosis", id: "abc" },
    ] as const) {
      expect(parseRoute(routeHash(route))).toEqual(route);
    }
  });
});

describe("activeTab", () => {
  it("keeps the history tab lit while a diagnosis is open", () => {
    expect(activeTab({ name: "diagnosis", id: "x" })).toBe("history");
  });

  it("keeps the scan tab lit while analysing", () => {
    expect(activeTab({ name: "analysing" })).toBe("scan");
  });
});
