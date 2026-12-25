"""Connectivity-aware hardware mapping utilities."""

from __future__ import annotations

from qiskit import QuantumCircuit

from app.quantum.circuit_analyzer import analyze_circuit


def _default_connectivity(qubits: int) -> dict:
    nodes = list(range(qubits))
    edges = [
        {"source": index, "target": index + 1, "weight": 1.0}
        for index in range(qubits - 1)
    ]
    return {"nodes": nodes, "edges": edges}


def map_to_hardware(
    circuit: QuantumCircuit,
    target: object | None = None,
) -> dict:
    """Map the circuit to a hardware connectivity graph and compute routing risk."""
    analysis = analyze_circuit(circuit)
    graph = _default_connectivity(circuit.num_qubits)
    if isinstance(target, dict):
        graph = {
            "nodes": target.get("nodes", graph["nodes"]),
            "edges": target.get("edges", graph["edges"]),
        }
    elif hasattr(target, "coupling_map"):
        coupling_map = getattr(target, "coupling_map")
        if hasattr(coupling_map, "get_edges"):
            graph = {
                "nodes": list(range(circuit.num_qubits)),
                "edges": [
                    {"source": source, "target": target_index, "weight": 1.0}
                    for source, target_index in coupling_map.get_edges()
                ],
            }

    routing_edges = set(
        (edge["source"], edge["target"]) for edge in graph["edges"]
    )
    connectivity_violations = []
    for edge in analysis.interaction_graph["edges"]:
        pair = (edge["source"], edge["target"])
        if pair not in routing_edges and (pair[::-1]) not in routing_edges:
            connectivity_violations.append(pair)

    return {
        "hardware_graph": graph,
        "routing_overhead": len(connectivity_violations) * 2,
        "connectivity_violations": connectivity_violations,
        "qubit_count": circuit.num_qubits,
        "scope": (
            "Connectivity-aware planning scored against the target hardware graph."
        ),
    }
