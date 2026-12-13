"""hoa.py -- reads Spot's output (the HOA format) into an Automaton object.

PLACE IN THE PIPELINE
    translate.py  ->  HOA text  ->  **hoa.py**  ->  Automaton  ->  the searches

THE HOA FORMAT (what Spot prints for the formula `F p`)
    HOA: v1
    AP: 1 "p"                  the propositions; in labels "0" means the first one
    Start: 0                   the initial state
    Acceptance: 1 Inf(0)       one accepting set (number 0), to be met infinitely often
    --BODY--
    State: 0                   a state, followed by its transitions:
    [!0] 0                       "if p is false, go to state 0"
    [0] 1                        "if p is true,  go to state 1"
    State: 1 {0}               state 1 carries accepting mark 0 (state-based acceptance)
    [t] 1                        "always: stay in state 1"
    --END--
    For generalized automata the marks sit on the transitions instead: `[0] 0 {0}`.

WHAT TO SAY IN THE PRESENTATION
    "hoa.py reads the file line by line. Header lines give the propositions, the start
    state and the number of accepting sets. In the body, every `State:` line starts a
    new state and every `[label] target {marks}` line adds a transition to it. We copy
    state marks onto the outgoing transitions, so afterwards all marks are on
    transitions and the searches only need to handle one case."
"""
import re   # regular expressions: patterns for cutting the pieces out of a line of text

from automaton import Automaton, Edge


def parse_marks(text):
    """'0 1' -> frozenset({0, 1}); None or '' -> empty set."""
    # text is whatever stood between { and }, or None when the line had no marks.
    # (text or "") turns None into "". split() cuts on spaces: "0 1" -> ["0", "1"].
    return frozenset(int(x) for x in (text or "").split())


def parse_hoa(text):
    """Turn the complete HOA text into an Automaton."""
    atoms, initial, num_sets = [], None, 0   # header information, filled in below
    edges = {}                               # state number -> list of Edge objects
    in_body = False                          # False while we read the header, True after --BODY--
    current, state_marks = None, frozenset() # the state we are reading now, and its own marks

    for line in text.splitlines():           # go through the text one line at a time
        line = line.strip()                  # remove spaces and line breaks at both ends
        if not line:
            continue                         # skip empty lines
        if line == "--BODY--":
            in_body = True                   # from now on the lines describe states
        elif line == "--END--":
            break                            # end of the automaton
        elif not in_body:
            # ----- header lines -----
            if line.startswith("Start:"):
                initial = int(line.split()[1])            # "Start: 0" -> 0
            elif line.startswith("AP:"):
                atoms = re.findall(r'"([^"]*)"', line)    # 'AP: 2 "p" "q"' -> ["p", "q"]
            elif line.startswith("Acceptance:"):
                num_sets = int(line.split()[1])           # "Acceptance: 2 Inf(0)&Inf(1)" -> 2
        elif line.startswith("State:"):
            # ----- a new state -----
            # Pattern: "State:", then the number (group 1), then an optional name in quotes,
            # then optional marks in braces (group 2).    Example: State: 1 {0}
            m = re.match(r'State:\s*(\d+)\s*(?:"[^"]*")?\s*(?:\{([^}]*)\})?', line)
            current = int(m.group(1))                 # the state number
            state_marks = parse_marks(m.group(2))     # marks of the state itself (may be empty)
            edges.setdefault(current, [])             # make sure the state has a (possibly empty) list
        else:
            # ----- a transition of the current state -----
            # Pattern: [label] (group 1), then the target state (group 2), then optional
            # marks in braces (group 3).    Example: [0&1] 0 {0 1}
            m = re.match(r'\[([^\]]*)\]\s*(\d+)\s*(?:\{([^}]*)\})?', line)
            if not m:
                raise ValueError(f"cannot read edge line: {line}")
            # Marks of the transition = its own marks + the marks of the state it leaves.
            # (| is the union of two sets.) This makes both automaton types look the same.
            marks = parse_marks(m.group(3)) | state_marks  # state marks go on its edges
            edges[current].append(Edge(int(m.group(2)), m.group(1), marks))

    return Automaton(atoms, initial, num_sets, edges)


# Only runs when the file is started directly: prints the automaton in a readable form.
if __name__ == "__main__":
    import sys
    from translate import translate
    kind = sys.argv[2] if len(sys.argv) > 2 else "ba"
    aut = parse_hoa(translate(sys.argv[1], kind))
    print("atoms:", aut.atoms, " initial:", aut.initial, " accepting sets:", aut.num_sets)
    for state, out in aut.edges.items():
        for e in out:
            print(f"  {state} --[{e.label}]--> {e.target}   marks={set(e.marks)}")