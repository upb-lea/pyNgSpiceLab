# **TriggerHandler: Software Design Document**
 
## **TriggerHandler: Software Design Overview**
The TriggerHandler module enables the dynamic stopping of a simulation. It manages and defines trigger conditions, so that a simulation can be terminated as soon as a defined condition becomes true. The module provides several standard condition types: a signal or expression compared with a threshold, a signal or expression crossing a level, and a statistic of a signal or expression over a sliding time window. These types can be used to define the trigger condition for a particular circuit configuration.
 
Instead of a single signal, the user can write an expression that combines several signals, for example `v(out) - v(ref)`. The MathHandler module calculates the expression.
 
## Description of the TriggerHandler
 
The TriggerHandler module is a class that runs the trigger during a simulation. The class receives the simulation data from the ngspice_wrapper library, calculates the value of the expression with the MathHandler and passes this value to the selected trigger condition. When the condition is satisfied, the class stops the simulation.
 
Each type of trigger condition is its own class in the same module. All of these classes are derived from one common base class. Each derived class checks its own condition string and has its own evaluation method. The TriggerHandler uses this method to find out if the condition is satisfied.
 
The module also provides a method that selects the correct derived class for a given trigger type and creates the trigger condition from it. The initialization method of these trigger conditions contains the validation logic for checking the trigger condition parameters. This method for selecting trigger condition makes it possible to check explicitly whether the trigger condition parameters are valid when initialized.
 
## Trigger Condition Definitions Structure
 
All trigger conditions follow the same structure. The base class defines the common parts. Each type of trigger condition is a derived class from the base class. A new type of trigger condition is added by writing a new derived class from the base class and by registering it as a known trigger type in the TriggerHandler.
 
The base class does the following:
 
- It stores the condition string that the user gives.
- It checks the condition string. Each derived class implements this check for its own format.
- It gives the expression of the condition to a MathHandler. The MathHandler checks the expression and returns the list of required signals.
- It checks that every required signal exists in the circuit (see Signal Name Check below).
- It defines the evaluation function. Each derived class implements this function for its own condition. The function takes the final expression value and the simulation time of the latest simulation data. It returns true if the condition is satisfied and false if not.
 
If the condition string, the expression or a signal is not valid, the creation of the trigger condition fails with an error.
 
Three derived classes exist:
 
- **Threshold condition:** Triggers when an expression compares true against a fixed value.
  - **Format:** `<expression> <operator> <number>`, for example `v(out) > 1.5` or `v(out) - v(ref) > 0.5`.
  - **Operators:** greater than, less than, greater than or equal to, less than or equal to, equal to and not equal to.
  - **Evaluation:** The function compares the final expression value with the number using the operator.
- **Crossing condition:** Triggers when an expression crosses a level.
  - **Format:** `<expression> = <number> [rising|falling|cross]`, for example `v(out) - v(ref) = 1.5 rising`. If no direction is given, both directions count.
  - **Evaluation:** The function compares the current final expression value with the previous one. It returns true if the value passes the level in the selected direction between the two values. The first sample never triggers, because no previous value exists yet.
- **Sliding window condition:** Triggers when a statistic of an expression over a time window compares true against a fixed value.
  - **Format:** `<avg|range>(<expression>, <window_seconds>) <operator> <number>`, for example `avg(v(out) - v(ref), 1e-5) > 3.0`.
  - **Statistics:** The average is the time-weighted average of the final expression value in the window. The range is the highest value minus the lowest value in the window. The window length must be greater than 0.
  - **Evaluation:** The function adds the new value to the window and removes the values that are older than the window. It does not decide anything until a full window of simulation time has passed. After that, it compares the statistic with the number using the operator. This condition also needs the simulation time, which is part of the simulation data.
 
### Signal Name Check
 
The user writes each signal in the expression as `v(<node_name>)` for a node voltage or as `i(<component_name>)` for a component current. The signal name is not case-sensitive. The base class takes the list of required signals from the MathHandler and converts each signal into the name that ngspice uses. It then checks that this name is in the list of available circuit signals. The list is shared by all trigger conditions and is provided through SimulationHandler. The base class keeps the connection between the two names, so that the signal values can later be given to the MathHandler under the names of its signal list.
 
This list only contains the signals that the circuit description shows, so it is an estimate. Ngspice can provide other signals during the simulation. For this reason, the TriggerHandler checks the signals again when the first simulation data arrives (see below).
 
## TriggerHandler Structure
 
The TriggerHandler is the main class that handles a trigger condition during a simulation.
 
SimulationHandler creates a TriggerHandler for each simulation that has a trigger. It gives the TriggerHandler the prepared trigger condition and the ngspice_wrapper object. The TriggerHandler does not create or keep its own ngspice object. SimulationHandler also connects the data-receiving function of the TriggerHandler to the data callback of ngspice_wrapper. If a configuration has no trigger, no TriggerHandler is created and the callback is cleared.
 
The TriggerHandler works in the following way:
 
1. The ngspice_wrapper sends the latest simulation data to the TriggerHandler while the simulation runs.
2. When the first data arrives, the TriggerHandler checks that all required signals of the trigger are in the data. If a signal is not in the data, the TriggerHandler writes a warning to the log. The warning contains similar signal names and the list of all signals that ngspice provides. The trigger is then switched off, and the simulation runs for its full duration.
3. If all signals are in the data, the TriggerHandler takes the values of the required signals from the data and gives them to the MathHandler. The MathHandler returns the final expression value.
4. The TriggerHandler passes the final expression value and the simulation time to the evaluation function of the trigger condition.
5. If the condition is satisfied, the TriggerHandler writes a message to the log and requests the ngspice_wrapper to stop the simulation.
 
SimulationHandler stays responsible for the overall simulation process. It waits until the simulation ends, whether the trigger stopped it or the simulation time ended, and then continues with the next step.
 
The MathHandler is described in its own document.
 
## TriggerHandler SDD Diagram
 
![Program Flow](images/trigger_handler_sdd.png)
