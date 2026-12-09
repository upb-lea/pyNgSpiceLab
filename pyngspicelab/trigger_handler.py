"""
Trigger Handler Module.

This module performs the dynamic stopping of the simulation based on a trigger condition provided by the user.
"""

# python libraries
import logging
import difflib
import operator
import re
from abc import ABC, abstractmethod
from enum import Enum
from collections import deque
from typing import Callable, Dict, Type, List

# 3rd party libraries

# own libraries
from .ngspice_wrapper import NgspiceWrapper
from .dtos import TriggerDto, TriggerTypeEnum
from .math_handler import MathHandler

# configure root logger
logger = logging.getLogger(__name__)

class TriggerCondition(ABC):
    """An abstract class for defining different trigger conditions."""

    _available_signals: List[str] = []

    @classmethod
    def set_available_signals(cls, signals: List[str]) -> None:
        """
        Set the available simulation signals extracted from the circuit.

        :param signals: List of available ngspice signal names.
        :type signals: List[str]
        """
        cls._available_signals = list(signals)

    def __init__(self, condition: str):
        """
        Store the condition string and validate it immediately.

        :param condition: Trigger condition as written by the user (e.g. 'v(out) > 1.5')
        :type condition: str
        :raises ValueError: If the condition string is invalid
        """
        self.condition = condition
        self._required_signals: tuple[str, ...] = ()
        self._simulation_signals: dict[str, str] = {}
        self.validate()  # checks the trigger syntax and extracts the user-facing signal
        self._validate_signal_names()  # resolves the signal name and checks whether it exists in the circuit

    @property
    @abstractmethod
    def required_signals(self) -> tuple[str, ...]:
        """
        Return the names of the simulation signals that the trigger observes.

        :return: Name of the observed signals
        :rtype: tuple[str, ...]
        """
        pass

    @property
    def simulation_signals(self) -> dict[str, str]:
        """
        Return the resolved ngspice simulation signals' name.

        :return: Resolved simulation signals' name.
        :rtype: dict[str, str]
        """
        return self._simulation_signals
    
    def _resolve_signal_name(self, signal: str) -> str:
        """
        Convert a user-defined signal expression into an ngspice simulation signal name.

        :param signal: User-defined signal expression, e.g. 'v(out)' or 'i(L1)'.
        :type signal: str
        :return: Corresponding ngspice simulation signal name.
        :rtype: str
        :raises ValueError: If the signal expression has an invalid format.
        """
        match = re.fullmatch(
            r"\s*([vi])\s*\(\s*([^)]+)\s*\)\s*",
            signal,
            re.IGNORECASE,
        )

        if not match:
            raise ValueError(
                f"Invalid signal expression '{signal}'. "
                "Expected format: 'v(<node_name>)' or 'i(<component_name>)'."
            )

        signal_type = match.group(1).lower()
        name = match.group(2).strip().lower()

        if signal_type == "v":
            return name

        return f"@{name}[i]"

    def _validate_signal_names(self) -> None:
        """
        Resolve the trigger signal and check its availability in the circuit.

        :raises ValueError: If the signal is not available in the circuit.
        """
        for signal in self._required_signals:

            simulation_signal = self._resolve_signal_name(signal)

            if simulation_signal not in self._available_signals:
                raise ValueError(
                    f"Signal '{signal}' is not available in the circuit."
                )

            self._simulation_signals[signal] = simulation_signal

    @abstractmethod
    def validate(self) -> None:
        """
        Parse and validate the condition string and store the parsed parts.

        :raises ValueError: If the condition string is invalid
        """
        pass

    @abstractmethod
    def evaluate(self, values: dict[str, float]) -> bool:
        """
        Evaluate the trigger condition against new simulation data.

        :param values: Latest simulation data, keyed by signal name
        :type values: dict[str, float]
        :return: True, if the trigger condition is met
        :rtype: bool
        """
        pass

class ComparisonOperator(Enum):
    """Enum of the supported comparison operators, each bound to its callable from the operator module."""

    GT = (">", operator.gt)
    LT = ("<", operator.lt)
    GE = (">=", operator.ge)
    LE = ("<=", operator.le)
    EQ = ("==", operator.eq)
    NE = ("!=", operator.ne)

    _func: Callable[[float, float], bool]  # comparison function bound to the member

    def __new__(cls, symbol: str, func: Callable[[float, float], bool]) -> "ComparisonOperator":
        """
        Create an enum member whose value is the operator symbol and which stores the comparison function.

        :param symbol: Operator symbol used as the enum value (e.g. '>=')
        :type symbol: str
        :param func: Comparison function that implements the operator
        :type func: Callable[[float, float], bool]
        :return: The new enum member
        :rtype: ComparisonOperator
        """
        obj = object.__new__(cls)
        obj._value_ = symbol  # makes ComparisonOperator(">=") work as a lookup by symbol
        obj._func = func
        return obj

    def __call__(self, a: float, b: float) -> bool:
        """
        Apply the comparison operator to two numbers.

        :param a: Left operand
        :type a: float
        :param b: Right operand
        :type b: float
        :return: Result of the comparison 'a <operator> b'
        :rtype: bool
        """
        return self._func(a, b)


class ThresholdTrigger(TriggerCondition):
    """Trigger that fires when a signal compares true against a fixed threshold (e.g. 'v(out) > 1.5')."""

    _required_signals: tuple[str, ...]  # names of the observed signals (lowercase)
    _comparison: ComparisonOperator  # comparison operator parsed from the condition
    _threshold: float  # value the signal is compared against
    _math_handler: MathHandler  # a math object to resolve signal expressions

    # Supported format of the trigger condition string: '<signal> <operator> <number>'
    _PATTERN = re.compile(
        r"(?P<expression>.+?)\s*"  # signal expression, e.g. v(out) * i(out)
        r"(?P<op>>=|<=|==|!=|>|<)\s*"  # comparison operator
        r"(?P<value>[-+]?\d*\.?\d+(?:e[-+]?\d+)?)\s*$",  # plain number, e.g. 3.3, -0.5, 1e-3
        re.IGNORECASE,
    )

    @property
    def required_signals(self) -> tuple[str, ...]:
        """
        Return the names of the observed signals.

        :return: Names of the observed signals
        :rtype: tuple[str, ...]
        """
        return self._required_signals

    def validate(self) -> None:
        """
        Check the condition string against the supported format and store signal, operator and threshold.

        :raises ValueError: If the condition does not match the supported format
        """
        pattern_match = self._PATTERN.match(self.condition)
        if not pattern_match:
            raise ValueError(
                f"Invalid threshold condition '{self.condition}'. "
                "Supported format: '<expression> <operator> <number>', e.g. 'v(out) > 1.5'"
            )

        # Extract signal names
        expression = pattern_match["expression"].lower()  # SPICE is case-insensitive, normalize to lowercase

        # Create an object using the expression
        self._math_handler = MathHandler(expression)

        self._required_signals = self._math_handler.extract_signals()

        # The regex only lets valid symbols through
        self._comparison = ComparisonOperator(pattern_match["op"])  # type: ignore[call-arg]

        # The regex only lets valid numbers through
        self._threshold = float(pattern_match["value"])

    def evaluate(self, values: dict[str, float]) -> bool:
        """
        Compare the current signal value against the threshold.

        :param values: Current simulation values, keyed by signal name
        :type values: dict[str, float]
        :return: True, if the comparison holds
        :rtype: bool
        """
        # Filter the required signal values from all the values
        signal_values = {
            signal: values[simulation_signal]
            for signal, simulation_signal in self._simulation_signals.items()
        }
        expression_value = self._math_handler.evaluate(signal_values)

        return self._comparison(expression_value, self._threshold)

class CrossDirection(Enum):
    """Enum of the supported threshold crossing directions."""

    RISING = "rising"
    FALLING = "falling"
    CROSS = "cross"  # Both directions


class CrossingTrigger(TriggerCondition):
    """Trigger that fires when a signal crosses a threshold in the requested direction (e.g. 'v(out) = 1.5 rising')."""

    _required_signals: tuple[str, ...]  # the names of signals in the expression
    _threshold: float  # level the signal has to cross
    _direction: CrossDirection  # direction of the crossing that fires the trigger
    _prev: float | None  # previous sample, None until the first one arrives
    _math_handler: MathHandler

    # Supported format of the trigger condition string: '<expression> = <number> [rising|falling|cross]'
    _PATTERN = re.compile(
        r"(?P<expression>.+?)\s*=\s*"  # signal expression, e.g. v(out) * i(out)
        r"(?P<value>[-+]?\d*\.?\d+(?:e[-+]?\d+)?)"  # plain number, e.g. 3.3, -0.5, 1e-3
        r"(?:\s+(?P<direction>rising|falling|cross))?\s*$",  # optional direction, default: cross
        re.IGNORECASE,
    )

    def __init__(self, condition: str):
        """
        Validate the condition and initialize the crossing detection state.

        :param condition: Trigger condition as written by the user (e.g. 'v(out) = 1.5 rising')
        :type condition: str
        :raises ValueError: If the condition string is invalid
        """
        super().__init__(condition)
        self._prev = None  # no previous sample yet

    @property
    def required_signals(self) -> tuple[str, ...]:
        """
        Return the names of the observed signal.

        :return: Names of the observed signal
        :rtype: tuple[str, ...]
        """
        return self._required_signals

    def validate(self) -> None:
        """
        Check the condition string against the supported format and store signal, threshold and direction.

        :raises ValueError: If the condition does not match the supported format
        """
        pattern_match = self._PATTERN.match(self.condition)
        if not pattern_match:
            raise ValueError(
                f"Invalid crossing condition '{self.condition}'. "
                "Supported format: '<expression> = <number> [rising|falling|cross]', "
                "e.g. 'v(out) * i(out) = 1.5 rising'"
            )

        # Extract signal names
        expression = pattern_match["expression"].lower()  # SPICE is case-insensitive, normalize to lowercase

        self._math_handler = MathHandler(expression)

        self._required_signals = self._math_handler.extract_signals()

        # The regex only lets valid numbers through
        self._threshold = float(pattern_match["value"])

        # Direction is optional, a crossing in both directions is the default
        direction = (pattern_match["direction"] or "cross").lower()
        self._direction = CrossDirection(direction)  # regex guarantees a valid value

    def evaluate(self, values: dict[str, float]) -> bool:
        """
        Check whether the signal crossed the threshold between the previous and the current sample.

        :param values: Current simulation values, keyed by signal name
        :type values: dict[str, float]
        :return: True, if a crossing in the configured direction occurred
        :rtype: bool
        """
        # Filter the required signal values from all the values
        signal_values = {
            signal: values[simulation_signal]
            for signal, simulation_signal in self._simulation_signals.items()
        }        
        expression_value = self._math_handler.evaluate(signal_values)

        # Store the current value and keep the previous one for the comparison
        prev, self._prev = self._prev, expression_value
        if prev is None:  # first sample: no crossing possible
            return False

        rising = prev < self._threshold <= expression_value
        falling = prev > self._threshold >= expression_value

        if self._direction is CrossDirection.RISING:
            return rising
        if self._direction is CrossDirection.FALLING:
            return falling
        return rising or falling

class WindowStatistic(Enum):
    """Enum of the statistics that can be computed over a sliding window."""

    RANGE = "range"  # max - min over the window
    AVG = "avg"  # time-weighted average over the window


class SlidingWindowTrigger(TriggerCondition):
    """Trigger that fires when a statistic of a signal over a sliding time window compares true against a threshold (e.g. 'avg(v(out), 1e-5) > 3.0')."""

    _required_signals: tuple[str, ...]  # the names of signals in the expression
    _statistic: WindowStatistic  # statistic computed over the window
    _comparison: ComparisonOperator  # comparison operator parsed from the condition
    _threshold: float  # value the statistic is compared against
    _window: float  # window length in seconds of simulation time
    _samples: deque[tuple[float, float]]  # (time, value) samples inside the window
    _integral: float  # running trapezoid integral over the samples
    _start_time: float | None  # simulation time of the first sample
    _math_handler: MathHandler

    # Supported format of the trigger condition string: '<avg|range>(<signal>, <window_seconds>) <operator> <number>'
    _PATTERN = re.compile(
        r"^\s*(?P<stat>avg|range)\(\s*"  # statistic over the window
        r"(?P<expression>.+?)\s*,\s*"  # signal expression, e.g. v(out) * i(out)
        r"(?P<window>\d*\.?\d+(?:e[-+]?\d+)?)\s*\)\s*"  # window length in seconds, e.g. 1e-5
        r"(?P<op>>=|<=|==|!=|>|<)\s*"  # comparison operator
        r"(?P<value>[-+]?\d*\.?\d+(?:e[-+]?\d+)?)\s*$",  # plain number, e.g. 3.3, -0.5, 1e-3
        re.IGNORECASE,
    )

    def __init__(self, condition: str):
        """
        Validate the condition and initialize the sliding window state.

        :param condition: Trigger condition as written by the user (e.g. 'avg(v(out), 1e-5) > 3.0')
        :type condition: str
        :raises ValueError: If the condition string is invalid
        """
        super().__init__(condition)
        self._samples = deque()  # (time, value)
        self._integral = 0.0  # running trapezoid integral
        self._start_time = None  # no sample yet

    @property
    def required_signals(self) -> tuple[str, ...]:
        """
        Return the names of the observed signal.

        :return: Names of the observed signal
        :rtype: tuple[str, ...]
        """
        return self._required_signals

    def validate(self) -> None:
        """
        Check the condition string against the supported format and store statistic, signal, window, operator and threshold.

        :raises ValueError: If the condition does not match the supported format or the window is not positive
        """
        pattern_match = self._PATTERN.match(self.condition)
        if not pattern_match:
            raise ValueError(
                f"Invalid sliding window condition '{self.condition}'. "
                "Supported format: '<avg|range>(<expression>, <window_seconds>) <operator> <number>', "
                "e.g. 'avg(v(out), 1e-5) > 3.0'"
            )

        # The regex only lets valid statistics through
        self._statistic = WindowStatistic(pattern_match["stat"].lower())

        # Extract signal names
        expression = pattern_match["expression"].lower()  # SPICE is case-insensitive, normalize to lowercase
        self._math_handler = MathHandler(expression)
        self._required_signals = self._math_handler.extract_signals()

        # The regex only lets valid numbers through
        self._window = float(pattern_match["window"])
        if self._window <= 0:
            raise ValueError(f"Invalid window length {self._window} in '{self.condition}'. Must be greater than 0.")

        # The regex only lets valid symbols through
        self._comparison = ComparisonOperator(pattern_match["op"])  # type: ignore[call-arg]
        self._threshold = float(pattern_match["value"])

    def evaluate(self, values: dict[str, float]) -> bool:
        """
        Add the new sample to the window and compare the window statistic against the threshold.

        :param values: Current simulation values, keyed by signal name (must also contain 'time')
        :type values: dict[str, float]
        :return: True, if a full window has elapsed and the comparison holds
        :rtype: bool
        """
        # Filter the required signal values from all the values
        signal_values = {
            signal: values[simulation_signal]
            for signal, simulation_signal in self._simulation_signals.items()
        }        
        expression_value = self._math_handler.evaluate(signal_values)

        t, v = values["time"], expression_value
        if self._start_time is None:
            self._start_time = t

        # Add the new sample and extend the running integral
        if self._samples:
            t_prev, v_prev = self._samples[-1]
            self._integral += 0.5 * (v + v_prev) * (t - t_prev)
        self._samples.append((t, v))

        # Drop samples that left the window (keep one at or before the window start)
        while len(self._samples) > 1 and self._samples[1][0] <= t - self._window:
            (ta, va), (tb, vb) = self._samples[0], self._samples[1]
            self._integral -= 0.5 * (va + vb) * (tb - ta)
            self._samples.popleft()

        # Don't judge until a full window of simulation time has passed
        if t - self._start_time < self._window:
            return False

        return self._comparison(self._compute(t), self._threshold)

    def _compute(self, t: float) -> float:
        """
        Compute the configured statistic over the samples currently in the window.

        :param t: Current simulation time
        :type t: float
        :return: Time-weighted average for AVG, or max minus min for RANGE
        :rtype: float
        """
        if self._statistic is WindowStatistic.AVG:
            # Time-weighted average from the running integral
            span = t - self._samples[0][0]
            return self._integral / span if span > 0 else self._samples[-1][1]

        # RANGE: spread between the highest and lowest sample in the window
        vals = [s[1] for s in self._samples]
        return max(vals) - min(vals)

class TriggerHandler:
    """Class that monitors simulation data and stops ngspice when the trigger condition is met."""

    # Trigger conditions lookup dictionary
    _REGISTRY: Dict[TriggerTypeEnum, Type[TriggerCondition]] = {
        TriggerTypeEnum.threshold: ThresholdTrigger,
        TriggerTypeEnum.crossing: CrossingTrigger,
        TriggerTypeEnum.sliding_window: SlidingWindowTrigger,
    }

    def __init__(self, trigger: TriggerCondition, ngspice_object: NgspiceWrapper):
        """
        Initialize the trigger handler with an already validated trigger.

        :param trigger: Validated trigger condition object
        :type trigger: TriggerCondition
        :param ngspice_object: Ngspice wrapper that is stopped when the trigger fires
        :type ngspice_object: NgspiceWrapper
        """
        self._trigger_condition = trigger  # creating the already validated trigger type

        self._ngspice_object = ngspice_object
        self._is_triggered = False
        self._signal_checked = False   # have we validated the signal name yet?
        self._signal_missing = False   # True if the signal doesn't exist in the data from ngspice

    def on_simulation_data(self, values: dict[str, float], step_index: int) -> None:
        """
        Handle new simulation data, evaluate the trigger and halt the simulation if it fires.

        :param values: Current simulation values, keyed by signal name.
        :type values: dict[str, float]
        :param step_index: Index of the current simulation step.
        :type step_index: int
        """
        if self._is_triggered or self._signal_missing:
            return

        signal_names = self._trigger_condition.simulation_signals

        # Check whether ngspice actually provides the signal during simulation
        if not self._signal_checked:
            self._signal_checked = True
            for signal_name in signal_names.values():
                if signal_name not in values:
                    self._signal_missing = True
                    self._warn_signal_not_found(signal_name, values)
                    return

        if self._trigger_condition.evaluate(values):
            self._is_triggered = True
            logger.info(f"Trigger fired at step {step_index}, halting simulation.")
            self._ngspice_object.stop()

    def _warn_signal_not_found(self, signal_name: str, values: dict[str, float]) -> None:
        """
        Log a warning that the trigger signal is missing, with close-match suggestions and the available signals.

        :param signal_name: Name of the signal that was not found
        :type signal_name: str
        :param values: Current simulation values, keyed by signal name
        :type values: dict[str, float]
        :return: None
        :rtype: None
        """
        available = sorted(values.keys())
        # Suggest up to three similar signal names
        suggestions = difflib.get_close_matches(signal_name, available, n=3)

        logger.warning(
            f"Trigger signal '{signal_name}' was not found in the simulation data. "
            f"The trigger is disabled and the simulation will run for the full simulation time."
        )
        if suggestions:
            logger.warning(f"Did you mean: {suggestions}?")
        logger.warning(f"Available signals ({len(available)}): {available}")

    @classmethod
    def select_trigger_type(cls, trigger_condition: TriggerDto) -> TriggerCondition:
        """
        Choose and create the trigger condition class matching the requested type.

        :param trigger_condition: User trigger input with type and condition string
        :type trigger_condition: TriggerDto
        :return: Validated trigger condition object
        :rtype: TriggerCondition
        :raises ValueError: If the trigger type is unknown or the condition string is invalid
        """
        try:
            trigger_cls = cls._REGISTRY[TriggerTypeEnum(trigger_condition.type)]

        except ValueError:
            # All valid trigger types
            valid = ", ".join(e.value for e in cls._REGISTRY)
            # Suppresses the original exception in the displayed trace-back using 'from None'
            raise ValueError(f"Unknown trigger type '{trigger_condition.type}'. Choose from: {valid}") from None
        
        return trigger_cls(trigger_condition.condition)
