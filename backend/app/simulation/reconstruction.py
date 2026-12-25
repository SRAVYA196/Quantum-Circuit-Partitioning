"""Simple reconstruction helpers for partitioned probability estimates."""

from __future__ import annotations

from collections import defaultdict


def reconstruct_result(
    partition_outputs: list[dict] | None = None,
    *,
    mode: str = "average",
) -> dict:
    """Combine probabilities from multiple partition outputs into one estimate."""
    outputs = partition_outputs or []
    if not outputs:
        raise ValueError("At least one partition output is required.")

    merged: defaultdict[str, float] = defaultdict(float)
    for output in outputs:
        probabilities = output.get("probabilities", {})
        for outcome, probability in probabilities.items():
            merged[str(outcome)] += float(probability)

    total = sum(merged.values()) or 1.0
    reconstructed = {
        key: value / total for key, value in sorted(merged.items())
    }
    return {
        "status": "reconstructed",
        "mode": mode,
        "partition_count": len(outputs),
        "probabilities": reconstructed,
        "scope": (
            "Structural reconstruction that averages partition-level output "
            "probability mass when exact circuit knitting is unavailable."
        ),
    }
