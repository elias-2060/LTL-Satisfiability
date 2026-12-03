"""Independent checker: does the word u v^omega satisfy a formula?

It does not use Spot or any automaton, so it can catch mistakes in the search.
A word is a prefix u and a loop v: lists of letters, a letter being the set of
propositions that are true at that position.
"""


def holds(formula, u, v):
    if not v:
        raise ValueError("the loop v must not be empty")
    word = list(u) + list(v)
    k, loop = len(word), len(u)
    succ = [i + 1 for i in range(k - 1)] + [loop]   # position after i; the last one jumps back

    def values(f):
        """Truth value of f at each of the k positions."""
        op = f[0]
        if op == "true":
            return [True] * k
        if op == "ap":
            return [f[1] in letter for letter in word]
        if op == "not":
            return [not x for x in values(f[1])]
        if op == "and":
            return [a and b for a, b in zip(values(f[1]), values(f[2]))]
        if op == "X":
            a = values(f[1])
            return [a[succ[i]] for i in range(k)]
        if op == "U":
            a, b = values(f[1]), values(f[2])
            result = b[:]                        # true where the right side holds ...
            changed = True
            while changed:                       # ... and spread backwards through the left side
                changed = False
                for i in range(k):
                    if not result[i] and a[i] and result[succ[i]]:
                        result[i] = changed = True
            return result
        raise ValueError(f"unknown operator {op}")

    return values(formula)[0]