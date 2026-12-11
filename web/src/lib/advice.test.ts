import { describe, expect, it } from "vitest";
import { customHold, defaultCosts, netGainText, totalRate, verdictOf } from "./advice";
import fixture from "../fixtures/bootstrap.json";
import type { Bootstrap } from "./types";

describe("verdictOf", () => {
  it("maps agreeing scenarios to hold/sell", () => {
    expect(verdictOf("hold", "hold")).toBe("hold");
    expect(verdictOf("sell", "sell")).toBe("sell");
  });
  it("is 'depends' when scenarios disagree", () => {
    expect(verdictOf("hold", "sell")).toBe("depends");
    expect(verdictOf("sell", "hold")).toBe("depends");
  });
  it("is 'none' when either scenario has no advice", () => {
    expect(verdictOf("none", "none")).toBe("none");
    expect(verdictOf("none", "hold")).toBe("none");
  });
});

describe("customHold", () => {
  it("holds only when expected rise beats the user's cost", () => {
    expect(customHold(0.5, 0.3, 0.1)).toBe(true); // 0.15 > 0.10
    expect(customHold(0.2, 0.3, 0.1)).toBe(false); // 0.06 < 0.10
    expect(customHold(0.5, 0.2, 0.1)).toBe(false); // equal is not enough
  });
  it("returns null when inputs are missing", () => {
    expect(customHold(null, 0.3, 0.1)).toBeNull();
    expect(customHold(0.3, null, 0.1)).toBeNull();
  });
});

describe("defaultCosts", () => {
  it("sums to about the crop's low rate, and is null for no-advice crops", () => {
    const data = fixture as unknown as Bootstrap;
    for (const crop of data.crops) {
      const c = defaultCosts(crop);
      if (!crop.cost_rate) expect(c).toBeNull();
      else expect(totalRate(c!)).toBeCloseTo(crop.cost_rate.low, 2);
    }
  });
});

describe("netGainText", () => {
  it("never shows a loss as a gain", () => {
    expect(netGainText({ net_gain_low: -22, net_gain_high: -41 })).toBe(
      "Holding would cost about GHS 22–41 more than selling, per bag",
    );
    expect(netGainText({ net_gain_low: 30, net_gain_high: 10 })).toMatch(/earn about GHS 10–30/);
    expect(netGainText({ net_gain_low: null, net_gain_high: null })).toBeNull();
  });
});
