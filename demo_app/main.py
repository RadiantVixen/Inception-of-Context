from calculator import Calculator
from validators import validate_numbers


def calculate(operation, a, b):
    validate_numbers(a, b)

    calculator = Calculator()

    operations = {
        "add": calculator.add,
        "subtract": calculator.subtract,
        "multiply": calculator.multiply,
        "divide": calculator.divide
    }

    if operation not in operations:
        raise ValueError("Unknown operation")

    return operations[operation](a, b)


if __name__ == "__main__":
    result = calculate("add", 10, 5)
    print(f"Result: {result}")