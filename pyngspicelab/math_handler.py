"""
Math Handler Module.

This module parses mathematical expressions, extracts required signals,
and evaluates expressions using supplied simulation signal values.
"""

# Python libraries
import ast
import math
from typing import Callable, Mapping

class MathHandler:
    """Parses, validates and evaluates a mathematical expression."""

    # Supported mathematical functions
    _FUNCTIONS: dict[str, Callable[[float], float]] = {
        "sqrt": math.sqrt,
        "abs": abs,
    }

    def __init__(self, expression: str) -> None:
        """
        Initialize the math handler and parse the supplied expression.

        The expression is parsed and validated only once. The resulting AST
        is stored internally and reused for subsequent evaluations.

        :param expression: Mathematical expression provided by the user.
        :type expression: str
        :raises ValueError: If the expression is syntactically invalid
            or contains unsupported elements.
        """
        self._expression = expression

        try:
            self._expression_tree = ast.parse(self._expression, mode="eval")
        except SyntaxError as error:
            raise ValueError("Invalid mathematical expression.") from error

        self._required_signals: tuple[str, ...] = ()

        # A local set while extracting unique signals.
        required_signals: set[str] = set()

        # Validate the expression and extract its signal dependencies.
        self._validate_node(
            self._expression_tree.body,
            required_signals,
        )

        self._required_signals = tuple(sorted(required_signals))

    @property
    def expression(self) -> str:
        """
        Return the original mathematical expression.

        :return: Original expression supplied by the user.
        :rtype: str
        """
        return self._expression

    def extract_signals(self) -> tuple[str, ...]:
        """
        Return the unique circuit signals used in the expression.

        :return: Tuple containing the required signal names.
        :rtype: tuple[str, ...]
        """
        return self._required_signals

    def evaluate(self, signal_values: Mapping[str, float]) -> float:
        """
        Evaluate the expression using the supplied signal values.

        :param signal_values: Mapping of signal names to their current values.
        :type signal_values: Mapping[str, float]
        :return: Evaluated expression result.
        :rtype: float
        :raises ValueError: If a required signal value is missing.
        """
        missing_signals = set(self._required_signals) - set(signal_values)

        if missing_signals:
            raise ValueError(
                f"Missing signal values: {', '.join(sorted(missing_signals))}"
            )

        return float(
            self._evaluate_node(
                self._expression_tree.body,
                signal_values,
            )
        )

    def _validate_node(
        self,
        node: ast.expr,
        required_signals: set[str],
    ) -> None:
        """
        Validate an AST node and extract its required signal dependencies.

        :param node: AST node to validate.
        :type node: ast.expr
        :param required_signals: Set in which extracted signals are stored.
        :type required_signals: set[str]
        :return: None
        :rtype: None
        :raises ValueError: If the AST node contains an unsupported operation.
        """
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(
                node.value, (int, float)
            ):
                raise ValueError("Only numeric constants are supported.")
            return

        if isinstance(node, ast.BinOp):
            if not isinstance(
                node.op,
                (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow),
            ):
                raise ValueError("Unsupported mathematical operator.")

            self._validate_node(node.left, required_signals)
            self._validate_node(node.right, required_signals)
            return

        if isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, (ast.UAdd, ast.USub)):
                raise ValueError("Unsupported unary operator.")

            self._validate_node(node.operand, required_signals)
            return

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.keywords:
                raise ValueError("Unsupported function call.")

            function = node.func.id

            # Handle supported mathematical functions.
            if function in self._FUNCTIONS:
                if len(node.args) != 1:
                    raise ValueError(
                        f"Function '{function}' requires exactly one argument."
                    )

                self._validate_node(node.args[0], required_signals)
                return

            # Other single-argument function calls are treated as signals.
            if len(node.args) != 1:
                raise ValueError("Invalid signal expression.")
            
            # Extract and store the signal name.
            required_signals.add(self._get_signal_name(node))
            return

        raise ValueError(
            f"Unsupported expression element: {ast.dump(node)}"
        )

    def _evaluate_node(
        self,
        node: ast.expr,
        signal_values: Mapping[str, float],
    ) -> float:
        """
        Recursively evaluate an AST node.

        :param node: AST node to evaluate.
        :type node: ast.expr
        :param signal_values: Mapping of signal names to their current values.
        :type signal_values: Mapping[str, float]
        :return: Evaluated numerical value of the node.
        :rtype: float
        :raises ValueError: If the node cannot be evaluated.
        """
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError("Only numeric constants are supported.")

            return float(node.value)

        if isinstance(node, ast.BinOp):
            left = self._evaluate_node(node.left, signal_values)
            right = self._evaluate_node(node.right, signal_values)

            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            if isinstance(node.op, ast.Pow):
                return float(left**right)

        if isinstance(node, ast.UnaryOp):
            value = self._evaluate_node(node.operand, signal_values)

            if isinstance(node.op, ast.USub):
                return -value
            if isinstance(node.op, ast.UAdd):
                return value

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("Unsupported function call.")

            function = node.func.id

            if function in self._FUNCTIONS:
                argument = self._evaluate_node(
                    node.args[0],
                    signal_values,
                )
                result = self._FUNCTIONS[function](argument)
                return float(result)
            
            signal_name = self._get_signal_name(node)
            return float(signal_values[signal_name])

        raise ValueError(
            f"Unsupported expression element: {ast.dump(node)}"
        )

    @staticmethod
    def _get_signal_name(node: ast.Call) -> str:
        """
        Extract a normalized signal name from a function call.

        :param node: AST function call representing a signal.
        :type node: ast.Call
        :return: Normalized signal name.
        :rtype: str
        :raises ValueError: If the signal name is invalid.
        """
        if not isinstance(node.func, ast.Name):
            raise ValueError("Invalid signal expression.")

        function = node.func.id
        argument = node.args[0]

        if isinstance(argument, ast.Name):
            name = argument.id

        elif isinstance(argument, ast.Constant) and isinstance(argument.value, str):
            name = argument.value

        else:
            raise ValueError("Invalid signal name.")

        if not name.strip():
            raise ValueError("Signal name cannot be empty.")

        return f"{function}({name.strip()})"
