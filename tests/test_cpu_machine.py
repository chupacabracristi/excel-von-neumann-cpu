"""Unit and integration tests for CPUValidator, RAM, BIU, EU, and VonNeumannCPU."""

import pytest
from src.services.cpu_machine import Instruction, RAM, VonNeumannCPU
from src.validators.cpu_validator import CPUValidationError, CPUValidator


def test_cpu_validator_valid_and_invalid() -> None:
    assert CPUValidator.validate_byte(0) == 0
    assert CPUValidator.validate_byte("255") == 255
    assert CPUValidator.validate_address("3", ram_size=8) == 3
    assert CPUValidator.validate_register(" ax ") == "AX"
    assert CPUValidator.validate_opcode(" mov ") == "MOV"

    for bad_byte in (True, -1, 256, "abc", 1.5, None):
        with pytest.raises(CPUValidationError):
            CPUValidator.validate_byte(bad_byte)

    with pytest.raises(CPUValidationError):
        CPUValidator.validate_address(0, ram_size=0)
    with pytest.raises(CPUValidationError):
        CPUValidator.validate_address(16, ram_size=16)
    with pytest.raises(CPUValidationError):
        CPUValidator.validate_register(123)
    with pytest.raises(CPUValidationError):
        CPUValidator.validate_register("EX")
    with pytest.raises(CPUValidationError):
        CPUValidator.validate_opcode(99)
    with pytest.raises(CPUValidationError):
        CPUValidator.validate_opcode("JMP")


def test_ram_operations() -> None:
    ram = RAM(size=4)
    ram.write_int(0, 42)
    ram.write_bits(1, [0, 0, 0, 0, 1, 0, 1, 0])
    assert ram.read_int(0) == 42
    assert ram.read_int(1) == 10
    assert ram.dump() == [42, 10, 0, 0]

    with pytest.raises(CPUValidationError):
        RAM(size=0)


def test_full_cpu_program_and_bus_transfers() -> None:
    cpu = VonNeumannCPU(ram_size=8)
    cpu.ram.write_int(0, 25)

    program = [
        Instruction("LOAD", "AX", 0),       # AX = RAM[0] = 25
        Instruction("MOV", "BX", 4),        # BX = 4
        Instruction("DIV", "AX", "BX"),     # AX = 25 // 4 = 6, remainder = 1
        Instruction("MOV", "CX", "AX"),     # CX = 6
        Instruction("MUL", "CX", "BX"),     # CX = 24
        Instruction("ADD", "AX", "CX"),     # AX = 30
        Instruction("SUB", "AX", "BX"),     # AX = 26
        Instruction("STORE", "AX", 2),      # RAM[2] = 26
        Instruction("NOT", "DX"),           # DX = 255
        Instruction("AND", "DX", "BX"),     # DX = 4
        Instruction("HLT"),
    ]

    trace = cpu.run(program)
    assert len(trace) == 10
    assert cpu.halted is True
    assert cpu.eu.read_int("AX") == 26
    assert cpu.eu.read_int("CX") == 24
    assert cpu.eu.read_int("DX") == 4
    assert cpu.ram.read_int(2) == 26
    assert cpu.step(program) is False  # Already halted

    # Program finishing naturally without HLT + BIU reset
    cpu2 = VonNeumannCPU(ram_size=4)
    trace2 = cpu2.run([Instruction("MOV", "AX", 7)])
    assert len(trace2) == 1
    assert cpu2.halted is True
    cpu2.biu.reset()
    assert cpu2.biu.pc == 0 and cpu2.biu.ir == "NOP"

    with pytest.raises(CPUValidationError):
        cpu2.run([], max_cycles=0)
