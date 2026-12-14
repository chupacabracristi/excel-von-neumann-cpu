"""Input validation layer for 8-bit CPU values, registers, RAM addresses, and opcodes."""

from typing import Any

VALID_REGISTERS = ("AX", "BX", "CX", "DX")
VALID_OPCODES = (
    "MOV", "LOAD", "STORE",
    "ADD", "SUB", "MUL", "DIV",
    "AND", "OR", "XOR", "NOT",
    "HLT",
)


class CPUValidationError(ValueError):
    """Raised when CPU operands, addresses, registers, or opcodes are invalid."""


class CPUValidator:
    """Validates raw user and program inputs before execution."""

    @staticmethod
    def _parse_int(value: Any, name: str) -> int:
        if isinstance(value, bool):
            raise CPUValidationError(f"{name} must be an integer, not a boolean.")
        if isinstance(value, int):
            return value
        if isinstance(value, str):
            try:
                return int(value.strip())
            except ValueError as exc:
                raise CPUValidationError(f"{name} must be a valid integer.") from exc
        raise CPUValidationError(f"{name} must be a valid integer.")

    @classmethod
    def validate_byte(cls, value: Any, name: str = "Byte") -> int:
        """Validate an unsigned 8-bit integer in [0, 255]."""
        val = cls._parse_int(value, name)
        if not (0 <= val <= 255):
            raise CPUValidationError(f"{name} must be between 0 and 255.")
        return val

    @classmethod
    def validate_address(cls, address: Any, ram_size: int = 16) -> int:
        """Validate a RAM address within [0, ram_size - 1]."""
        if ram_size < 1:
            raise CPUValidationError("RAM size must be at least 1.")
        addr = cls._parse_int(address, "RAM address")
        if not (0 <= addr < ram_size):
            raise CPUValidationError(f"RAM address must be between 0 and {ram_size - 1}.")
        return addr

    @staticmethod
    def validate_register(reg_name: Any) -> str:
        """Validate and normalize a register identifier (AX, BX, CX, DX)."""
        if not isinstance(reg_name, str):
            raise CPUValidationError("Register name must be a string.")
        name = reg_name.strip().upper()
        if name not in VALID_REGISTERS:
            raise CPUValidationError(f"Unknown register {reg_name!r}. Valid: {VALID_REGISTERS}.")
        return name

    @staticmethod
    def validate_opcode(opcode: Any) -> str:
        """Validate and normalize a CPU instruction opcode."""
        if not isinstance(opcode, str):
            raise CPUValidationError("Opcode must be a string.")
        op = opcode.strip().upper()
        if op not in VALID_OPCODES:
            raise CPUValidationError(f"Unsupported opcode {opcode!r}.")
        return op
