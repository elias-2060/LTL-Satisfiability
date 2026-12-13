"""Reads LTL formulas (Spot syntax) into a small syntax tree.

PLACE IN THE PIPELINE
    Used by the independent checker (checker.py) and by compare.py / main.py. It is NOT used
    for the satisfiability search itself: that gets the formula as text and Spot parses it.

Tree nodes are tuples. Only five kinds exist, so the checker stays short:
    ("true",)   ("ap", name)   ("not", f)   ("and", f, g)   ("X", f)   ("U", f, g)
All other operators are rewritten into these while parsing.

WHAT TO SAY IN THE PRESENTATION
    "We wrote our own parser so that the checker does not depend on Spot. It is a recursive
    descent parser: one function per precedence level, each calling the next-stronger one.
    All derived operators (or, implies, F, G, R, W) are rewritten into five basic ones.
    We found a precedence bug with random tests against Spot: -> and <-> are on the same
    right-associative level in Spot, so  p -> q <-> r  means  p -> (q <-> r)."
"""
import re

TRUE = ("true",)    # the single node for "true"

# ---- constructors: each builds a tree node, and the derived operators rewrite into the basis ----
def Not(f):        return ("not", f)
def And(f, g):     return ("and", f, g)
def Or(f, g):      return Not(And(Not(f), Not(g)))      # f | g = !(!f & !g)   (De Morgan)
def Implies(f, g): return Or(Not(f), g)                 # f -> g = !f | g
def Iff(f, g):     return And(Implies(f, g), Implies(g, f))   # both directions
def X(f):          return ("X", f)                      # next
def U(f, g):       return ("U", f, g)                   # until
def R(f, g):       return Not(U(Not(f), Not(g)))        # f R g = !(!f U !g)
def W(f, g):       return Or(U(f, g), G(f))             # f W g = (f U g) | G f
def F(f):          return U(TRUE, f)                    # F f = true U f
def G(f):          return Not(F(Not(f)))                # G f = !F !f

# The tokenizer regex, piece by piece (alternatives are tried left to right):
#   \s*                    skip spaces in front of the token
#   <->|<=>|->|=>          the four arrows (longer ones first, so "<->" is not read as "<" + "->")
#   [()!&|]                single-character tokens: ( ) ! & |
#   [XFGURW]\b             a temporal operator letter. \b = "word boundary": the letter must NOT
#                          be followed by a letter/digit. That is why "X p" works but "Xp" does not
#                          (it would be read as a proposition name, which is not allowed to start with capitals),
#                          and "GFp" is not tokenised either: write "G F p".
#   [a-z_][a-z0-9_]*       a proposition name (starts with a lowercase letter or _)
#   [01]\b                 the constants 1 (true) and 0 (false)
TOKEN = re.compile(r"\s*(<->|<=>|->|=>|[()!&|]|[XFGURW]\b|[a-z_][a-z0-9_]*|[01]\b)")


def tokenize(text):
    text = text.rstrip()               # remove trailing spaces so the loop ends cleanly
    tokens, pos = [], 0                # the token list, and our position in the text
    while pos < len(text):
        m = TOKEN.match(text, pos)     # try to read one token at position pos
        if not m:
            raise SyntaxError(f"unexpected input: {text[pos:]!r}")
        tokens.append(m.group(1))      # group(1) = the token without leading spaces
        pos = m.end()                  # continue behind it
    return tokens


def parse(text):
    """Precedence, weakest first:  <->   ->   |   &   U R W   unary (! X F G)."""
    tokens = tokenize(text)
    i = 0                              # index of the next unread token

    def peek():                        # look at the next token without consuming it
        return tokens[i] if i < len(tokens) else None

    def take():                        # consume the next token and return it
        nonlocal i
        tok = peek()
        i += 1
        return tok

    # One function per precedence level. The weakest operator is parsed first (outermost);
    # each function calls the next-stronger one for its operands.

    def iff():                           # entry point (also used inside parentheses)
        return implies()

    def implies():                       # <-> and -> share one level, right associative (like Spot)
        f = disj()                       # left operand
        if peek() in ("->", "=>", "<->", "<=>"):
            op = Implies if take() in ("->", "=>") else Iff   # which arrow was it?
            return op(f, implies())      # the right operand is parsed by implies() again = right associative
        return f

    def disj():                          # a | b | c  (left associative: a loop)
        f = conj()
        while peek() == "|":
            take()
            f = Or(f, conj())
        return f

    def conj():                          # a & b & c  (left associative)
        f = until()
        while peek() == "&":
            take()
            f = And(f, until())
        return f

    def until():                         # right associative
        f = unary()
        if peek() in ("U", "R", "W"):
            op = {"U": U, "R": R, "W": W}[take()]    # pick the constructor from the token
            return op(f, until())        # a U b U c = a U (b U c)
        return f

    def unary():                         # the strongest level: prefix operators, brackets, atoms
        tok = take()
        if tok in ("!", "X", "F", "G"):
            return {"!": Not, "X": X, "F": F, "G": G}[tok](unary())   # applies to what follows
        if tok == "(":
            f = iff()                    # inside brackets: start again from the weakest level
            if take() != ")":
                raise SyntaxError("missing )")
            return f
        if tok in ("true", "1"):
            return TRUE
        if tok in ("false", "0"):
            return Not(TRUE)
        if tok and re.fullmatch(r"[a-z_][a-z0-9_]*", tok):
            return ("ap", tok)           # a proposition
        raise SyntaxError(f"unexpected token: {tok!r}")

    result = iff()
    if i != len(tokens):                 # tokens are left over: the formula is malformed
        raise SyntaxError(f"unexpected token: {peek()!r}")
    return result