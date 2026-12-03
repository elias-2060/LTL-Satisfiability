"""Random automata: Tarjan, nested DFS and a simple third check must agree."""
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from automaton import Automaton, Edge
from ndfs import find_accepting_state, lasso_from_state
from tarjan import find_accepting_scc
from witness import shortest_path


def random_automaton(rng):
    n = rng.randint(1, 7)
    accepting = [rng.random() < 0.3 for _ in range(n)]
    edges = {}
    for s in range(n):
        marks = frozenset({0}) if accepting[s] else frozenset()    # state-based acceptance
        edges[s] = [Edge(rng.randrange(n), "t", marks) for _ in range(rng.randint(0, 3))]
    return Automaton(["p"], 0, 1, edges), accepting


def simple_check(aut, accepting):
    """Satisfiable iff some reachable accepting state lies on a cycle."""
    for s in range(len(accepting)):
        if accepting[s] and shortest_path(aut, 0, {s}) is not None \
                and shortest_path(aut, s, {s}, nonempty=True) is not None:
            return True
    return False


rng = random.Random(1)
for i in range(5000):
    aut, accepting = random_automaton(rng)
    a = find_accepting_scc(aut)[0] is not None
    s = find_accepting_state(aut)[0]
    b = s is not None
    c = simple_check(aut, accepting)
    assert a == b == c, f"disagreement on automaton {i}: {aut} tarjan={a} ndfs={b} simple={c}"
    if b:
        assert accepting[s]
        prefix, loop = lasso_from_state(aut, s)
        assert loop and loop[0][0] == s and loop[-1][1].target == s
print("5000 random automata: all three methods agree")