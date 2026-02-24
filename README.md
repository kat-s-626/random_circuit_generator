# Random Qiskit Circuit Generator

This project implements a random quantum circuit generator with Qiskit, designed to generate circuits with user-defined gate sets, weighted sampling, and support for multi-controlled gates. The generator can terminate based on either maximum circuit depth or total gate count, and it provides options for outputting the generated circuit as QASM, a hash, or both.

## Getting Started
### Installation
To install the required dependencies, run:
```bash
pip install -r requirements.txt
```

### Usage
You can use the `CircuitBuilder` class to generate random circuits. Here's a basic
example:
```python
from core.base_builder import CircuitBuilder
config = {
    "gates_set": ["h", "cx", "rz"],
    "gate_probabilities": [0.5, 0.3, 0.2],
    "termination_mode": "depth",
    "termination_value": 10,
    "return_mode": "qasm"
}
builder = CircuitBuilder(config)
random_circuit = builder.build_circuit()
print(random_circuit)
```
More examples can be found in the [`examples/`](examples/) directory.


