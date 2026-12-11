"""Reads LTL formulas (Spot syntax) into a small syntax tree.

Tree nodes are tuples. Only five kinds exist, so the checker stays short:
    ("true",)   ("ap", name)   ("not", f)   ("and", f, g)   ("X", f)   ("U", f, g)
All other operators are rewritten into these while parsing.
"""
import re

TRUE = ("true",)


def Not(f):        return ("not", f)
def And(f, g):     return ("and", f, g)
def Or(f, g):      return Not(And(Not(f), Not(g)))
def Implies(f, g): return Or(Not(f), g)
def Iff(f, g):     return And(Implies(f, g), Implies(g, f))
def X(f):          return ("X", f)
def U(f, g):       return ("U", f, g)
def R(f, g):       return Not(U(Not(f), Not(g)))        # f R g = !(!f U !g)
def W(f, g):       return Or(U(f, g), G(f))             # f W g = (f U g) | G f
def F(f):          return U(TRUE, f)                    # F f = true U f
def G(f):          return Not(F(Not(f)))                # G f = !F !f

TOKEN = re.compile(r"\s*(<->|<=>|->|=>|[()!&|]|[XFGURW]\b|[a-z_][a-z0-9_]*|[01]\b)")


def tokenize(text):
    text = text.rstrip()
    tokens, pos = [], 0
    while pos < len(text):
        m = TOKEN.match(text, pos)
        if not m:
            raise SyntaxError(f"unexpected input: {text[pos:]!r}")
        tokens.append(m.group(1))
        pos = m.end()
    return tokens


def parse(text):
    """Precedence, weakest first:  <->   ->   |   &   U R W   unary (! X F G)."""
    tokens = tokenize(text)
    i = 0

    def peek():
        return tokens[i] if i < len(tokens) else None

    def take():
        nonlocal i
        tok = peek()
        i += 1
        return tok

    def iff():                           # entry point (also used inside parentheses)
        return implies()

    def implies():                       # <-> and -> share one level, right associative (like Spot)
        f = disj()
        if peek() in ("->", "=>", "<->", "<=>"):
            op = Implies if take() in ("->", "=>") else Iff
            return op(f, implies())
        return f

    def disj():
        f = conj()
        while peek() == "|":
            take()
            f = Or(f, conj())
        return f

    def conj():
        f = until()
        while peek() == "&":
            take()
            f = And(f, until())
        return f

    def until():                         # right associative
        f = unary()
        if peek() in ("U", "R", "W"):
            op = {"U": U, "R": R, "W": W}[take()]
            return op(f, until())
        return f

    def unary():
        tok = take()
        if tok in ("!", "X", "F", "G"):
            return {"!": Not, "X": X, "F": F, "G": G}[tok](unary())
        if tok == "(":
            f = iff()
            if take() != ")":
                raise SyntaxError("missing )")
            return f
        if tok in ("true", "1"):
            return TRUE
        if tok in ("false", "0"):
            return Not(TRUE)
        if tok and re.fullmatch(r"[a-z_][a-z0-9_]*", tok):
            return ("ap", tok)
        raise SyntaxError(f"unexpected token: {tok!r}")

    result = iff()
    if i != len(tokens):
        raise SyntaxError(f"unexpected token: {peek()!r}")
    return result