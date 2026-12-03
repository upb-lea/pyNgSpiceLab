# **SessionHandler: Software Design Document**

## **SessionHandler: Software Design Overview**

The main control program of `pyNgSpiceLab` controls the simulation workflow. The user selects among different requests, such as starting the workflow, requesting circuit information, or requesting simulation results data. This program handles all required administrative tasks and therefore communicates and coordinates with other modules to execute the requests.

## Description of the main control program

The main control program is realized as a class. According to the user's request selection, the program proceeds and performs the necessary communications with other modules. The user provides the request and the input data required for that request. APIs available as methods in the `SessionHandler` class fulfill these requests. This class contains sub-sections based on the roles they play in the program. The sub-sections are `ProgramWorkflow`, `CircuitMethods`, `SimulationMethods`, and `ResultMethods`. These sub-sections act as interfaces for handling user requests and communicate further with the corresponding Handler module to implement them.

## User Input Requirements

The user selects one of the following requests:

- **Start Workflow Request**
- **Circuit Information Request**
- **Access Results Request**

<!-- Additional request types may be added in future development. -->
Each request type has its own set of required inputs, as described below.

For a **Start Workflow Request**, the user provides the path to the circuit schematic file, the libraries to use, and the configuration details, including the parameters to modify and their corresponding values.

For a **Circuit Information Request**, the user provides the path to the circuit schematic file and specifies the type of information required, such as configurable parameters, passive components, active components, power sources, or other circuit-related information. If required, the user can also request modifications to the circuit configuration.

For an **Access Results Request**, the user provides the configuration number and specifies the signals or other result information to access, such as a particular signal by name. Results can be accessed only after the corresponding simulation completes successfully.

These user requirements trigger different sub-sections of `SessionHandler`.

The following table summarizes the user input requirements:

| Request Type                    | Required Input                      | Description                                                                                 |
|---------------------------------|-------------------------------------|---------------------------------------------------------------------------------------------|
| **Start Workflow Request**      | Circuit schematic file path         | Path to the circuit schematic file to simulate.                                             |
|                                 | Libraries                           | Libraries or device models used for the simulation.                                         |
|                                 | Configuration details               | Parameters to modify and their corresponding values.                                        | 
| **Circuit Information Request** | Circuit schematic file path         | Path to the circuit schematic file from which information is retrieved.                      | 
|                                 | Information requested               | Circuit information, such as configurable parameters or component types.                    |
|                                 | Configuration changes *(optional)*  | Requested changes to the circuit configuration, if required.                                | 
| **Access Results Request**      | Configuration number                | Identifies the simulation configuration whose results are accessed.                        | 
|                                 | Signal information                  | Specifies the signal(s) or other result information to retrieve, such as a signal name.     |

## Sub-sections of the main control program

### **ProgramWorkflow**
#### Overview
This sub-section is triggered when the user requests to start the workflow of the main control program. The user then provides the corresponding inputs.

#### Responsibilities
- Coordinating with other sub-sections in `SessionHandler`.
- Simulating circuits and their configurations.
- Keeping track of circuit metadata, such as configuration numbers and result statuses.
- Managing the processing of multiple simulations when requested (serial processing or parallel processing).
<!-- Parallel processing needs to be investigated in detail. -->

### Flow of the Program

The program flow begins by receiving the required inputs from the user and passing them to the **CircuitMethods** sub-section. `CircuitMethods` coordinates circuit-related operations by communicating with the **CircuitHandler** module. `CircuitHandler` performs the required **verification, validation, and initialization** of the circuit.

If an error occurs during initialization, the error is returned to `CircuitMethods`, which notifies the user and/or logs the error. If initialization succeeds, the program proceeds with setting up the simulations.

Simulation-related data, such as **simulation type, simulation time, time step, dynamic stopping conditions**, and other relevant parameters, is passed to the **SimulationMethods** sub-section for each circuit configuration. **SimulationMethods** coordinates the simulation process by communicating with **SimulationHandler**, which performs the actual simulation operations.

The program processes the simulations **serially**, coordinating with **SimulationMethods** for each circuit configuration. If an error occurs during a simulation, the error is logged and, where applicable, reported to the user. The affected configuration is skipped, and the program proceeds with the next configuration.
This process continues until all circuit configurations are processed. Once all simulations finish, the user is notified of the overall simulation status.

Finally, the program communicates with the **ResultMethods** sub-section to request access to the simulation results. **ResultMethods** coordinates with **ResultHandler**, which performs the actual result retrieval and processing required to provide the simulation results summary.

The following diagram summarizes the flow of the program:

![Program Flow](images/program_workflow.png)

### **CircuitMethods**
#### Overview
This sub-section is triggered when the user requests information about the circuit and its configurations. The user then provides the corresponding inputs.

#### Responsibilities
- Coordinating with the `CircuitHandler` module in `pyNgSpiceLab`.
- Getting information about the circuit and its configuration.
- Managing other circuit-related user requests, if any.

### **SimulationMethods**
#### Overview
This sub-section is triggered when the user requests information about the simulation and its progress. The user then provides the corresponding inputs.

#### Responsibilities
- Coordinating with the `SimulationHandler` module in `pyNgSpiceLab`.
- Getting information about the simulation and its progress.
- Managing other simulation-related user requests, if any.

### **ResultMethods**
#### Overview
This sub-section is triggered when the user requests information about the results. The user then provides the corresponding inputs.

#### Responsibilities
- Coordinating with the `ResultHandler` module in `pyNgSpiceLab`.
- Getting information about the results.
- Managing other result-related user requests, if any.

## SessionHandler SDD Diagram
The following diagram provides the software design document in the form of a diagram.

![SessionHandler](images/session_handler_sdd.png)