# **ResultHandler: Software Design Document**

## **ResultHandler: Software Design Overview**
The ResultHandler module provides the result data requested by the user. It reads the result files that the simulator stored on the local storage and returns the requested signals in the data format of the `pySignalScope` library. The result files are read with the third-party library `spicelib`.

## **Position within the Architecture**
The ResultHandler is created and owned by the `SessionHandler`. The user and other modules of pyNgSpiceLab request results from the `SessionHandler`, which forwards the request to the ResultHandler.

The ResultHandler communicates with:
- **SessionHandler:** provides the storage location of the result files and the type of simulator that created them when the ResultHandler is set up. It also forwards the requests for results.
- **Local storage:** the result files of the simulated circuit configurations are read from here.
- **`spicelib`:** opens the result files and provides the time axis and the signal data.
- **`pySignalScope`:** provides the data format in which the signals are returned.
- **Math module:** calculates combinations of basic signals if the requester asks for them.

## **Description of the ResultHandler**
The ResultHandler is realized as a class. It is set up with the storage location of the result files and the type of simulator that created them. If the storage location does not exist, the setup is aborted with an error message.

Every simulated configuration of a circuit has its own result file.

## **Accessing the results**
Results are accessed in three steps:

1. **Select a simulation result:** The requester names the circuit and the configuration of interest. The ResultHandler opens the matching result file and returns an identifier for this simulation result. This identifier is used in all following requests. If no matching result file exists, an error is reported.
2. **Find the available signals:** For a selected simulation result, the ResultHandler lists all available signals, for example voltages and currents of the circuit. The time axis belongs to every signal and is therefore contained in each returned signal.
3. **Request signals:** The requester asks for one signal or several signals at once, each defined by the simulation result and the signal name. The ResultHandler returns them in the order of the request. If the requested simulation result was not selected before, an error is reported.

If the requester asks for a combination of basic signals, the ResultHandler uses the math module. The math module breaks the combination down into the basic signals, which the ResultHandler provides as described above, and calculates the combined signal from them. The combined signal is returned in the same way as a basic signal.

Each returned signal contains the time axis and the signal values. It is labeled with the signal name and the simulation result it belongs to. The unit is derived from the signal name.

## **Providing Data for pySignalScope and Visualization**
The signals are returned directly in the data format of `pySignalScope`, so they are immediately available to the requester in memory.

The visualization is done by the requester with the functions of `pySignalScope`. If a graphic is to be stored, the requester also does this using `pySignalScope`.

## **ResultHandler SDD Diagram**
The request path is **User → SessionHandler → ResultHandler**. The diagram also shows the connections to `spicelib`, `pySignalScope`, the math module and the local storage.

![Program Flow](images/result_handler_sdd.png)