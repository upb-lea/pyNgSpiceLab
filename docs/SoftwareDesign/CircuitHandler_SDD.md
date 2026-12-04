# **CircuitHandler: Software Design Document**

## **CircuitHandler: Software Design Overview**
The CircuitHandler module manages the verification, validation, initialization of the circuit configurations and its parameters. It prepares the circuit schematic by modifying of the user-provided schematic. It provides methods for exchanging information about a circuit configuration with other modules. It takes care of other circuit related functions like review of the circuit information and meta data, detect changeable parameters in a schematic, read net names, etc.

## Description of the CircuitHandler
The CircuitHandler module is realized in the form a class. The CircuitHandler module receives the circuit schematic path and the configurations of the circuit from the user request via SessionHandler. It acts like the central point of validation of user inputs before they enter a software program. This approach ensure that the inputs are checked for invalid or inconsistent inputs at the entry and other modules in the program do not need to check the parameters again. 
After validation, it initializes the circuit configuration and performs necessary schematic modifications, including the sub-circuit definitions from external libraries. It provides an interface for communicating information about the circuits and its configurations to other modules in the pyNgSpiceLab.

## Circuit Information Storage

Circuit-related information and configuration details are stored in a Data Transfer Object (DTO). This provides a structured way of organizing and exchanging information between different modules of pyNgSpiceLab.

The stored information includes:
- A unique identifier for each circuit configuration, which can also be used to associate simulation results with the corresponding configuration.
- Component names and their corresponding configured values, including units.
- File paths to the original and adapted circuit schematics.
- References to the libraries used by the circuit.
- Simulation settings, including the simulation type, time step, and total simulation duration.
- Settings for dynamic simulation stopping, including the associated trigger type and its conditions.

{The information stored in the DTO may be extended or modified as the software evolves.}

## Circuit Initialization

The circuit initialization is triggered by the SessionHandler when the user requests the execution of the WorkflowProgram. It involves the following steps:

1. **Schematic Verification:** Verify the existence and validity of the user-provided circuit schematic file. A snapshot of the original schematic is created to preserve the user-provided file.
2. **Parameter Validation:** Check whether the configured component and voltage source names exist in the schematic. Validate the parameter values for correct numerical format and ensure that passive component values are strictly positive. Voltage source definitions are also checked for valid naming.
3. **Trigger Condition Validation:** The validation logic for trigger conditions is implemented within the TriggerHandler module. However, this validation is initiated during circuit initialization through the SimulationHandler, as coordinated by the CircuitHandler. This ensures that trigger conditions are validated before the simulation begins.
4. **Schematic Adaptation:** Create a separate schematic file for each configuration. This involves removing obsolete transistor library references, integrating the required libraries and adapter subcircuits, and applying the configured component values, voltage sources, and transistor models. It then constructs and adds a simulation command based on the specified simulation type, time step, and total simulation time. Additional simulation instructions required for saving currents are also included.
5. **Storage and Information Update:** Store each adapted schematic on disk and update the corresponding configuration information with its file path. Successfully adapted configurations are registered for subsequent access by other modules.

Any errors encountered during initialization are logged or raised to notify the user.

## Circuit Interfaces

The CircuitHandler provides interfaces for accessing, reading, and modifying circuit information and configurations. These interfaces allow other modules to interact with circuit data without requiring direct access to the internal implementation of the CircuitHandler.

### Circuit Information Access

Circuit configuration information is maintained in a structured data object. This interface provides access to the information associated with an initialized circuit configuration using the unique identifier of a configuration. The information includes the configuration parameters, component values, library assignments, and the path to the corresponding adapted schematic. SimulationHandler module can use this interface to retrieve the information required for their respective configuration information. This ensures that circuit-related information is maintained centrally and that different modules work with consistent configuration data. If the requested configuration exists, its associated information is returned to the requesting module. Otherwise, no configuration information is returned.

### Circuit Reader

The Circuit Reader is responsible for extracting information from a given circuit schematic. Its purpose is to interpret the schematic and provide structured information about the circuit.

The information to be extracted includes:
- **Component identification:** Identify the components declared in the schematic, including their reference names and types.
- **Terminal connections:** Extract the terminals of each component and the corresponding connected net names.
- **Component values:** Retrieve the values or model assignments associated with the components.
- **Library references:** Identify the external libraries and subcircuit definitions referenced by the schematic.

The extracted information can be used to provide an overview of the circuit, identify configurable components, and support the validation of user-provided parameters.

### Circuit Modifier

The Circuit Modifier is responsible for adapting the circuit schematic according to the requested configuration. It applies the user-defined changes while preserving the original schematic.

The modification process includes:

- **Component value modification:** Update the values of passive components, such as resistors, capacitors, and inductors, according to the requested configuration.
- **Voltage source modification:** Update voltage source definitions, including DC values and time-dependent waveforms.
- **Transistor model adaptation:** Assign the required transistor models to the corresponding components.
- **Library integration:** Include the required external libraries and generate adapter subcircuit definitions where necessary.
- **Schematic preparation:** Include additional simulation instructions required for the simulation process.

Each configuration is adapted separately, resulting in an individual schematic file. The adapted schematic is stored on disk and its location is associated with the corresponding configuration information.

This approach ensures that multiple configurations can be prepared independently without modifying the original user-provided schematic.

## CircuitHandler SDD Diagram

![Program Flow](images/circuit_handler_sdd.png)
