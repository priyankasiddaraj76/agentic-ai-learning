
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class ModelUsage:
    model: str
    input_tokens: int
    output_tokens: int

    # USD per million tokens.
    input_price_per_million: float
    output_price_per_million: float

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    @property
    def input_cost(self) -> float:
        return (
            self.input_tokens
            * self.input_price_per_million
            / 1_000_000
        )

    @property
    def output_cost(self) -> float:
        return (
            self.output_tokens
            * self.output_price_per_million
            / 1_000_000
        )

    @property
    def total_cost(self) -> float:
        return self.input_cost + self.output_cost


@dataclass
class RunCost:
    thread_id: str
    exception_id: str

    usages: list[ModelUsage] = field(default_factory=list)

    def add_usage(self, usage: ModelUsage) -> None:
        if usage.input_tokens < 0 or usage.output_tokens < 0:
            raise ValueError("Token counts cannot be negative.")

        self.usages.append(usage)

    @property
    def total_input_tokens(self) -> int:
        return sum(u.input_tokens for u in self.usages)

    @property
    def total_output_tokens(self) -> int:
        return sum(u.output_tokens for u in self.usages)

    @property
    def total_tokens(self) -> int:
        return (
            self.total_input_tokens
            + self.total_output_tokens
        )

    @property
    def total_cost_usd(self) -> float:
        return sum(u.total_cost for u in self.usages)

    def report(self) -> dict[str, Any]:
        return {
            "thread_id": self.thread_id,
            "exception_id": self.exception_id,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_tokens": self.total_tokens,
            "total_cost_usd": round(
                self.total_cost_usd, 8
            ),
            "model_calls": len(self.usages),
            "models": [
                {
                    "model": u.model,
                    "input_tokens": u.input_tokens,
                    "output_tokens": u.output_tokens,
                    "cost_usd": round(u.total_cost, 8),
                }
                for u in self.usages
            ],
        }

    def usage_from_ai_message(
        response,
        model: str,
        input_price_per_million: float,
        output_price_per_million: float,
    ) -> ModelUsage:
        usage = getattr(response, "usage_metadata", None) or {}

        input_tokens = usage.get("input_tokens")
        output_tokens = usage.get("output_tokens")

        if input_tokens is None or output_tokens is None:
            raise ValueError(
                "Provider token usage is missing. "
                "Do not estimate it from message length."
            )

        return ModelUsage(
            model=model,
            input_tokens=int(input_tokens),
            output_tokens=int(output_tokens),
            input_price_per_million=input_price_per_million,
            output_price_per_million=output_price_per_million,
        )