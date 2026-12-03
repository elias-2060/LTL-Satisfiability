import re

from automaton import Automaton, Edge


def parse_marks(text):
    """'0 1' -> frozenset({0, 1}); None or '' -> empty set."""
    return frozenset(int(x) for x in (text or "").split())


def parse_hoa(text):
    atoms, initial, num_sets = [], None, 0
    edges = {}
    in_body = False
    current, state_marks = None, frozenset()

    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line == "--BODY--":
            in_body = True
        elif line == "--END--":
            break
        elif not in_body:
            if line.startswith("Start:"):
                initial = int(line.split()[1])
            elif line.startswith("AP:"):
                atoms = re.findall(r'"([^"]*)"', line)
            elif line.startswith("Acceptance:"):
                num_sets = int(line.split()[1])
        elif line.startswith("State:"):
            m = re.match(r'State:\s*(\d+)\s*(?:"[^"]*")?\s*(?:\{([^}]*)\})?', line)
            current = int(m.group(1))
            state_marks = parse_marks(m.group(2))
            edges.setdefault(current, [])
        else:
            m = re.match(r'\[([^\]]*)\]\s*(\d+)\s*(?:\{([^}]*)\})?', line)
            if not m:
                raise ValueError(f"cannot read edge line: {line}")
            marks = parse_marks(m.group(3)) | state_marks  # state marks go on its edges
            edges[current].append(Edge(int(m.group(2)), m.group(1), marks))

    return Automaton(atoms, initial, num_sets, edges)


if __name__ == "__main__":
    import sys
    from translate import translate
    kind = sys.argv[2] if len(sys.argv) > 2 else "ba"
    aut = parse_hoa(translate(sys.argv[1], kind))
    print("atoms:", aut.atoms, " initial:", aut.initial, " accepting sets:", aut.num_sets)
    for state, out in aut.edges.items():
        for e in out:
            print(f"  {state} --[{e.label}]--> {e.target}   marks={set(e.marks)}")