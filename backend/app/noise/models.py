"""Noise-model utilities for the extended partitioning framework."""

from __future__ import annotations


def create_noise_model(
    model_name: str = "generic_ibm_like",
    *,
    qubits: int | None = None,
    gate_error_rate: float = 1e-3,
    readout_error: float = 5e-3,
    t1_us: float = 100.0,
    t2_us: float = 80.0,
) -> dict:
    """Create a lightweight hardware-noise profile for the optimizer."""
    qubit_count = qubits or 5
    qubits_meta = []
    for qubit_index in range(qubit_count):
        qubits_meta.append(
            {
                "qubit": qubit_index,
                "gate_error_rate": gate_error_rate * (1.0 + (qubit_index * 0.07)),
                "readout_error": readout_error * (1.0 + (qubit_index * 0.05)),
                "t1_us": t1_us / (1.0 + qubit_index * 0.1),
                "t2_us": t2_us / (1.0 + qubit_index * 0.1),
                "two_qubit_gate_fidelity": 0.995 - qubit_index * 0.002,
            }
        )

    return {
        "name": model_name,
        "qubit_count": qubit_count,
        "gate_error_rate": gate_error_rate,
        "readout_error": readout_error,
        "t1_us": t1_us,
        "t2_us": t2_us,
        "qubits": qubits_meta,
        "scope": (
            "Noise model used for noise-aware partition scoring; it is not a "
            "full hardware calibration database."
        ),
    }
