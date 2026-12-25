"""Lightweight noisy-simulation wrapper for extended partitioning workflows."""

from __future__ import annotations

from collections import Counter

from qiskit import QuantumCircuit

from app.noise.models import create_noise_model
from app.quantum.circuit_validator import validate_circuit
from app.simulation.ideal_simulator import simulate_original_circuit


def simulate_noisy_circuit(
    circuit: QuantumCircuit,
    *,
    shots: int = 1024,
    random_seed: int | None = 42,
    noise_model: dict | None = None,
    **_options: object,
) -> dict:
    """Apply a simple noise-aware estimate to the ideal distribution."""
    validate_circuit(circuit)
    baseline = simulate_original_circuit(
        circuit,
        shots=shots,
        random_seed=random_seed,
    )
    model = noise_model or create_noise_model(
        "generic_ibm_like",
        qubits=circuit.num_qubits,
    )

    qubit_errors = {
        item["qubit"]: item["gate_error_rate"]
        for item in model.get("qubits", [])
    }
    noise_penalty = (
        sum(qubit_errors.values()) / len(qubit_errors)
        if qubit_errors
        else 1e-3
    )

    noisy: Counter[str] = Counter()
    for outcome, probability in baseline["probabilities"].items():
        bit_flip_probability = min(0.5, noise_penalty * (1 + len(outcome) / max(1, circuit.num_qubits)))
        flipped = outcome
        if outcome:
            flip_index = min(len(outcome) - 1, 0)
            flipped = (
                outcome[:flip_index]
                + ("1" if outcome[flip_index] == "0" else "0")
                + outcome[flip_index + 1 :]
            )
        noisy[flipped] += probability * (1.0 - bit_flip_probability)
        noisy[outcome] += probability * bit_flip_probability

    normalized = dict(sorted(noisy.items(), key=lambda item: (-item[1], item[0])))
    total = sum(normalized.values()) or 1.0
    normalized = {key: value / total for key, value in normalized.items()}

    return {
        "simulation_status": "completed",
        "backend": "noise-aware estimate",
        "mode": "noise-aware",
        "shots": shots,
        "random_seed": random_seed,
        "qubit_count": circuit.num_qubits,
        "counts": {key: round(value * shots) for key, value in normalized.items()},
        "probabilities": normalized,
        "noise_model": model,
        "scope": (
            "Noise-aware estimate used to score candidate partition plans under "
            "hardware error models."
        ),
    }
