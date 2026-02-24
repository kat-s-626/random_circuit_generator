from abc import ABC, abstractmethod
import hashlib
import random
import warnings
from qiskit import qasm3, QuantumCircuit
from .gate_registry import *
import math


class CircuitBuilder(ABC):
    def __init__(self, config):
        self.gates_set = config['gates_set']
        self.prob_dist = config.get('prob_dist', None)
        self.return_mode = config.get('return_mode', 'both')
        self.min_num_gates = config['min_num_gates']
        self.max_num_gates = config['max_num_gates']
        self.min_num_qubits = config['min_num_qubits']
        self.max_num_qubits = config['max_num_qubits']
        self.retry_limit = config.get('retry_limit', 10)

        if self.prob_dist and set(self.prob_dist.keys()) != set(self.gates_set):
            raise ValueError("Probability distribution keys must match gates_set")

        self._check_valid_probability_distribution()
        
        # assert that all gates in gates_set are valid gates in the registry, 
        # skipping any gates that are not in the registry or that require more qubits than max_num_qubits, with a warning
        if self.min_num_qubits < 1 or self.max_num_qubits < 1:
            raise ValueError("min_num_qubits and max_num_qubits must be positive")
    
        if self.min_num_qubits > self.max_num_qubits:
            raise ValueError(f"min_num_qubits ({self.min_num_qubits}) cannot be greater than max_num_qubits ({self.max_num_qubits}). Please provide valid bounds for the number of qubits.")
        temp_gates_set = []
        for gate in self.gates_set:
            if gate not in GATE_REGISTRY:
                warnings.warn(f"Gate '{gate}' is not in the registry and will be ignored.")
            else:
                gate_spec = GATE_REGISTRY[gate]
                if gate_spec.num_qubits is None:
                    if self.max_num_qubits < 3:
                        warnings.warn(f"Gate '{gate}' has variable number of qubits. Make sure to set max_num_qubits to at least 3 to allow this gate to be added to the circuit.")
                        continue
                elif gate_spec.num_qubits > self.max_num_qubits:
                    warnings.warn(f"Gate '{gate}' requires {gate_spec.num_qubits} qubits, which is more than the max_num_qubits ({self.max_num_qubits}). Removing gate from gates_set.")
                    continue

                temp_gates_set.append(gate)
        
        self.gates_set = temp_gates_set
        if not self.gates_set:
            raise ValueError("No valid gates in gates_set after filtering. Please provide a valid gates_set.")
        
        if self.return_mode not in ['qasm', 'hash', 'both']:
            warnings.warn(f"Invalid return mode: {self.return_mode}. Must be one of 'qasm', 'hash', or 'both'. Setting return mode to 'both' by default.")
            self.return_mode = 'both'

        if self.min_num_gates < 1 or self.max_num_gates < 1:
            raise ValueError("min_num_gates and max_num_gates must be positive")
        
        if self.min_num_gates > self.max_num_gates:
            warnings.warn(f"min_num_gates ({self.min_num_gates}) is greater than max_num_gates ({self.max_num_gates}). Swapping values.")
            self.min_num_gates, self.max_num_gates = self.max_num_gates, self.min_num_gates
        
        


    #TODO: Make this an abstract method
    def build_circuit(self):
        num_gates, num_qubits = self._sample_config()
        circuit = QuantumCircuit(num_qubits)
        gates_list = []

        retry_counter = 0
        while len(gates_list) < num_gates:
            if retry_counter >= self.retry_limit:
                warnings.warn(f"Reached retry limit of {self.retry_limit} when trying to add gates to the circuit. "
                              f"Returning circuit with {len(gates_list)} gates instead of {num_gates}.")
                break
            
            
            gate_name = self._sample_gate()
            gate_spec = GATE_REGISTRY[gate_name]

            if gate_spec.num_qubits is not None and gate_spec.num_qubits > num_qubits:
                retry_counter += 1
                continue

            if gate_spec.num_qubits is None and num_qubits < 3: # multi-controlled gates require at least 3 qubits, so if num_qubits is less than 3 we will skip any gates with variable number of qubits
                retry_counter += 1
                continue

            gate_spec_num_qubits = gate_spec.num_qubits if gate_spec.num_qubits is not None else num_qubits

            qubits = random.sample(range(num_qubits), gate_spec_num_qubits)
            params = [random.uniform(0, math.pi) for _ in range(gate_spec.num_params)] if gate_spec.parametric else None
            self._add_gate(circuit, gates_list, gate_name, gate_spec, qubits, params)
        return self._format_circuit(circuit)
    
    # qubits: List of qubit that the gate will be applied to.
    def _add_gate(self, circuit, gates_list, gate_name, gate_spec, qubits, params=None):
        ctrl_config = gate_spec.control_config
        if ctrl_config.mode == QubitControlMode.FIXED:
            circuit.append(gate_spec.gate(*params) if params else gate_spec.gate(), qubits)
            gate_list = {"type": gate_name, 
                    "params": params,
                    "control_qubits": [], 
                    "target_qubits": qubits, 
                    "target_gate": gate_name, 
                    "num_controls": 0, 
                    "num_targets": len(qubits)}
        elif ctrl_config.mode == QubitControlMode.CONTROL:
            control_qubits = qubits[:-1]
            target_qubits = [qubits[-1]]
            circuit.append(gate_spec.gate(*params) if params else gate_spec.gate(), qubits)
            gate_list = {"type": gate_name, 
                    "params": params,
                    "control_qubits": control_qubits, 
                    "target_qubits": target_qubits, 
                    "target_gate": gate_name.split("c")[-1] if "c" in gate_name else gate_name, 
                    "num_controls": ctrl_config.num_controls, 
                    "num_targets": 1}
        elif ctrl_config.mode == QubitControlMode.MULTI_CONTROL:
            num_qubits = len(qubits)
            num_controls = num_qubits - 1 
            control_qubits = qubits[:-1]
            target_qubit = [qubits[-1]]
            base_gate = ctrl_config.base_gate
            mcmt_gate = MCMTGate(base_gate(*params) if params else base_gate(), num_ctrl_qubits=num_controls, num_target_qubits=1)
            circuit.append(mcmt_gate, qubits)
                        
            gate_list = {"type": gate_name, 
                    "params": params,
                    "control_qubits": control_qubits, 
                    "target_qubits": target_qubit, 
                    "target_gate": gate_name.split("mc")[-1] if "mc" in gate_name else gate_name, 
                    "num_controls": num_controls, 
                    "num_targets": 1}

        gates_list.append(gate_list)
        return circuit, gates_list

        

    def _sample_config(self):
        num_gates = random.randint(self.min_num_gates, self.max_num_gates)
        num_qubits = random.randint(self.min_num_qubits, self.max_num_qubits)
        return num_gates, num_qubits
    
    def _get_circuit_hash(self, circuit):
        return hashlib.sha256(qasm3.dumps(circuit).encode('utf-8')).hexdigest()
    
    def _format_circuit(self, circuit):
        if self.return_mode == 'qasm':
            return qasm3.dumps(circuit)
        elif self.return_mode == 'hash':
            return self._get_circuit_hash(circuit)
        elif self.return_mode == 'both':    
            return qasm3.dumps(circuit), self._get_circuit_hash(circuit)    
        else:
            raise ValueError(f"Invalid return mode: {self.return_mode}")
    
    def _sample_gate(self):
        if self.prob_dist:
            gates, probs = zip(*[(gate, self.prob_dist[gate]) for gate in self.gates_set])
            return random.choices(gates, probs)[0]
        else:
            return random.choice(self.gates_set)
    
    def _check_valid_probability_distribution(self):
        if self.prob_dist:
            total_prob = sum(self.prob_dist[gate] for gate in self.gates_set)

            # check non-negativity            
            for gate in self.gates_set:
                if self.prob_dist[gate] < 0:
                    raise ValueError(f"Invalid probability distribution: Probability for gate '{gate}' is negative")    
            
            # renormalize the probabilities if they don't sum to 1
            if not abs(total_prob - 1.0) < 1e-6:
                for gate in self.gates_set:
                    self.prob_dist[gate] /= total_prob
                
                warnings.warn(f"Probability distribution sums to {total_prob}. "
                              f"Renormalized probability distribution: {self.prob_dist}")
        
    
