def validate_numbers(a, b):
    if not isinstance(a, (int, float)):
        raise TypeError("First argument must be numeric")

    if not isinstance(b, (int, float)):
        raise TypeError("Second argument must be numeric")

    return True