# **SimulationHandler: Software Design Document**

## **SimulationHandler: Software Design Overview**
The SimulationHandler is responsible for the execution of the simulation tasks for the circuits and its configurations. It manages the communication with the ngspice_wrapper library. It retrieves the required circuit configuration information from CircuitHandler, loads the corresponding adapted schematic into ngspice, and executes the simulation according to the specified simulation parameters. The module also manages the storage of simulation results and coordinates with TriggerHandler for trigger-related operations when dynamic stopping is enabled.

## Description of the SimulationHandler
The SimulationHandler module is implemented as a class. It maintains references to CircuitHandler and the ngspice_wrapper interface, which are used to retrieve circuit information and communicate with ngspice, respectively.

The simulation process is triggered by SessionHandler, which provides the identifier of the circuit configuration for which a simulation is requested. Using this identifier, SimulationHandler requests the corresponding configuration information from CircuitHandler. This information contains the adapted schematic path, simulation settings, and other configuration details required for the simulation.

Before simulation execution, SimulationHandler also coordinates the preparation of trigger conditions when dynamic stopping is enabled. The actual trigger condition creation and validation logic is implemented within TriggerHandler. Once the required information and trigger conditions are prepared, SimulationHandler loads the adapted schematic into ngspice, configures the simulation environment, and manages the execution process.

After the simulation is completed, the generated results are stored in the local results directory.

## Program Workflow

1. Retrieve Circuit Information
SimulationHandler receives a request from SessionHandler to execute a simulation for a particular circuit configuration. The configuration identifier is used to request the corresponding configuration information from CircuitHandler. CircuitHandler returns the information associated with the requested configuration. If the requested configuration does not exist, the simulation process is skipped and the corresponding error is logged.

2. Configure and Load the Circuit
Before loading the schematic, SimulationHandler configures the ngspice environment to use PSpice-compatible behaviour to handle library and file path conventions.nThe adapted circuit schematic is then loaded into ngspice through the ngspice_wrapper interface. Since circuit adaptation is already performed by CircuitHandler, the schematic contains the component values, voltage source definitions, and transistor models specified for the respective configuration.

3. Configure Trigger Monitoring
Before starting the simulation, SimulationHandler checks whether a trigger condition has been prepared for the requested configuration. If a prepared trigger condition exists, SimulationHandler creates a TriggerHandler instance and provides it with the prepared condition and the ngspice interface. The TriggerHandler is then connected to the ngspice simulation data callback. This allows it to receive simulation data while the simulation is running and evaluate the specified trigger condition.
If no trigger condition is associated with the configuration, trigger monitoring is disabled.

4. Simulation Execution
SimulationHandler manages the execution of the simulation through the ngspice_wrapper interface. The simulation is executed using ngspice's background simulation functionality. This allows the simulation to run independently of the main Python execution flow. SimulationHandler coordinates the execution and waits for the simulation process to finish before proceeding with the subsequent operations.
When dynamic stopping is enabled, TriggerHandler monitors the incoming simulation data and evaluates the specified condition. Once the condition is satisfied, the simulation can be stopped. Otherwise, the simulation proceeds according to its specified simulation duration.

5. Storage of Simulation Results
After the simulation is completed, SimulationHandler stores the generated results in a raw data file.
A dedicated results directory is maintained in the local file system. The circuit name and configuration identifier are used to generate the result filename, allowing the results to be associated with the corresponding circuit configuration.
The generated raw files contain the simulation data produced by ngspice and are made available for further processing by other modules of pyNgSpiceLab. They serve as input for subsequent processing and analysis by ResultHandler.
The current naming convention is:

`circuit_name-configuration_config_number.raw`

### Trigger Preparation and Validation
Trigger preparation is a public operation of SimulationHandler. It is called during circuit initialization, before any simulation is started, and is not part of the simulation workflow itself. It receives the configuration identifier and the optional user-provided trigger definition (trigger type and condition string).
If no trigger definition is given, the operation ends immediately and nothing is stored, so the simulation for that configuration runs for its full duration. Otherwise, SimulationHandler passes the definition to TriggerHandler, which selects the matching trigger condition, creates it, and validates it, including checking that the specified signal exists in the circuit. It only stores the returned trigger condition under the configuration identifier, so it can be used when the simulation is started.
The operation exists so that invalid triggers are detected early, during initialization, and not while a simulation is about to run. An unknown trigger type, an invalid condition string, or an unknown signal causes an error that is passed on to the caller.

### Available Signal Management
SimulationHandler keeps a list of the signals that are available in the current circuit. This list is given to SimulationHandler by the module that initializes the circuit, and SimulationHandler passes it on to the trigger logic. When a trigger is prepared, the trigger logic checks that the chosen signal is in this list. This way, a trigger that refers to a signal that does not exist is rejected before the simulation starts.
The list is stored in one central place and is replaced whenever a new circuit is initialized.

**NOTE:** The list is only an estimate. It is built from the main node names and component names found in the netlist. The simulation may produce other signals that are not in the list, so a valid signal could be rejected if it is not on the list.

## SimulationHandler SDD Diagram

![Program Flow](images/simulation_handler_sdd.png)


