import { describe, expect, it, vi } from "vitest";
import { load, save } from "./data";
import { asExplain, asMode, EXPLAIN_KEY, hashMode, resolveView } from "./view";

describe("resolveView", () => {
  it("auto follows screen width", () => {
    expect(resolveView("auto", true, "#/")).toBe("dashboard");
    expect(resolveView("auto", false, "#/")).toBe("farmer");
    expect(resolveView("auto", false, "#/markets")).toBe("farmer");
  });
  it("a stored choice overrides width", () => {
    expect(resolveView("farmer", true, "#/")).toBe("farmer");
    expect(resolveView("dashboard", false, "#/settings")).toBe("dashboard");
  });
  it("a mode hash overrides both", () => {
    expect(resolveView("dashboard", true, "#/farmer")).toBe("farmer");
    expect(resolveView("farmer", false, "#/dashboard")).toBe("dashboard");
    expect(resolveView("farmer", true, "#/auto")).toBe("dashboard");
    expect(resolveView("dashboard", false, "#/auto")).toBe("farmer");
  });
});

describe("hashMode / asMode", () => {
  it("only the three mode hashes are modes", () => {
    expect(hashMode("#/farmer")).toBe("farmer");
    expect(hashMode("#/")).toBeNull();
    expect(hashMode("#/farmerx")).toBeNull();
  });
  it("bad stored values fall back to auto", () => {
    expect(asMode("dashboard")).toBe("dashboard");
    expect(asMode("tablet")).toBe("auto");
    expect(asMode(null)).toBe("auto");
  });
});

describe("explanation mode", () => {
  const store = new Map<string, string>();
  const fake = {
    getItem: (k: string) => store.get(k) ?? null,
    setItem: (k: string, v: string) => void store.set(k, v),
  };

  it("defaults to simple with no saved value, bad values, or broken storage", () => {
    vi.stubGlobal("localStorage", fake);
    expect(asExplain(load(EXPLAIN_KEY, "simple"))).toBe("simple");
    expect(asExplain("jargon")).toBe("simple");
    vi.stubGlobal("localStorage", { getItem: () => { throw new Error("blocked"); } });
    expect(asExplain(load(EXPLAIN_KEY, "simple"))).toBe("simple");
    vi.unstubAllGlobals();
  });
  it("persists the technical choice", () => {
    vi.stubGlobal("localStorage", fake);
    save(EXPLAIN_KEY, "technical");
    expect(asExplain(load(EXPLAIN_KEY, "simple"))).toBe("technical");
    vi.unstubAllGlobals();
  });
});
