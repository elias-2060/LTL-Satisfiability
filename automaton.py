from dataclasses import dataclass


@dataclass
class Edge:
    target: int
    label: str          # Spot's label, e.g. "0&!1", "t"
    marks: frozenset    # accepting sets this edge belongs to


@dataclass
class Automaton:
    atoms: list         # e.g. ["p", "q"]
    initial: int
    num_sets: int       # number of accepting sets
    edges: dict         # state -> list of Edge