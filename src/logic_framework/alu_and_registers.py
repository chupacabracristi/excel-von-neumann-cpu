"""8-bit registers and Arithmetic Logic Unit (ALU) built strictly from logic gates."""

from dataclasses import dataclass
from typing import List, Optional, Tuple

from src.logic_framework.gates_and_adders import (
    bits8_to_int,
    gate_and,
    gate_not,
    gate_or,
    gate_xor,
    int_to_bits8,
    ripple_carry_adder_8bit,
)


def _ensure_8bits(bits: List[int]) -> None:
    if len(bits) != 8:
        raise ValueError("Operand must be an 8-bit list.")


class Register8Bit:
    """8-bit hardware register storing binary data."""

    def __init__(self, name: str, initial_value: int = 0) -> None:
        """Initialize register with a label and unsigned 8-bit value."""
        self.name = name
        self._bits: List[int] = int_to_bits8(initial_value)

    def read_bits(self) -> List[int]:
        """Return a copy of the 8 stored bits (MSB-first)."""
        return list(self._bits)

    def read_int(self) -> int:
        """Return the unsigned integer value stored in the register."""
        return bits8_to_int(self._bits)

    def write_bits(self, bits: List[int]) -> None:
        """Validate and store an 8-bit vector."""
        bits8_to_int(bits)
        self._bits = list(bits)

    def write_int(self, value: int) -> None:
        """Store an unsigned integer in [0, 255]."""
        self._bits = int_to_bits8(value)

    def reset(self) -> None:
        """Clear all 8 bits to 0."""
        self._bits = [0] * 8


def bitwise_not_8bit(bits: List[int]) -> List[int]:
    """Apply NOT gate to each bit of an 8-bit vector."""
    _ensure_8bits(bits)
    return [gate_not(b) for b in bits]


def bitwise_and_8bit(a: List[int], b: List[int]) -> List[int]:
    """Apply AND gate bit-by-bit across two 8-bit vectors."""
    _ensure_8bits(a)
    _ensure_8bits(b)
    return [gate_and(x, y) for x, y in zip(a, b)]


def bitwise_or_8bit(a: List[int], b: List[int]) -> List[int]:
    """Apply OR gate bit-by-bit across two 8-bit vectors."""
    _ensure_8bits(a)
    _ensure_8bits(b)
    return [gate_or(x, y) for x, y in zip(a, b)]


def bitwise_xor_8bit(a: List[int], b: List[int]) -> List[int]:
    """Apply XOR gate bit-by-bit across two 8-bit vectors."""
    _ensure_8bits(a)
    _ensure_8bits(b)
    return [gate_xor(x, y) for x, y in zip(a, b)]


def subtract_8bit(a: List[int], b: List[int]) -> Tuple[List[int], int]:
    """Compute a - b using two's complement addition: a + (~b) + 1.

    Returns:
        Tuple (diff_bits_8, borrow_flag) where borrow_flag == 1 iff a < b.
    """
    inv_b = bitwise_not_8bit(b)
    diff, carry = ripple_carry_adder_8bit(a, inv_b, carry_in=1)
    borrow = gate_not(carry)
    return diff, borrow


def multiply_8bit(a: List[int], b: List[int]) -> Tuple[List[int], int]:
    """Multiply two 8-bit numbers via shift-and-add using the ripple-carry adder.

    Returns:
        Tuple (product_bits_8, overflow_flag).
    """
    _ensure_8bits(a)
    _ensure_8bits(b)
    acc = [0] * 8
    overflow = 0
    for shift in range(8):
        if b[7 - shift] == 1:
            if any(a[:shift]):
                overflow = 1
            shifted = a[shift:] + [0] * shift
            acc, carry = ripple_carry_adder_8bit(acc, shifted)
            overflow = gate_or(overflow, carry)
    return acc, overflow


def divide_8bit(a: List[int], b: List[int]) -> Tuple[List[int], List[int]]:
    """Unsigned 8-bit binary long division using gate-level subtraction.

    Returns:
        Tuple (quotient_bits_8, remainder_bits_8).

    Raises:
        ZeroDivisionError: If divisor b is zero.
    """
    _ensure_8bits(a)
    if bits8_to_int(b) == 0:
        raise ZeroDivisionError("Cannot divide by zero in 8-bit ALU.")
    quotient = [0] * 8
    remainder = [0] * 8
    for idx in range(8):
        remainder = remainder[1:] + [a[idx]]
        diff, borrow = subtract_8bit(remainder, b)
        if borrow == 0:
            remainder = diff
            quotient[idx] = 1
    return quotient, remainder


@dataclass(frozen=True)
class ALUResult:
    """Immutable output of an 8-bit ALU operation."""

    result: List[int]
    zero_flag: int
    carry_or_overflow: int
    remainder: Optional[List[int]] = None


class ALU8Bit:
    """8-bit Arithmetic Logic Unit supporting ADD, SUB, MUL, DIV, AND, OR, XOR, NOT."""

    def execute(self, opcode: str, a: List[int], b: Optional[List[int]] = None) -> ALUResult:
        """Execute an arithmetic or logic operation on 8-bit operands."""
        op = opcode.upper()
        rem: Optional[List[int]] = None
        flag = 0

        if op == "NOT":
            res = bitwise_not_8bit(a)
        elif b is None:
            raise ValueError(f"Operation {op!r} requires a second operand.")
        elif op == "ADD":
            res, flag = ripple_carry_adder_8bit(a, b)
        elif op == "SUB":
            res, flag = subtract_8bit(a, b)
        elif op == "MUL":
            res, flag = multiply_8bit(a, b)
        elif op == "DIV":
            res, rem = divide_8bit(a, b)
        elif op == "AND":
            res = bitwise_and_8bit(a, b)
        elif op == "OR":
            res = bitwise_or_8bit(a, b)
        elif op == "XOR":
            res = bitwise_xor_8bit(a, b)
        else:
            raise ValueError(f"Unsupported ALU opcode: {opcode!r}")

        zero_flag = 1 if bits8_to_int(res) == 0 else 0
        return ALUResult(result=res, zero_flag=zero_flag, carry_or_overflow=flag, remainder=rem)
