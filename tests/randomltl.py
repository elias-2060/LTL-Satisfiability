"""Random LTL formulas and equivalence laws for the tests that cross-check against Spot.

Formulas are fully parenthesised, so our parser and Spot read them the same way.
"""

# (operator, weight): how often each operator is picked
OPERATORS = [("!", 2), ("&", 3), ("|", 3), ("->", 1), ("<->", 1), ("X", 2),
             ("F", 2), ("G", 2), ("U", 3), ("R", 1), ("W", 1)]


def random_formula(rng, depth, atoms):
    if depth == 0 or rng.random() < 0.2:
        atom = rng.choice(atoms)
        return f"!{atom}" if rng.random() < 0.25 else atom
    op = rng.choice([o for o, weight in OPERATORS for _ in range(weight)])
    if op == "!":
        return f"!({random_formula(rng, depth - 1, atoms)})"
    if op in ("X", "F", "G"):
        return f"{op} ({random_formula(rng, depth - 1, atoms)})"
    left = random_formula(rng, depth - 1, atoms)
    right = random_formula(rng, depth - 1, atoms)
    return f"({left}) {op} ({right})"


# Laws of LTL: the two sides are equivalent for ANY formulas f and g.
LAWS = [
    ("double negation",              "!(!({f}))",                       "{f}"),
    ("F is true U",                  "F ({f})",                         "true U ({f})"),
    ("G is not F not",               "G ({f})",                         "!(F (!({f})))"),
    ("release",                      "({f}) R ({g})",                   "!((!({f})) U (!({g})))"),
    ("weak until",                   "({f}) W ({g})",                   "(({f}) U ({g})) | (G ({f}))"),
    ("implication",                  "({f}) -> ({g})",                  "(!({f})) | ({g})"),
    ("X distributes over &",         "X (({f}) & ({g}))",               "(X ({f})) & (X ({g}))"),
    ("F distributes over |",         "F (({f}) | ({g}))",               "(F ({f})) | (F ({g}))"),
    ("G distributes over &",         "G (({f}) & ({g}))",               "(G ({f})) & (G ({g}))"),
    ("negated until",                "!(({f}) U ({g}))",                "(!({f})) R (!({g}))"),
    ("F F = F",                      "F (F ({f}))",                     "F ({f})"),
    ("G G = G",                      "G (G ({f}))",                     "G ({f})"),
    ("until expansion",              "({f}) U ({g})",                   "({g}) | (({f}) & (X (({f}) U ({g}))))"),
    ("F G F = G F",                  "F (G (F ({f})))",                 "G (F ({f}))"),
    ("G F G = F G",                  "G (F (G ({f})))",                 "F (G ({f}))"),
    ("until absorbs",                "({f}) U (({f}) U ({g}))",         "({f}) U ({g})"),
    ("X distributes over U",         "X (({f}) U ({g}))",               "(X ({f})) U (X ({g}))"),
]

# Pairs that are often, but NOT always, equivalent: Spot decides each direction.
NEAR_MISSES = [
    ("F over &",           "F (({f}) & ({g}))",              "(F ({f})) & (F ({g}))"),
    ("G over |",           "G (({f}) | ({g}))",              "(G ({f})) | (G ({g}))"),
    ("until vs weak until", "({f}) U ({g})",                 "({f}) W ({g})"),
    ("until vs eventually", "({f}) U ({g})",                 "F ({g})"),
    ("GF over &",          "G (F (({f}) & ({g})))",          "(G (F ({f}))) & (G (F ({g})))"),
    ("FG over |",          "F (G (({f}) | ({g})))",          "(F (G ({f}))) | (F (G ({g})))"),
    ("next vs eventually", "X ({f})",                        "F ({f})"),
    ("always vs next always", "G ({f})",                     "X (G ({f}))"),
    ("response vs next response", "G (({f}) -> (F ({g})))",  "G (({f}) -> (X (F ({g}))))"),
]