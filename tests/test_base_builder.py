import pytest
from unittest.mock import patch

from qiskit import QuantumCircuit
from core.base_builder import CircuitBuilder
from core.gate_registry import GATE_REGISTRY


def _base_config(**overrides):
    config = {
        "gates_set": ["x", "h"],
        "prob_dist": None,
        "return_mode": "both",
        "min_num_gates": 1,
        "max_num_gates": 4,
        "min_num_qubits": 1,
        "max_num_qubits": 3,
    }
    config.update(overrides)
    return config


class TestInitialization:
    def test_mismatched_probability_keys_raises(self):
        config = _base_config(gates_set=["x", "h"], prob_dist={"x": 1.0})
        with pytest.raises(ValueError, match="Probability distribution keys must match gates_set"):
            CircuitBuilder(config)

    def test_invalid_gates_are_filtered_with_warning(self):
        config = _base_config(gates_set=["x", "not_real_gate"])
        with pytest.warns(UserWarning, match="will be ignored"):
            builder = CircuitBuilder(config)
        assert builder.gates_set == ["x"]

    def test_all_invalid_gates_raise(self):
        config = _base_config(gates_set=["unknown"])
        with pytest.warns(UserWarning, match="will be ignored"):
            with pytest.raises(ValueError, match="No valid gates"):
                CircuitBuilder(config)

    def test_invalid_return_mode_warns_and_defaults_to_both(self):
        config = _base_config(return_mode="invalid_mode")
        with pytest.warns(UserWarning, match="Invalid return mode"):
            builder = CircuitBuilder(config)
        assert builder.return_mode == "both"

    def test_min_max_gates_swapped_with_warning(self):
        config = _base_config(min_num_gates=5, max_num_gates=2)
        with pytest.warns(UserWarning, match="min_num_gates .* greater than max_num_gates"):
            builder = CircuitBuilder(config)
        assert builder.min_num_gates == 2
        assert builder.max_num_gates == 5

    def test_min_max_qubits_swapped_with_warning(self):
        config = _base_config(min_num_qubits=5, max_num_qubits=2)
        with pytest.raises(ValueError, match="cannot be greater"):
            CircuitBuilder(config)

    def test_non_positive_num_gates_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            CircuitBuilder(_base_config(min_num_gates=0))
        
        with pytest.raises(ValueError, match="must be positive"):
            CircuitBuilder(_base_config(max_num_gates=0))

    def test_non_positive_num_qubits_raises(self):
        with pytest.raises(ValueError, match="must be positive"):
            CircuitBuilder(_base_config(min_num_qubits=0))
        
        with pytest.raises(ValueError, match="must be positive"):
            CircuitBuilder(_base_config(max_num_qubits=0))


class TestProbabilityValidation:
    def test_negative_probability_raises(self):
        config = _base_config(
            gates_set=["x", "h"],
            prob_dist={"x": -0.2, "h": 1.2},
        )
        with pytest.raises(ValueError, match="is negative"):
            CircuitBuilder(config)

    def test_probabilities_are_renormalized_when_not_summing_to_one(self):
        config = _base_config(
            gates_set=["x", "h"],
            prob_dist={"x": 2.0, "h": 1.0},
        )
        with pytest.warns(UserWarning, match="Renormalized"):
            builder = CircuitBuilder(config)
        assert pytest.approx(sum(builder.prob_dist.values()), rel=0.0, abs=1e-12) == 1.0
        assert builder.prob_dist["x"] == pytest.approx(2.0 / 3.0)
        assert builder.prob_dist["h"] == pytest.approx(1.0 / 3.0)


class TestSamplingAndFormatting:
    @pytest.mark.parametrize("prob_dist, expected_freq", [
    (None,                        {"x": 0.5,  "h": 0.5}),
    ({"x": 0.25, "h": 0.75},     {"x": 0.25, "h": 0.75}),
    ({"x": 0.0,  "h": 1.0},      {"x": 0.0,  "h": 1.0}),
])
    def test_sample_gate_respects_distribution(self, prob_dist, expected_freq):
        builder = CircuitBuilder(_base_config(gates_set=["x", "h"], prob_dist=prob_dist))
        N = 1000
        results = [builder._sample_gate() for _ in range(N)]
        
        for gate, expected in expected_freq.items():
            observed = results.count(gate) / N
            assert observed == pytest.approx(expected, abs=0.05)

    @pytest.mark.parametrize("gate, params, num_qubit, gates_list", [
        ("x", None,  1, {"type": "x", "params": None, "control_qubits": [], "target_qubits": [0], "target_gate": "x", "num_controls": 0, "num_targets": 1}),
        ("h", None,  1, {"type": "h", "params": None, "control_qubits": [], "target_qubits": [0], "target_gate": "h", "num_controls": 0, "num_targets": 1}),
        ("cx", None, 2, {"type": "cx", "params": None, "control_qubits": [0], "target_qubits": [1], "target_gate": "x", "num_controls": 1, "num_targets": 1}),
        ("u3", [0.5, 1.0, 1.5], 1, {"type": "u3", "params": [0.5, 1.0, 1.5], "control_qubits": [], "target_qubits": [0], "target_gate": "u3", "num_controls": 0, "num_targets": 1}),
        ("mcy", None, 3, {"type": "mcy", "params": None, "control_qubits": [0, 1], "target_qubits": [2], "target_gate": "y", "num_controls": 2, "num_targets": 1}),
    ])
        
    def test_add_gate(self, gate, params, num_qubit, gates_list):
        builder = CircuitBuilder(_base_config(gates_set=[gate],
                                              min_num_qubits=num_qubit,
                                              max_num_qubits=num_qubit))
        gates_list_out = []
        circuit = QuantumCircuit(num_qubit)
        with patch('random.sample') as mock_sample, patch('random.choice') as mock_choice:
            if gates_list["control_qubits"]:
                mock_sample.return_value = gates_list["control_qubits"]
            if gates_list["target_qubits"]:
                mock_choice.return_value = gates_list["target_qubits"][0]
            circuit, gates_list_out = builder._add_gate(circuit, gates_list_out, gate, GATE_REGISTRY[gate], list(range(num_qubit)), params)
        assert len(circuit.data) == 1
        assert gates_list_out[-1] == gates_list
    
    def test_build_circuit_retry_limit_when_sampled_gate_needs_more_qubits(self):
        builder = CircuitBuilder(
            _base_config(
                gates_set=["cx"],
                min_num_gates=3,
                max_num_gates=3,
                min_num_qubits=1,
                max_num_qubits=3,
                retry_limit=4,
                return_mode="qasm",
            )
        )

        with patch.object(builder, "_sample_config", return_value=(3, 1)):
            with patch.object(builder, "_sample_gate", return_value="cx"):
                with pytest.warns(UserWarning, match="Reached retry limit of 4"):
                    qasm = builder.build_circuit()

        assert isinstance(qasm, str)
        assert "OPENQASM 3" in qasm
        assert "cx" not in qasm
