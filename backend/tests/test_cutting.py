from fastapi.testclient import TestClient
from qiskit import QuantumCircuit
from qiskit.qasm2 import dumps

from app.main import app
from app.quantum.circuit_cutting import compare_strategies, run_cutting

client = TestClient(app)


def ghz(n):
    c = QuantumCircuit(n)
    c.h(0)
    for i in range(n - 1):
        c.cx(i, i + 1)
    return c


def test_gate_cut_reconstructs_ghz():
    r = run_cutting(ghz(6), max_qubits=3, strategy="gate", num_samples=300)
    assert r["gate_cuts"] >= 1 and r["wire_cuts"] == 0
    assert r["max_qubits_per_subcircuit"] <= 3
    assert r["mean_abs_error"] < 0.15


def test_wire_cut_runs():
    r = run_cutting(ghz(4), max_qubits=2, strategy="wire", num_samples=200)
    assert r["wire_cuts"] >= 1 and r["subcircuit_count"] >= 2


def test_compare_recommends_lowest_overhead():
    r = compare_strategies(ghz(6), max_qubits=3, num_samples=100)
    ok = [x for x in r["results"] if x.get("status") == "cut_and_reconstructed"]
    assert ok and r["recommended_strategy"] == min(ok, key=lambda x: x["sampling_overhead"])["strategy"]


def test_api_cutting_run_and_validation():
    qasm = dumps(ghz(6))
    ok = client.post("/api/cutting/run", json={"qasm": qasm, "max_qubits_per_subcircuit": 3, "strategy": "gate", "num_samples": 100})
    assert ok.status_code == 200 and ok.json()["status"] == "cut_and_reconstructed"
    bad = client.post("/api/cutting/run", json={"qasm": qasm, "max_qubits_per_subcircuit": 6, "strategy": "gate"})
    assert bad.status_code == 422
    assert client.post("/api/cutting/run", json={"qasm": qasm, "strategy": "bogus"}).status_code == 422
