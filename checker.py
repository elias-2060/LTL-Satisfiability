"""Independent checker: does the word u v^omega satisfy a formula?

PLACE IN THE PIPELINE
    word (u, v)  +  formula tree (parser.py)  ->  **checker.py**  ->  True / False

It does not use Spot or any automaton, so it can catch mistakes in the search.
A word is a prefix u and a loop v: lists of letters, a letter being the set of
propositions that are true at that position.

WHAT TO SAY IN THE PRESENTATION
    "This is our safety net. The word is lasso-shaped, so it has only finitely many
    distinct positions: the positions of u followed by those of v, where the last position
    jumps back to the start of v. For each subformula we compute its truth value at every
    one of those positions, from the inside out. The only difficult operator is until,
    which we compute as a least fixpoint: start with the positions where the right side
    holds, and keep adding positions where the left side holds and the successor is
    already in the set. Because the answer is computed in a completely different way
    than by the automaton, agreement of the two is strong evidence of correctness."
"""


def holds(formula, u, v):
    if not v:
        raise ValueError("the loop v must not be empty")   # an infinite word needs a loop
    word = list(u) + list(v)           # all distinct positions: first u, then v
    k, loop = len(word), len(u)        # k = number of positions, loop = index where v starts
    # succ[i] = the position after i. Normally i+1, but the last position jumps back to the
    # start of the loop. This is how the finite list represents the infinite word.
    succ = [i + 1 for i in range(k - 1)] + [loop]   # position after i; the last one jumps back

    def values(f):
        """Truth value of f at each of the k positions."""
        op = f[0]                      # the kind of node: "true", "ap", "not", "and", "X" or "U"
        if op == "true":
            return [True] * k          # true everywhere
        if op == "ap":
            return [f[1] in letter for letter in word]    # the proposition is in the letter
        if op == "not":
            return [not x for x in values(f[1])]          # flip every value
        if op == "and":
            return [a and b for a, b in zip(values(f[1]), values(f[2]))]
        if op == "X":
            a = values(f[1])
            return [a[succ[i]] for i in range(k)]         # the value at the NEXT position
        if op == "U":
            a, b = values(f[1]), values(f[2])
            result = b[:]                        # true where the right side holds ...
            changed = True
            while changed:                       # ... and spread backwards through the left side
                changed = False
                for i in range(k):
                    # position i satisfies "a U b" if a holds here and "a U b" holds at the next position
                    if not result[i] and a[i] and result[succ[i]]:
                        result[i] = changed = True
            # Starting from "false" and only adding positions = the LEAST fixpoint. This is why
            # a loop in which b never holds correctly gives false (no cheating through the cycle).
            return result
        raise ValueError(f"unknown operator {op}")

    return values(formula)[0]          # the word satisfies the formula if it holds at position 0