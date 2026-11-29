# LTL Satisfiability Checker

Project for the Specification and Verification course.

Given an LTL formula, the program decides whether it is satisfiable. Spot
translates the formula into a Büchi automaton, and our own algorithms search
it for an accepting lasso. If one exists, the program prints an example word
(a prefix followed by a repeating loop). Otherwise, the formula is
unsatisfiable.

## Planned features
- Accepting cycle search with Tarjan's SCC algorithm and nested DFS
- Support for ordinary and generalized Büchi automata
- Shortest run lasso using breadth-first search
- Independent checking of example words
- Measurements of running time, states visited and example length