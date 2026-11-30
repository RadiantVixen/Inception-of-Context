import pytest
from calculator import Calculator
from main import calculate


def test_add():
    assert calculate("add", 10, 5) == 15


def test_subtract():
    assert calculate("subtract", 10, 5) == 5


def test_multiply():
    assert calculate("multiply", 10, 5) == 50


def test_divide():
    assert calculate("divide", 10, 5) == 2


def test_divide_by_zero():
    with pytest.raises(ValueError):
        calculate("divide", 10, 0)