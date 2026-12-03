"""
Simulation Handler Module.

This module performs the loading of the circuit into the ngspice. It also alters the values of components based on the configurations.
Finally, it handles the simulation runs.
"""

# python libraries
import logging
from pathlib import Path
from typing import Optional

# 3rd party libraries

# own libraries
from .circuit_handler import CircuitHandler
from .trigger_handler import TriggerHandler, TriggerCondition
from .ngspice_wrapper import NgspiceWrapper
from .dtos import TriggerDto

# configure root logger
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimulationHandler:
    """Class that handles simulation runs and communications with ngspice_wrapper library."""

    _circuit_handler: CircuitHandler  # CircuitHandler object allowing communication with CircuitHandler module
    _ngspice: NgspiceWrapper  # NgspiceWrapper object allowing communication with ngspice_wrapper library
    _result_directory: Path
    _prepared_triggers: dict[int, TriggerCondition]
    _available_signals: list[str]

    def __init__(self, results_dir: Path):
        """Initialize the member variables of the SimulationHandler class."""
        self._circuit_handler = CircuitHandler()
        self._ngspice = NgspiceWrapper()

        # Create a 'results' directory in the current working directory.
        self._result_directory = results_dir
        self._result_directory.mkdir(parents=True, exist_ok=True)

        self._prepared_triggers = {}
        self._available_signals = []

    def set_circuit_handler(self, circuit_handler: "CircuitHandler") -> None:
        """
        Set the circuit handler that this simulation handler communicates with.

        The handler is set after construction, not in the constructor, because
        SimulationHandler and CircuitHandler depend on each other and cannot both be passed in at creation time.

        :param circuit_handler: Circuit handler used to request circuit and configuration information
        :type circuit_handler: CircuitHandler
        """
        self._circuit_handler = circuit_handler

    def start_simulation_process(self, config_number: int) -> None:
        """
        Simulate a configuration with the given configuration number.
        
        :param config_number: Configuration number of the configuration for which simulation is required
        :type config_number: int
        """
        logger.info(f"Starting simulation process for config_number: {config_number}")

        # Create a Trigger Handler object
        self._trigger_handler = None

        # Communicate with CircuitHandler for configuration information
        config_info = self._circuit_handler.get_circuit_info(config_number)

        if config_info is None:
            logger.info("Configuration does not exist.")
            return

        # Check if dynamic stopping of simulation is enabled
        if config_info.trigger_condition is not None:

            trigger_condition = self._prepared_triggers.get(config_number)

            if trigger_condition is None:
                raise RuntimeError(f"Trigger for configuration {config_number} was not prepared during circuit initialization.")

            self._trigger_handler = TriggerHandler(trigger_condition, self._ngspice)

            self._ngspice._on_data_user_cb = self._trigger_handler.on_simulation_data
        else:
            self._trigger_handler = None
            self._ngspice._on_data_user_cb = None

        # Set P-Spice behavior to avoid file path case sensitivity issue
        self._ngspice.command("set ngbehavior=ps")

        # Source configuration schematic file path (Load the schematic into ngspice)
        if config_info.config_path is None:
            raise ValueError("Configuration path cannot be None")
        self._ngspice.source_file(config_info.config_path)

        # The following lines are to check component values and models
        # self._ngspice.command("show rload")
        # self._ngspice.command("show c2")
        # self._ngspice.command("listing")

        # Setup transient simulation command
        # tran_cmd = f"{config_info.sim_type} {config_info.sim_time_step} {config_info.sim_time}"

        # Perform transient simulation in background
        self._ngspice.run_background()
        self._ngspice.wait_until_done()

        # Save simulation results in a raw file
        if config_info.circuit_name is None:
            raise ValueError("Configuration path cannot be None")
        raw_result = self._save_raw_file(config_info.circuit_name, config_number)
        logger.info(f"Results saved to: {raw_result}")

    def _save_raw_file(self, circuit_name: str, config_number: int) -> Path:
        """
        Save raw file of the immediate simulation by communicating with ngspice.
        
        :param circuit_name: Name of the original schematic circuit file
        :type circuit_name: str
        :param config_number: Configuration number of the configuration whose simulation is completed
        :type config_number: int
        :return: File path of the save result
        :rtype: Path
        """
        # File path variable defining the naming convention of result files
        raw_file = (self._result_directory / f"{circuit_name}-configuration_{config_number}.raw")

        # Communicate with ngspice_wrapper library to write results to raw file
        self._ngspice.command(f"write {raw_file}")

        return Path(raw_file)

    def prepare_trigger(self, config_number: int, trigger_condition: Optional[TriggerDto]) -> None:
        """
        Prepare and validate the trigger condition for a configuration.

        Creates the appropriate trigger condition using the user-provided trigger
        input and stores the validated trigger condition for later use during
        simulation.

        :param config_number: Configuration number associated with the trigger.
        :type config_number: int
        :param trigger_condition: User-provided trigger input containing the trigger
            type and condition string. None if no trigger is specified.
        :type trigger_condition: Optional[TriggerDto]
        :raises ValueError: If the trigger type is unknown or the condition string
            or signal is invalid.
        """
        if trigger_condition is None:
            return None  # no trigger given, the simulation runs for the full sim_time

        prepared_trigger = TriggerHandler.select_trigger_type(trigger_condition)

        self._prepared_triggers[config_number] = prepared_trigger

    def set_available_signals(self, signals: list[str]) -> None:
        """Set the signals available in the initialized circuit.

        :param signals: List of available circuit signals.
        :type signals: list[str]
        """
        self._available_signals = signals
        TriggerCondition.set_available_signals(signals)
