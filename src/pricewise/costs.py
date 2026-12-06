"""Cedi cost of a wrong sell-or-hold advice, per 100-kg bag.

Prices are fixed in `configs/costs.yaml` before any threshold is chosen. Holding one bag for a
month costs `rate` (a share of the bag's value). Per bag, with `now` and `next` in GHS per kg:
    holding cost   = rate * now * 100
    false hold     = warned of a rise, none came            -> holding cost
    missed rise    = said sell, price rose by more than 10% -> max(0, gain - holding cost)
    right advice   -> 0
`net_gain` is the money result of holding one bag: (next - now) * 100 - holding cost.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ("low", "high")


def load(path: Path | None = None) -> dict:
    return yaml.safe_load((path or ROOT / "configs" / "costs.yaml").read_text())


def advises(cfg: dict, crop: str) -> bool:
    return crop not in cfg["no_hold_advice"]


def monthly_rate(cfg: dict, crop: str, scenario: str) -> float:
    """Share of the bag's value lost to one month of holding, or NaN if no hold advice."""
    if scenario not in SCENARIOS:
        raise ValueError(f"scenario must be one of {SCENARIOS}")
    shares = cfg["monthly_share_of_bag_value"]
    if not advises(cfg, crop):
        return float("nan")
    return sum(shares[k][scenario] if scenario in shares[k] else shares[k][crop][scenario]
               for k in ("storage", "delayed_cash", "spoilage"))


def holding_cost(now, rate, bag_kg: float = 100.0):
    return np.asarray(rate) * np.asarray(now) * bag_kg


def net_gain(now, nxt, rate, bag_kg: float = 100.0):
    """Money result of holding one bag instead of selling it now."""
    return (np.asarray(nxt) - np.asarray(now)) * bag_kg - holding_cost(now, rate, bag_kg)


def decision_cost(hold, rise, now, nxt, rate, bag_kg: float = 100.0):
    """Cost of each decision (hold = True) given what happened (rise = True)."""
    hold, rise = np.asarray(hold, dtype=bool), np.asarray(rise, dtype=bool)
    false_hold = hold & ~rise
    missed = ~hold & rise
    return (np.where(false_hold, holding_cost(now, rate, bag_kg), 0.0)
            + np.where(missed, np.maximum(0.0, net_gain(now, nxt, rate, bag_kg)), 0.0))
