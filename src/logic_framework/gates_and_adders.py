"""Fundamental logic gates and 8-bit binary adders built from scratch."""

from typing import List, Tuple


def _check_bit(bit: int) -> int:
    """Validate that a value is strictly integer 0 or 1 (rejecting booleans)."""
    if isinstance(bit, bool) or bit not in (0, 1):
        raise ValueError(f"Bit must be integer 0 or 1, got {bit!r}.")
    return bit


def gate_not(a: int) -> int:
    """Logical NOT gate: returns 1 if a == 0, else 0."""
    return 1 - _check_bit(a)


def gate_and(a: int, b: int) -> int:
    """Logical AND gate: returns 1 iff both inputs are 1."""
    return _check_bit(a) * _check_bit(b)


def gate_or(a: int, b: int) -> int:
    """Logical OR gate: returns 1 if at least one input is 1."""
    a_val = _check_bit(a)
    b_val = _check_bit(b)
    return 1 if (a_val + b_val) > 0 else 0


def gate_xor(a: int, b: int) -> int:
    """Logical XOR gate constructed strictly from NOT, AND, and OR gates."""
    a_val = _check_bit(a)
    b_val = _check_bit(b)
    return gate_or(
        gate_and(a_val, gate_not(b_val)),
        gate_and(gate_not(a_val), b_val),
    )


def half_adder(a: int, b: int) -> Tuple[int, int]:
    """1-bit Half-Adder built from XOR and AND gates.

    Returns:
        Tuple (sum_bit, carry_bit).
    """
    sum_bit = gate_xor(a, b)
    carry_bit = gate_and(a, b)
    return sum_bit, carry_bit


def full_adder(a: int, b: int, carry_in: int) -> Tuple[int, int]:
    """1-bit Full-Adder chained from two Half-Adders and an OR gate.

    Returns:
        Tuple (sum_bit, carry_out).
    """
    s1, c1 = half_adder(a, b)
    sum_bit, c2 = half_adder(s1, carry_in)
    carry_out = gate_or(c1, c2)
    return sum_bit, carry_out


def int_to_bits8(value: int) -> List[int]:
    """Convert an unsigned integer in [0, 255] to an 8-bit MSB-first list."""
    if isinstance(value, bool) or not isinstance(value, int) or not (0 <= value <= 255):
        raise ValueError("Value must be an integer in [0, 255].")
    return [(value >> shift) & 1 for shift in range(7, -1, -1)]


def bits8_to_int(bits: List[int]) -> int:
    """Convert an 8-bit MSB-first list of 0/1 bits into an unsigned integer."""
    if len(bits) != 8:
        raise ValueError("Bit vector must have length 8.")
    total = 0
    for bit in bits:
        total = (total << 1) | _check_bit(bit)
    return total


def ripple_carry_adder_8bit(
    bits_a: List[int], bits_b: List[int], carry_in: int = 0
) -> Tuple[List[int], int]:
    """8-bit Ripple-Carry Adder built from 8 chained Full-Adders.

    Args:
        bits_a: 8-bit MSB-first operand A.
        bits_b: 8-bit MSB-first operand B.
        carry_in: Initial carry bit (0 for addition, 1 for two's complement subtraction).

    Returns:
        Tuple (result_bits_8, carry_out).
    """
    if len(bits_a) != 8 or len(bits_b) != 8:
        raise ValueError("Both operands must be 8-bit lists.")

    carry = _check_bit(carry_in)
    result = [0] * 8
    for idx in range(7, -1, -1):
        sum_bit, carry = full_adder(bits_a[idx], bits_b[idx], carry)
        result[idx] = sum_bit
    return result, carry
