# **ResultHandler: Software Design Document**

## **ResultHandler: Software Design Overview**
The ResultHandler module manages the simulation results related functionalities. It helps the user review, analyze, and visualize the results. The results are stored in local storage as a raw file. The ResultHandler uses the third-party library `spicelib` to read these raw files easily.

## **Description of the ResultHandler**
The ResultHandler module is realized as a class. This module contains APIs that the user or other modules in pyNgSpiceLab use. The methods fulfill requirements such as extracting a signal from a saved result given a time range and the signal name, plotting the results, and converting the plot format to the standards of the `pySignalScope` library.
The `ResultHandler` is implemented as a class that manages simulation results. The class maintains the information required to locate and access the result files associated with completed simulations. The `ResultHandler` provides a public interface for retrieving signal data and preparing data for visualization. The `ResultHandler` is initialized by the `SessionHandler` and made available to the modules that require access to simulation results.

## **Accessing the results**
The user accesses the results by calling the API method for reading the raw file. The `RawRead` class from the `spicelib` library helps read the raw files. The user provides the signal names and the time range to extract the part of interest.
The plot method takes the same input from the user and generates and saves a graphical image. If the user prefers to use the `pySignalScope` module, the program also provides a method to convert the required results to the `pySignalScope` format. If the user is interested in signal combinations, the ResultHandler module uses the `SignalAlgebra` support module, which helps decompose the combination into base signals that can be processed further.

## **Representation of Results**
The ResultHandler module maintains a DTO that represents the extracted signals. The DTO has the following structure:
- SimulationResultDto
  - time: a time array specifying the range of the required time signal (can be represented as a numpy array)
  - signals: a dictionary with strings as keys and arrays as values (or strings as values and arrays as keys, as written). Each string represents the name of the signal and each array represents the chunk of data for the specified time signal.

## **ResultHandler SDD Diagram**

![Program Flow](images/result_handler_sdd.png)
