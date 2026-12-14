"""Random automata: Tarjan, nested DFS and a simple third check must agree.

WHAT THIS TESTS
    The two search algorithms, on 5000 random automata WITHOUT Spot. A third, very simple
    method (is some reachable accepting state on a cycle?) acts as the reference.
    If Tarjan, nested DFS and the simple check always give the same answer, then the
    searches are consistent with each other and with the definition.
"""
import os
import random
import sys

# Make the project files (one folder up) importable from inside tests/.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from automaton import Automaton, Edge
from ndfs import find_accepting_state, lasso_from_state
from tarjan import find_accepting_scc
from witness import shortest_path


def random_automaton(rng):
    n = rng.randint(1, 7)                                         # between 1 and 7 states
    accepting = [rng.random() < 0.3 for _ in range(n)]            # each state accepting with probability 30%
    edges = {}
    for s in range(n):
        marks = frozenset({0}) if accepting[s] else frozenset()    # state-based acceptance
        # 0 to 3 outgoing edges to random states. Label "t" = always true (letters do not matter here).
        edges[s] = [Edge(rng.randrange(n), "t", marks) for _ in range(rng.randint(0, 3))]
    return Automaton(["p"], 0, 1, edges), accepting               # one atom, initial state 0, one accepting set


def simple_check(aut, accepting):
    """Satisfiable iff some reachable accepting state lies on a cycle."""
    for s in range(len(accepting)):
        # s is reachable from the start AND there is a non-empty path from s back to s
        if accepting[s] and shortest_path(aut, 0, {s}) is not None \
                and shortest_path(aut, s, {s}, nonempty=True) is not None:
            return True
    return False


rng = random.Random(1)                    # fixed seed: the same 5000 automata every run
for i in range(5000):
    aut, accepting = random_automaton(rng)
    a = find_accepting_scc(aut)[0] is not None      # Tarjan says satisfiable
    s = find_accepting_state(aut)[0]
    b = s is not None                               # nested DFS says satisfiable
    c = simple_check(aut, accepting)                # the reference says satisfiable
    assert a == b == c, f"disagreement on automaton {i}: {aut} tarjan={a} ndfs={b} simple={c}"
    if b:
        assert accepting[s]                         # the state nested DFS returns really is accepting
        prefix, loop = lasso_from_state(aut, s)
        # The loop starts in s, ends with an edge back to s (it is a real cycle through s).
        assert loop and loop[0][0] == s and loop[-1][1].target == s
print("5000 random automata: all three methods agree")