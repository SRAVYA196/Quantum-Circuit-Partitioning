"""Distribution-fidelity utilities for reconstruction assessment."""

from __future__ import annotations

from math import sqrt


def _normalize_distribution(distribution: dict[str, float]) -> dict[str, float]:
    values = {str(key): float(value) for key, value in distribution.items()}
    total = sum(values.values())
    if total <= 0:
        raise ValueError("Probability distribution must have a positive total mass.")
    return {key: value / total for key, value in values.items()}


def calculate_fidelity(
    original_distribution: dict[str, float],
    comparison_distribution: dict[str, float],
) -> float:
    """Return the classical distribution fidelity (Bhattacharyya coefficient)."""
    original = _normalize_distribution(original_distribution)
    comparison = _normalize_distribution(comparison_distribution)
    all_keys = set(original) | set(comparison)
    fidelity = 0.0
    for key in all_keys:
        p = original.get(key, 0.0)
        q = comparison.get(key, 0.0)
        fidelity += sqrt(p * q)
    return float(min(1.0, fidelity**2))


def estimate_distribution_fidelity(
    original_distribution: dict[str, float],
    comparison_distribution: dict[str, float],
) -> dict:
    """Return a small fidelity summary object with the total score."""
    fidelity = calculate_fidelity(original_distribution, comparison_distribution)
    return {
        "fidelity": fidelity,
        "scope": (
            "Classical probability-distribution fidelity used as a lightweight "
            "proxy for reconstruction quality."
        ),
    }
