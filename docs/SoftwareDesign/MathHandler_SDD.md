# **MathHandler: Software Design Document**
 
## **MathHandler: Software Design Overview**
The MathHandler module enables trigger conditions that use a calculation on signals instead of a single signal. The user writes a mathematical expression, for example `abs(v(out) - v(in)) / 2`. The module checks the expression once, tells the caller which circuit signals it needs, and calculates the result when the caller provides the signal values. The result is one final value, which the other modules can use for further computation. For eg. TriggerHandler uses in its trigger condition evaluation.
 
## Description of the MathHandler
 
The MathHandler module is a class that holds one expression. It works with the expression text and the signal values that it receives. This keeps the module independent, so other modules like ResultHandler can also use this feature of signal combination.
 
The module works in two steps:
 
- **Preparation:** The initialization of the MathHandler is done using an expression text. The module reads the expression, checks that it is valid and stores it. It also collects all fundamental signals that the expression uses. If the expression is not valid, the creation fails with an error.
- **Calculation:** This is done for every new set of simulation data. The module uses the stored expression and the supplied signal values to calculate the result.
 
The expression is checked only once, so the calculation during the simulation stays light. Only a fixed set of elements is accepted in the expression, so the every valid expression has a clear meaning.
 
## Expression Definition Structure
 
An expression is built from the following elements:
 
- **Numbers:** Integers and decimals, for example `2` or `0.5`.
- **Signals:** Written as `v(<node_name>)` for a node voltage or as `i(<component_name>)` for a component current, for example `v(out)`.
- **Operators:** Add, subtract, multiply, divide and power (`+`, `-`, `*`, `/`, `**`). A plus or minus sign in front of a value is also allowed.
- **Functions:** `sqrt(...)` and `abs(...)`. Each function takes exactly one argument.
- **Brackets:** These group parts of the expression.
 
Functions and brackets can contain further expressions, so a combination of combinations is possible, for example `sqrt(abs(v(a) - v(b))) + (i(L1) * 2)`.
 
Any other element causes an error when the expression is created.
 
### How an Expression Is Evaluated
 
The module uses the Python `ast` library to read the expression. The expression is handled in three steps:
 
1. **Reading:** The `ast` library converts the expression text into a tree of nodes. Each node is one part of the expression: a number, a signal, an operator or a function. An operator or function has the parts it works on as child nodes below it. Brackets are not nodes. They only decide how the tree is shaped.
2. **Checking:** The module goes through the tree once. Every node must be an allowed element, otherwise an error is raised. Every signal that is found is added to the signal list. The checked tree is then stored.
3. **Calculating:** For every new set of signal values, the module starts at the top node of the stored tree. Each node first gets the values of its child nodes and then applies its own operation. A number node gives its number. A signal node gives the value supplied by the caller. The calculation therefore runs from the bottom of the tree to the top, and the value of the top node is the result.
 
Example: `abs(v(a) - v(b)) / 2` with the values `v(a) = 1.0` and `v(b) = 3.0`.
 
The `ast` library builds this tree:
 
```
              / (divide)
             / \
          abs   2
           |
           - (subtract)
          / \
       v(a)  v(b)
```
 
The nodes are calculated from the bottom to the top:
 
| Step |    Node    |       Calculation       | Value |
|------|------------|-------------------------|-------|
| 1    | `v(a)`     | Value from the caller   | 1.0   |
| 2    | `v(b)`     | Value from the caller   | 3.0   |
| 3    | subtract   | 1.0 - 3.0               | -2.0  |
| 4    | `abs`      | abs(-2.0)               | 2.0   |
| 5    | `2`        | Number                  | 2.0   |
| 6    | divide     | 2.0 / 2.0               | 1.0   |
 
The value of the top node, `1.0`, is the result that goes back to the caller.
 

### Signal Names
 
Every `v(...)` or `i(...)` in the expression is stored as a signal name in the form `v(<name>)` or `i(<name>)`, without extra spaces. A signal that appears several times is stored once. The module provides a method to extract the required signal names. With this method the caller can recieve this list of signals and use it as compilation of the signal expression. One example usage could be that the TriggerHandler checks these signal names against the available signals during simulation to validate the fundamental signal names. This list is also helpful for TriggerHandler to communicate with ngspice and get signal values.
 
## MathHandler Structure
 
The MathHandler can be used by any caller that needs to calculate an expression from signal values. The caller creates one MathHandler for each expression. The MathHandler receives the expression text and signal values and returns signal names and a result. The signal values can come from any source.
 
The MathHandler works in the following way:
 
1. The caller gives the expression text to the MathHandler. The MathHandler checks and stores the expression.
2. The caller asks for the list of required signals and uses it to know which values it has to collect.
3. Whenever new signal values are available, the caller gives the values of the required signals to the MathHandler.
4. The MathHandler checks that all values are present, calculates the expression and returns the result.
5. The caller uses the result for its own purpose.
 
### Example: Use in the TriggerHandler
 
The TriggerHandler is the caller. It creates a MathHandler for each trigger condition that uses an expression. It takes the values of the required signals from the simulation data sent by the ngspice_wrapper and passes them to the MathHandler. It then uses the result to evaluate the trigger condition and stops the simulation when the condition is satisfied.
 
## MathHandler SDD Diagram
 
![Program Flow](images/math_handler_sdd.png)
