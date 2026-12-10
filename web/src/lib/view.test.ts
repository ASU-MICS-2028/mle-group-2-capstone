import { describe, expect, it } from "vitest";
import { asMode, hashMode, resolveView } from "./view";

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
