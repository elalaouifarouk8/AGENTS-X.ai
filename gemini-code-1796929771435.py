import ast
import operator
import statistics
from typing import List

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def _safe_eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPERATORS:
        return _OPERATORS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported mathematical expression")


def evaluate_math(expression: str) -> dict:
    """Safely evaluate an arithmetic expression without executing arbitrary code.

    Args:
        expression: Math expression such as '(1450 * 0.18) + 42'.

    Returns:
        Dictionary containing the status and numeric result.
    """
    try:
        tree = ast.parse(expression.strip(), mode="eval")
        result = _safe_eval(tree.body)
        return {"status": "success", "expression": expression, "result": result}
    except Exception as exc:
        return {"status": "error", "error": str(exc)}


def run_data_transform(numbers: List[float]) -> dict:
    """Compute descriptive statistics for a list of numbers.

    Args:
        numbers: A list of numeric values to summarize.

    Returns:
        Dictionary with count, sum, mean, median, min, and max.
    """
    if not numbers:
        return {"status": "error", "error": "Input list cannot be empty."}
    return {
        "status": "success",
        "count": len(numbers),
        "sum": sum(numbers),
        "mean": round(statistics.mean(numbers), 4),
        "median": statistics.median(numbers),
        "min": min(numbers),
        "max": max(numbers),
    }