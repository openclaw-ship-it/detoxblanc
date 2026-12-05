"""Model price table + cost calculator + budget alerts."""
from __future__ import annotations

from dataclasses import dataclass

# USD per 1 million tokens — list prices as of 2026-12. Update when prices change.
PRICING: dict[str, dict[str, float]] = {
    "claude-opus-4-7":    {"input": 15.00, "output": 75.00, "cache_write": 18.75, "cache_read": 1.50},
    "claude-sonnet-5-5":  {"input":  3.00, "output": 15.00, "cache_write":  3.75, "cache_read": 0.30},
    "claude-haiku-5-5":   {"input":  0.80, "output":  4.00, "cache_write":  1.00, "cache_read": 0.08},
}


@dataclass
class CostBreakdown:
    model: str
    input_tokens: int
    output_tokens: int
    input_usd: float
    output_usd: float
    total_usd: float


def estimate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> CostBreakdown:
    prices = PRICING.get(model, PRICING["claude-opus-4-7"])
    inp = input_tokens * prices["input"] / 1_000_000
    out = output_tokens * prices["output"] / 1_000_000
    return CostBreakdown(
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        input_usd=inp,
        output_usd=out,
        total_usd=inp + out,
    )


@dataclass
class Budget:
    daily_usd: float = 10.0
    per_run_usd: float = 2.0


def check_budget(cost: CostBreakdown, budget: Budget, running_total_usd: float = 0.0) -> list[str]:
    alerts: list[str] = []
    if cost.total_usd > budget.per_run_usd:
        alerts.append(
            f"WARN per-run: ${cost.total_usd:.2f} > ${budget.per_run_usd:.2f} on {cost.model}"
        )
    if running_total_usd + cost.total_usd > budget.daily_usd:
        alerts.append(
            f"WARN daily: running ${running_total_usd + cost.total_usd:.2f} > ${budget.daily_usd:.2f}"
        )
    return alerts
