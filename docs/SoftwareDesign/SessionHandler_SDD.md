# **SessionHandler: Software Design Document**

## **SessionHandler: Software Design Overview**

The session handler is the entry point of the program. The program consists of all modules. The session handler controls the workflow of the simulations. It handles all user requests, such as starting the workflow, requesting circuit information and requesting simulation results. It also handles all administrative tasks and coordinates the other modules to carry out each request.

The user can only interact with the session handler. The other modules offer no interface to the user, so the user cannot send requests to them directly. They receive their work only from the session handler.

<!-- Currently the code allows user to use ResultHandler to retrieve the results -->

## Description of the session handler

The session handler is realized as a class. The user chooses a request and provides the input data for it. The session handler offers one method for each request. Depending on the request, it communicates with the other modules and returns the outcome to the user.

The session handler is organized into four parts, according to the role each plays:

- Program workflow
- Circuit methods
- Simulation methods
- Result methods

Each part is an interface for a group of user requests. It passes the work on to the matching module (CircuitHandler, SimulationHandler or ResultHandler).

## User input requirements
 
The user selects one of the following requests:
 
- **Start Workflow Request**
- **Circuit Information Request**
- **Access Results Request**
 
<!-- Additional request types may be added in future development. -->
 
Each request type has its own required inputs.
 
For a **Start Workflow Request**, the user provides the path to the circuit schematic file, the libraries to use, and the configuration details. The configuration details are the parameters to change and their values.
 
For a **Circuit Information Request**, the user provides the path to the circuit schematic file and the type of information needed. Examples are configurable parameters, passive components, active components and power sources. This request only reads information. It never changes the schematic or the configuration.
 
For an **Access Results Request**, the user provides the analysis identifier, the configuration number, and the signals or other result information needed, for example a signal name. An analysis is one run of the workflow. The user receives its identifier when the workflow ends. Results are available only after the simulation of that configuration has finished successfully.
 
The following table summarizes the inputs:
 
| Request Type                    | Required Input                | Description                                                                 |
|---------------------------------|-------------------------------|-----------------------------------------------------------------------------|
| **Start Workflow Request**      | Circuit schematic file path   | Path to the circuit schematic file to simulate.                             |
|                                 | Libraries                     | Libraries or device models used for the simulation.                         |
|                                 | Configuration details         | Parameters to change and their values.                                      |
| **Circuit Information Request** | Circuit schematic file path   | Path to the circuit schematic file to read information from.                |
|                                 | Information requested         | Type of information, such as configurable parameters or component types.    |
| **Access Results Request**      | Analysis identifier           | Identifies the workflow run that produced the results.                      |
|                                 | Configuration number          | Identifies the configuration whose results are accessed.                    |
|                                 | Signal information            | Signals or other result information to retrieve, such as a signal name.     |
 
Each request starts a different part of the session handler.

## Detailed description of the session handler
Each user request has its own detailed description. All three follow the same structure: purpose, inputs, flow, output and errors. The flows of the three requests are independent of each other. The flow of one request does not apply to the others.
 
### Start Workflow Request
 
#### Purpose
The Start Workflow Request simulates a circuit with all configurations requested by the user. Each start creates a new analysis.
 
#### Inputs
The circuit schematic file path, the libraries and the configuration details (see the table above).
 
#### Flow
1. The session handler receives the inputs from the user and creates a new analysis. It passes the inputs to the circuit handler. The circuit handler verifies, validates and initializes the circuit.
2. If the initialization fails, the circuit handler returns the error to the session handler. The session handler logs the error and informs the user. The workflow stops.
3. If the initialization succeeds, the session handler handles the configurations one after the other.
4. For each configuration, the session handler gives the configuration number to the simulation handler.
5. The simulation handler uses this number to get the simulation data from the circuit handler. This data includes the circuit to simulate and settings such as simulation type, simulation time, time step and stopping conditions.
6. The simulation handler runs the simulation. When it finishes, it reports to the session handler.
7. The session handler then requests the simulation of the next configuration. This repeats until all configurations requested by the user are simulated.
8. If a simulation fails, the session handler logs the error and, where applicable, informs the user. It skips that configuration and continues with the next one.
9. When all configurations are processed, the session handler records the status of each configuration. It asks the result handler for a summary of the results.
 
#### Output
The session handler returns the analysis identifier, the overall simulation status and the results summary as the result of the request. The user does not receive a separate message. The answer comes after the work is done, when the workflow has ended.
 
#### Responsibilities
- Coordinates the circuit handler, the simulation handler and the result handler.
- Controls the order of the simulations.
- Records the metadata of the analysis (see "Access to results of several analyses").
- Manages several simulations when requested (serial or parallel processing).
<!-- Parallel processing needs to be investigated in detail. -->
 
### Circuit Information Request
 
#### Purpose
The Circuit Information Request gives the user information about a circuit, for example its configurable parameters and components. It only reads information. It is independent of the Start Workflow Request and the Access Results Request.
 
#### Inputs
The circuit schematic file path and the type of information needed.
 
#### Flow
1. The session handler receives the request and checks that all inputs are present and that the information type is known. If not, it informs the user.
2. The session handler passes the schematic path and the information type to the circuit handler.
3. The circuit handler reads the schematic and collects the requested information.
4. The circuit handler returns the information, or an error, to the session handler.
5. The session handler returns the information to the user. In case of an error, it logs the error and informs the user.
 
#### Output
The requested circuit information, returned as the result of the request.
 
#### Errors
- The schematic file does not exist or cannot be read.
- The requested information type is not known.
 
In both cases the session handler logs the error and informs the user. No data is changed.
 
### Access Results Request
 
#### Purpose
The Access Results Request gives the user the results of one configuration of one earlier analysis. It does not start a simulation. Several analyses can exist at the same time, so the request always names the analysis and the configuration.
 
#### Inputs
The analysis identifier, the configuration number and the signals or other result information needed.
 
#### Flow
1. The session handler receives the request and checks that all inputs are present.
2. The session handler looks up the analysis identifier in its records (see next section). If the analysis does not exist, it informs the user.
3. It looks up the configuration number inside this analysis. If the configuration does not exist, it informs the user.
4. It checks the status of this configuration. If the simulation did not finish successfully, it informs the user that no results are available.
5. It passes the request to the result handler, together with the location of the stored results of this configuration.
6. The result handler reads the requested signals or result information and returns it to the session handler. If a requested signal does not exist, the result handler returns an error.
7. The session handler returns the data to the user. In case of an error, it logs the error and informs the user.
 
#### Output
The requested signals or result information, returned as the result of the request.
 
#### Errors
- The analysis identifier is unknown.
- The configuration number is unknown in this analysis.
- The simulation of this configuration did not finish successfully.
- A requested signal does not exist.
 
In all cases the session handler logs the error and informs the user. No data is changed.
 
### Access to results of several analyses
 
The user can start the workflow several times, for example with different schematics. Each start creates a new analysis. The session handler keeps a record for every analysis:
 
- A unique analysis identifier, given to the user when the workflow ends
- The circuit schematic used
- The configuration numbers of this analysis
- The status of each configuration (successful, failed, skipped)
- The location of the stored results of each configuration
 
Configuration numbers are unique only inside one analysis. Therefore, the user always gives the analysis identifier together with the configuration number. The session handler uses the identifier to find the analysis, and then the configuration number to find the configuration inside it. The record gives the location of the stored results, and the session handler passes this location to the result handler. In this way, the results of different analyses never mix, and the user can access any configuration of any earlier analysis in any order and at any time during the session.


### Circuit methods
 
#### Overview
The circuit methods start when the user sends a Circuit Information Request and provides the inputs for it.
 
#### Flow
1. The session handler passes the schematic path and the requested information type to the circuit handler.
2. The circuit handler reads the schematic and collects the information.
3. The circuit handler returns the information, or an error, to the session handler.
4. The session handler returns the information to the user. In case of an error, it logs the error and informs the user.
 
#### Responsibilities
- Accepts and checks the user request for circuit information.
- Forwards the request to the circuit handler and returns the answer to the user.
 
### Simulation methods
 
#### Overview
The simulation methods are used by the session handler to control the simulations. They are not a separate request of the user.
 
#### Responsibilities
- Gives the configuration number to the simulation handler.
- Receives the end of each simulation and its status.
- Provides information about the simulation progress.
 
### Result methods
 
#### Overview
The result methods start when the user sends an Access Results Request and provides the inputs for it.
 
#### Flow
1. The session handler checks the analysis identifier and the configuration number against its records (see next section).
2. It checks that the simulation of this configuration finished successfully. If not, it informs the user.
3. It passes the request to the result handler, together with the location of the stored results.
4. The result handler reads the requested signals or result information and returns it to the session handler.
5. The session handler returns the data to the user.
 
#### Responsibilities
- Accepts and checks the user request for results.
- Finds the correct stored results for the request.
- Forwards the request to the result handler and returns the answer to the user.

### Access to results of several analyses
 
The user can start the workflow several times, for example with different schematics. Each start creates a new analysis. The session handler keeps a record for every analysis:
 
- A unique analysis identifier, given to the user when the workflow ends
- The circuit schematic used
- The configuration numbers of this analysis
- The status of each configuration (successful, failed, skipped)
- The location of the stored results of each configuration
 
Configuration numbers are unique only inside one analysis. Therefore, the user always gives the analysis identifier together with the configuration number. The session handler uses both to find the right record and the right stored results. In this way, results of different analyses never mix, and the user can access any configuration of any earlier analysis at any time during the session.

## Responsibilities of submodules
 
This section describes what the other modules do. The session handler only coordinates them.
 
### Circuit handler
- Verifies, validates and initializes the circuit.
- Provides circuit information and the data needed for each simulation.
 
### Simulation handler
- Simulates the circuit of a given configuration.
- Reports the end and the status of the simulation to the session handler.
 
### Result handler
- Reads and processes the stored simulation results.
- Provides the results and the results summary.

## Session handler SDD diagram
The following diagram shows the software design in the form of a diagram.

![SessionHandler](images/session_handler_sdd.png)