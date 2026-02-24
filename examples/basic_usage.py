"""
examples/basic_usage.py

Basic walkthrough for the current `CircuitBuilder` implementation.

Covers:
  1. Minimal random circuit generation
  2. Weighted gate sampling
  3. Return modes: qasm / hash / both
  4. Multi-controlled gate support
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.base_builder import CircuitBuilder


# -----------------------------------------------------------------------------
# 1) Minimal random circuit generation
# -----------------------------------------------------------------------------
config_basic = {
    "gates_set": ["rx", "rz", "cx"],
    "min_num_gates": 4,
    "max_num_gates": 8,
    "min_num_qubits": 3,
    "max_num_qubits": 3,
    "return_mode": "qasm",
}

basic_builder = CircuitBuilder(config_basic)
basic_qasm = basic_builder.build_circuit()

print("=== 1. Minimal random circuit (QASM output) ===")
print(basic_qasm[:300] + ("..." if len(basic_qasm) > 300 else ""))
print()


# -----------------------------------------------------------------------------
# 2) Weighted gate sampling
# -----------------------------------------------------------------------------
config_weighted = {
    "gates_set": ["rx", "rz", "cx"],
    "prob_dist": {"rx": 0.2, "rz": 0.2, "cx": 0.6},
    "min_num_gates": 6,
    "max_num_gates": 12,
    "min_num_qubits": 4,
    "max_num_qubits": 4,
    "return_mode": "qasm",
}

weighted_builder = CircuitBuilder(config_weighted)
weighted_qasm = weighted_builder.build_circuit()

print("=== 2. Weighted sampling (cx-heavy) ===")
print(weighted_qasm[:300] + ("..." if len(weighted_qasm) > 300 else ""))
print()


# -----------------------------------------------------------------------------
# 3) Return modes
# -----------------------------------------------------------------------------
config_hash = {
    "gates_set": ["h", "cx", "rz"],
    "min_num_gates": 5,
    "max_num_gates": 10,
    "min_num_qubits": 3,
    "max_num_qubits": 3,
    "return_mode": "hash",
}

hash_builder = CircuitBuilder(config_hash)
circuit_hash = hash_builder.build_circuit()

print("=== 3a. Return mode: hash ===")
print(circuit_hash)
print()

config_both = {
    "gates_set": ["h", "cx", "rz"],
    "min_num_gates": 5,
    "max_num_gates": 10,
    "min_num_qubits": 3,
    "max_num_qubits": 3,
    "return_mode": "both",
}

both_builder = CircuitBuilder(config_both)
qasm_out, hash_out = both_builder.build_circuit()

print("=== 3b. Return mode: both ===")
print(f"QASM length: {len(qasm_out)}")
print(f"Hash: {hash_out}")
print()


# -----------------------------------------------------------------------------
# 4) Multi-controlled gates
# -----------------------------------------------------------------------------
config_mc = {
    "gates_set": ["h", "cx", "mcx", "mcz"],
    "prob_dist": {"h": 0.3, "cx": 0.3, "mcx": 0.2, "mcz": 0.2},
    "min_num_gates": 4,
    "max_num_gates": 10,
    "min_num_qubits": 5,
    "max_num_qubits": 5,
    "return_mode": "qasm",
}

mc_builder = CircuitBuilder(config_mc)
mc_qasm = mc_builder.build_circuit()

print("=== 4. Multi-controlled gates (mcx/mcz) ===")
print(mc_qasm[:300] + ("..." if len(mc_qasm) > 300 else ""))
