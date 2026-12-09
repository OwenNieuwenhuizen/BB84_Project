import numpy as np
from qiskit import QuantumCircuit
from qiskit import ClassicalRegister

def eavesdropping(qc, basis, intercept):
    length = len(basis)
    eve_reg = ClassicalRegister(length, "eve")
    qc.add_register(eve_reg)
    for n in range(len(basis)):
        if not intercept[n]:
            continue
        if basis[n] == 1:
            qc.h(n)
            qc.measure(n, eve_reg[n])
            qc.h(n)
        else:
            qc.measure(n, eve_reg[n])
    qc.barrier()
    return qc