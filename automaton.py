"""automaton.py -- how our program stores a Büchi automaton in memory.

PLACE IN THE PIPELINE
    translate.py (Spot)  ->  hoa.py (reads the text)  ->  automaton.py (the data)  ->  the searches

BACKGROUND
    A Büchi automaton is a directed graph. The states are the nodes and the
    transitions are the edges. Every transition has a label: the condition that
    the current letter of the word must satisfy. A run is accepting if it goes
    through accepting transitions infinitely often. The automaton accepts exactly
    the infinite words that satisfy the LTL formula.

WHAT TO SAY IN THE PRESENTATION
    "Ordinary and generalized Büchi automata are stored in the same way: every
    transition is an Edge with a set of accepting marks. That is why the three
    search algorithms can work on both kinds with the same code."
"""
from dataclasses import dataclass   # a decorator that writes __init__, __repr__ and __eq__ for us


@dataclass
class Edge:
    """One transition  source --[label]--> target.  The source is not stored here:
    it is the dictionary key under which this Edge is kept (see Automaton.edges)."""
    target: int         # number of the state this transition leads to
    label: str          # condition on the letter, in Spot's notation:
                        #   "t"    = always true (any letter is allowed)
                        #   "0"    = the first proposition is true
                        #   "!1"   = the second proposition is false
                        #   "0&!1" = first true AND second false  (| means "or")
    marks: frozenset    # accepting sets this transition belongs to, e.g. frozenset({0, 1}).
                        # An empty set means "not accepting". A frozenset is a set that
                        # cannot be modified, which is what we want for a fixed automaton.


@dataclass
class Automaton:
    """The whole automaton: a graph plus the information needed to read its labels."""
    atoms: list         # names of the propositions, e.g. ["p", "q"]. In a label, "0" refers to
                        # atoms[0] and "1" to atoms[1].
    initial: int        # number of the start state
    num_sets: int       # number of accepting sets: 1 = ordinary Büchi, 2 or more = generalized.
                        # A run is accepting if it meets EVERY set infinitely often.
    edges: dict         # state number -> list of the Edge objects that leave this state