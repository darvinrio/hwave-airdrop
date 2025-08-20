from millify import millify

def fmt_number(num: int, precision: int = 4) -> str:
    """
    Format a number with millify and specified precision.
    
    Args:
        num (int): The number to format.
        precision (int): The number of decimal places to include in the formatted string.
        
    Returns:
        str: The formatted number as a string.
    """
    return millify(num, precision=precision)