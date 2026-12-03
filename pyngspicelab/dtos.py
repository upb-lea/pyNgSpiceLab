"""
Circuit configuration DTOs (Data Transfer Objects).

All circuit and simulation related DTOs 
"""

# python libraries
from dataclasses import dataclass, field
from typing import Dict, List, Optional
from pathlib import Path
from enum import Enum

# 3rd party libraries

# own libraries

class TriggerTypeEnum(Enum):
    """Enum for the different trigger condition types."""

    # Basic threshold trigger condition
    threshold = "threshold"

    # Rising, falling or both crossing threshold trigger condition
    crossing = "crossing"

    # Sliding window steady state trigger condition
    sliding_window = "sliding_window"

@dataclass
class TriggerDto:
    """Contains the trigger condition given by the user."""

    type: TriggerTypeEnum | str  # kind of trigger, selects the TriggerCondition class (e.g. "threshold")
    condition: str  # condition text in the format of the chosen type (e.g. "v(out) > 1.5")

    def __post_init__(self) -> None:
        """
        Convert the trigger type to the enum, so the user can pass either a string or the enum member.

        :raises ValueError: If the trigger type is not one of the supported types
        """
        self.type = TriggerTypeEnum(self.type)  # accepts "threshold" (str) or enum

@dataclass
class ConfigInfoDto:
    """Contains circuit configuration information."""

    # These fields are the typically provided by the user
    config_parameters: Dict[str, str]
    config_libraries: Dict[str, str]  # e.g., {"Transistor1": "GA_org", "Transistor2": "GA_CHG"}
    voltage_sources: Dict[str, str]
    sim_time_step: str  # simulation time step with units
    sim_time: str  # simulation total time with units

    # These fields are optional for the user; they will be auto-filled
    circuit_name: Optional[str] = None  # name of the original schematic circuit file
    config_number: Optional[int] = None
    config_path: Optional[str] = None  # adapted schematic file path with adapter libraries for a configuration
    trigger_condition: Optional[TriggerDto] = None  # e.g., ["threshold", "v(out) > 3.3"]; None means run to sim_time
    
    sim_type: Optional[str] = "tran"  # simulation type: Currently only supports 'Transient'

@dataclass
class UserRequestDto:
    """Contains configuration information given by the user."""

    circuit_path: str = ""  # main schematic file path for a circuit topology
    library_map: dict[str, dict[str, str]] = field(default_factory=dict)  # A mapping of library names to its paths and sub-circuit definitions
    configurations: List[ConfigInfoDto] = field(default_factory=list)

    def resolve(self) -> List[ConfigInfoDto]:
        """Automatically fills in the missing fields for each ConfigInfoDto."""
        circuit_file = Path(self.circuit_path)
        circuit_name = circuit_file.stem  # e.g., "voltage_divider.cir" -> "voltage_divider"

        for idx, config in enumerate(self.configurations, start=1):
            # Only fill in if the user has not overridden manually
            if not config.circuit_name:
                config.circuit_name = circuit_name
            if config.config_number is None:
                config.config_number = idx
            if not config.config_path:
                config.config_path = str(circuit_file)

        return self.configurations
