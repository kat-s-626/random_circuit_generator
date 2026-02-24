from dataclasses import dataclass, field
from enum import Enum, auto
from qiskit.circuit.library import (
    # Single-qubit non-parametric gates
    HGate, XGate, YGate, ZGate, SGate, SdgGate, TGate, TdgGate, IGate,
    
    # Single-qubit parametric gates
    RXGate, RYGate, RZGate, U1Gate, U2Gate, U3Gate, PhaseGate,

    # Two-qubit non-parametric gates
    CXGate, CYGate, CZGate, CHGate, CRXGate, CRYGate, CRZGate, CSGate, CSdgGate,

    # Two-qubit parametric gates
    CUGate, CU1Gate, CU3Gate, CPhaseGate,

    # Three-qubit non-parametric gates
    CCXGate, CCZGate,

    # Multi-control gates
    MCXGate, MCPhaseGate, MCMTGate
)
from qiskit.circuit import Gate
from typing import Optional, Type


class QubitControlMode(Enum):
    FIXED = auto()
    CONTROL = auto()
    MULTI_CONTROL = auto()
    MULTI_CONTROL_AND_TARGET = auto()

@dataclass(frozen=True)
class ControlConfig:
    mode: QubitControlMode
    num_controls: int = 0
    num_targets: int = 1 # non-control gates will have num_targets=1
    min_controls: int = 0
    max_controls: Optional[int] = None
    min_target: int = 1
    max_targets: Optional[int] = None
    
    #TODO: Allow random / for Multi-control gates just use all qubits and the last one as target
    randomize_controls: bool = False
    
    # This must be a single-qubit gate or a controlled single-qubit gate.
    base_gate: Optional[Type[Gate]] = None

@dataclass(frozen=True)
class GateSpec:
    gate: Type[Gate]
    num_qubits: int
    parametric: bool
    num_params: int
    control_config: ControlConfig

def _fixed():
    return ControlConfig(mode=QubitControlMode.FIXED)

def _control(num_controls, randomize_controls=True):
    return ControlConfig(mode=QubitControlMode.CONTROL, 
                       num_controls=num_controls, 
                       randomize_controls=randomize_controls)

def _multi_control(min_controls=1, 
                   max_controls=None, 
                   randomize_controls=True, 
                   base_gate=None):
    return ControlConfig(mode=QubitControlMode.MULTI_CONTROL, 
                       min_controls=min_controls, 
                       max_controls=max_controls, 
                       randomize_controls=randomize_controls,
                       base_gate=base_gate)

#TODO: Add multi-control and multi-target config option where we can specify min and max controls and targets and the builder will randomly choose how many of each to use for each gate
def _multi_control_and_target(min_controls = 1, 
                              max_controls = None, 
                              max_targets = None, 
                              randomize_controls=True,
                              base_gate=None):
    return ControlConfig(mode=QubitControlMode.MULTI_CONTROL_AND_TARGET, 
                          min_controls=min_controls, 
                          max_controls=max_controls, 
                          max_targets=max_targets, 
                          randomize_controls=randomize_controls,
                          base_gate=base_gate
    )




GATE_REGISTRY = {
    # Single-qubit non-parametric gates
    'h': GateSpec(HGate, 1, False, 0, _fixed()),
    'x': GateSpec(XGate, 1, False, 0, _fixed()),
    'y': GateSpec(YGate, 1, False, 0, _fixed()),
    'z': GateSpec(ZGate, 1, False, 0, _fixed()),
    's': GateSpec(SGate, 1, False, 0, _fixed()),
    'sdg': GateSpec(SdgGate, 1, False, 0, _fixed()),
    't': GateSpec(TGate, 1, False, 0, _fixed()),
    'tdg': GateSpec(TdgGate, 1, False, 0, _fixed()),
    'i': GateSpec(IGate, 1, False, 0, _fixed()),

    # Single-qubit parametric gates
    'rx': GateSpec(RXGate, 1, True, 1, _fixed()),
    'ry': GateSpec(RYGate, 1, True, 1, _fixed()),
    'rz': GateSpec(RZGate, 1, True, 1, _fixed()),
    'u1': GateSpec(U1Gate, 1, True, 1, _fixed()),
    'u2': GateSpec(U2Gate, 1, True, 2, _fixed()),
    'u3': GateSpec(U3Gate, 1, True, 3, _fixed()),
    'phase': GateSpec(PhaseGate, 1, True, 1, _fixed()),  

    # Two-qubit non-parametric gates
    'cx': GateSpec(CXGate, 2, False, 0, _control(1)),
    'cy': GateSpec(CYGate, 2, False , 0, _control(1)),
    'cz': GateSpec(CZGate, 2, False, 0, _control(1)),
    'ch': GateSpec(CHGate, 2, False, 0, _control(1)),
    'crx': GateSpec(CRXGate, 2, True, 1, _control(1)),
    'cry': GateSpec(CRYGate, 2, True, 1, _control(1)),
    'crz': GateSpec(CRZGate, 2, True, 1, _control(1)),
    'cs': GateSpec(CSGate, 2, False, 0, _control(1)),
    'csdg': GateSpec(CSdgGate, 2, False, 0, _control(1)), 

    # Two-qubit parametric gates
    'cu': GateSpec(CUGate, 2, True, 4, _control(1)),
    'cu1': GateSpec(CU1Gate, 2, True, 1, _control(1)),
    'cu3': GateSpec(CU3Gate, 2, True, 3, _control(1)),
    'cphase': GateSpec(CPhaseGate, 2, True, 1, _control(1)),

    # Three-qubit non-parametric gates
    'ccx': GateSpec(CCXGate, 3, False, 0, _control(2)),
    'ccz': GateSpec(CCZGate, 3, False, 0, _control(2)),  

    # Multi-control gates
    'mcx': GateSpec(MCXGate, None, False, 0, _multi_control(base_gate=XGate)),
    'mcp': GateSpec(MCPhaseGate, None, True, 1, _multi_control(base_gate=PhaseGate)),
    'mcy': GateSpec(MCMTGate, None, False, 0, _multi_control(base_gate=YGate)),
    'mcz': GateSpec(MCMTGate, None, False, 0, _multi_control(base_gate=ZGate)),
    'mch': GateSpec(MCMTGate, None, False, 0, _multi_control(base_gate=HGate)),
    'mcrx': GateSpec(MCMTGate, None, True, 1, _multi_control(base_gate=RXGate)),
    'mcry': GateSpec(MCMTGate, None, True, 1, _multi_control(base_gate=RYGate)),
    'mcrz': GateSpec(MCMTGate, None, True, 1, _multi_control(base_gate=RZGate)),
}