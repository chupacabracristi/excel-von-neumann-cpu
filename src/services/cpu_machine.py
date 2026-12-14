"""8-bit von Neumann CPU simulation: RAM, Bus Interface Unit (BIU), and Execution Unit (EU)."""

from dataclasses import dataclass
from typing import Dict, List, Optional, Union

from src.logic_framework.alu_and_registers import ALU8Bit, Register8Bit
from src.logic_framework.gates_and_adders import bits8_to_int, int_to_bits8
from src.validators.cpu_validator import (
    CPUValidationError,
    CPUValidator,
    VALID_REGISTERS,
)


@dataclass(frozen=True)
class Instruction:
    """Single CPU instruction (e.g., MOV AX, 10 | LOAD BX, 0 | ADD AX, BX | HLT)."""

    opcode: str
    dest: Optional[str] = None
    src: Optional[Union[str, int]] = None


class RAM:
    """Byte-addressable 8-bit Random Access Memory."""

    def __init__(self, size: int = 16) -> None:
        if size < 1:
            raise CPUValidationError("RAM size must be at least 1.")
        self.size = size
        self._cells: List[List[int]] = [int_to_bits8(0) for _ in range(size)]

    def read_bits(self, address: int) -> List[int]:
        """Return a copy of the 8 bits stored at the given RAM address."""
        addr = CPUValidator.validate_address(address, self.size)
        return list(self._cells[addr])

    def read_int(self, address: int) -> int:
        """Return the unsigned integer stored at the given RAM address."""
        return bits8_to_int(self.read_bits(address))

    def write_bits(self, address: int, bits: List[int]) -> None:
        """Validate and store an 8-bit vector at the given RAM address."""
        addr = CPUValidator.validate_address(address, self.size)
        bits8_to_int(bits)
        self._cells[addr] = list(bits)

    def write_int(self, address: int, value: int) -> None:
        """Store an unsigned integer in [0, 255] at the given RAM address."""
        addr = CPUValidator.validate_address(address, self.size)
        byte_val = CPUValidator.validate_byte(value)
        self._cells[addr] = int_to_bits8(byte_val)

    def dump(self) -> List[int]:
        """Return all RAM cell values as unsigned integers."""
        return [bits8_to_int(cell) for cell in self._cells]


class BusInterfaceUnit:
    """BIU managing instruction fetch (PC, IR) and memory bus transfers with RAM."""

    def __init__(self, ram: RAM) -> None:
        self.ram = ram
        self.pc: int = 0
        self.ir: str = "NOP"

    def fetch(self, program: List[Instruction]) -> Optional[Instruction]:
        """Fetch the next instruction at PC and advance PC."""
        if self.pc >= len(program):
            return None
        instr = program[self.pc]
        self.pc += 1
        self.ir = f"{instr.opcode} {instr.dest or ''} {'' if instr.src is None else instr.src}".strip()
        return instr

    def read_memory(self, address: int) -> List[int]:
        """Read an 8-bit word from RAM over the data bus."""
        return self.ram.read_bits(address)

    def write_memory(self, address: int, bits: List[int]) -> None:
        """Write an 8-bit word to RAM over the data bus."""
        self.ram.write_bits(address, bits)

    def reset(self) -> None:
        """Reset Program Counter and Instruction Register."""
        self.pc = 0
        self.ir = "NOP"


class ExecutionUnit:
    """EU containing the 4 general-purpose 8-bit registers, flags, and ALU."""

    def __init__(self) -> None:
        self.registers: Dict[str, Register8Bit] = {
            name: Register8Bit(name) for name in VALID_REGISTERS
        }
        self.alu = ALU8Bit()
        self.zero_flag: int = 0
        self.carry_flag: int = 0
        self.remainder: int = 0

    def get_register(self, name: str) -> Register8Bit:
        """Return the Register8Bit object for a validated register name."""
        reg_name = CPUValidator.validate_register(name)
        return self.registers[reg_name]

    def read_int(self, name: str) -> int:
        """Return the integer value held in a register."""
        return self.get_register(name).read_int()

    def write_int(self, name: str, value: int) -> None:
        """Write a validated 8-bit integer into a register."""
        self.get_register(name).write_int(CPUValidator.validate_byte(value))

    def execute_alu(self, opcode: str, dest: str, src: Optional[str] = None) -> None:
        """Execute an ALU operation and write the result back to the destination register."""
        dest_reg = self.get_register(dest)
        b_bits = self.get_register(src).read_bits() if src is not None else None
        alu_res = self.alu.execute(opcode, dest_reg.read_bits(), b_bits)
        dest_reg.write_bits(alu_res.result)
        self.zero_flag = alu_res.zero_flag
        self.carry_flag = alu_res.carry_or_overflow
        self.remainder = bits8_to_int(alu_res.remainder) if alu_res.remainder is not None else 0

    def snapshot(self) -> Dict[str, int]:
        """Return a dictionary mapping each register name to its current integer value."""
        return {name: reg.read_int() for name, reg in self.registers.items()}


class VonNeumannCPU:
    """Complete 8-bit von Neumann CPU coordinating RAM, BIU, and EU."""

    def __init__(self, ram_size: int = 16) -> None:
        self.ram = RAM(ram_size)
        self.biu = BusInterfaceUnit(self.ram)
        self.eu = ExecutionUnit()
        self.halted: bool = False

    def step(self, program: List[Instruction]) -> bool:
        """Execute a single fetch-decode-execute cycle. Returns False when halted."""
        if self.halted:
            return False
        instr = self.biu.fetch(program)
        if instr is None:
            self.halted = True
            return False

        op = CPUValidator.validate_opcode(instr.opcode)
        if op == "HLT":
            self.halted = True
            return False

        if op == "MOV":
            dest = CPUValidator.validate_register(instr.dest)
            if isinstance(instr.src, str) and instr.src.strip().upper() in VALID_REGISTERS:
                src_reg = CPUValidator.validate_register(instr.src)
                self.eu.get_register(dest).write_bits(self.eu.get_register(src_reg).read_bits())
            else:
                val = CPUValidator.validate_byte(instr.src, "Immediate value")
                self.eu.write_int(dest, val)
        elif op == "LOAD":
            dest = CPUValidator.validate_register(instr.dest)
            addr = CPUValidator.validate_address(instr.src, self.ram.size)
            self.eu.get_register(dest).write_bits(self.biu.read_memory(addr))
        elif op == "STORE":
            src_reg = CPUValidator.validate_register(instr.dest)
            addr = CPUValidator.validate_address(instr.src, self.ram.size)
            self.biu.write_memory(addr, self.eu.get_register(src_reg).read_bits())
        elif op == "NOT":
            dest = CPUValidator.validate_register(instr.dest)
            self.eu.execute_alu("NOT", dest)
        else:
            dest = CPUValidator.validate_register(instr.dest)
            src_reg = CPUValidator.validate_register(instr.src)
            self.eu.execute_alu(op, dest, src_reg)
        return True

    def run(self, program: List[Instruction], max_cycles: int = 100) -> List[Dict[str, object]]:
        """Run a program until HLT, end of program, or max_cycles, returning step traces."""
        if max_cycles < 1:
            raise CPUValidationError("max_cycles must be at least 1.")
        trace: List[Dict[str, object]] = []
        for _ in range(max_cycles):
            if not self.step(program):
                break
            trace.append(
                {
                    "pc": self.biu.pc,
                    "ir": self.biu.ir,
                    "registers": self.eu.snapshot(),
                    "zero_flag": self.eu.zero_flag,
                    "carry_flag": self.eu.carry_flag,
                }
            )
        return trace
