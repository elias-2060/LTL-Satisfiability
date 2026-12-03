# LTL Satisfiability Checker

Project for the course *Specification and Verification*.
Authors: [Name 1], [Name 2]

## What it does

Given an LTL formula (Spot syntax), the program decides whether it is
**satisfiable**. If it is, it prints an example word `u v^ω` (a finite prefix
`u` followed by a loop `v` repeated forever). With `--negative` it looks for a
word that *violates* the formula, which also tells us whether the formula is
*valid*.

```
$ python3 main.py 'G (r -> F g) & F r'
SATISFIABLE
word: {g,r} ( {} )^w
independent check: True
```

A letter such as `{g,r}` is the set of propositions that are true at that
position, and `{}` is a position where nothing is true.

## Method

We use the automata-theoretic approach (lecture notes, Section 1):

```
formula --Spot--> Büchi automaton --our search--> accepting lasso --> example word
                                                                          |
                                         independent checker  <-----------+
```

1. **Translation.** Spot's `ltl2tgba` turns the formula into a Büchi automaton
   (this is the only part we do not implement ourselves).
2. **Parsing.** We read Spot's HOA output into our own data structure.
3. **Search.** The formula is satisfiable if and only if a reachable cycle
   contains every accepting set. We implement three searches (below).
4. **Example word.** From the cycle we build a prefix and a loop, and choose a
   concrete letter for every edge label.
5. **Check.** A separate evaluator, which uses no automaton, confirms that the
   word satisfies the formula.

**Soundness and completeness.** If the search finds an accepting cycle, the
word built from it is a model of the formula (soundness). If the search of the
whole reachable automaton finds none, no model exists (completeness), so
"unsatisfiable" is a proof, not a bound. Both rely on Spot's translation being
correct.

**Negative examples.** A word violates `φ` exactly when it satisfies `¬φ`. We
translate `!(φ)` with Spot and run the same search. If `¬φ` is unsatisfiable,
`φ` is valid.

## The three searches

| Algorithm | Idea | Automata |
|---|---|---|
| Tarjan (`tarjan.py`) | Compute the SCCs reachable from the initial state; accept if one contains a cycle and an edge of every accepting set | ordinary and generalized Büchi |
| Nested DFS (`ndfs.py`) | Blue DFS; when it finishes an accepting state, a red DFS from that state looks for a state still on the blue stack | ordinary Büchi only |
| BFS (`bfs.py`) | Shortest accepting *run* lasso: for each accepting state `f` and entry state `q`, minimise `dist(init,q)+dist(q,f)+dist(f,q)` | ordinary Büchi only |

Tarjan and nested DFS return the first lasso they find. BFS returns a shortest
one, so we can compare word lengths. Note that a shortest *run* lasso is not
always a shortest *word* (finding the shortest word is NP-hard).

Automaton types: `--kind ba` is an ordinary Büchi automaton with state-based
acceptance (`ltl2tgba -B`). `--kind gba` is a generalized Büchi automaton with
several accepting sets, with marks on edges (`ltl2tgba --tgba`).

## Project structure

| File | Purpose |
|---|---|
| `translate.py` | Runs Spot's `ltl2tgba` and returns its HOA text |
| `automaton.py` | `Edge` and `Automaton` data classes |
| `hoa.py` | Reads HOA text into an `Automaton` (state marks are copied onto edges) |
| `tarjan.py` | SCC search (Tarjan) |
| `ndfs.py` | Nested depth-first search |
| `bfs.py` | Shortest accepting run lasso |
| `witness.py` | Builds prefix and loop, and turns edge labels into letters |
| `parser.py` | Reads LTL formulas into a syntax tree (for the checker) |
| `checker.py` | Independent evaluator: does `u v^ω` satisfy the formula? |
| `main.py` | Command-line tool |
| `benchmark.py` | Measurements (not written yet) |
| `tests/` | Tests, see below |

## Installation

Spot only runs on Linux and macOS. On Windows, use WSL (Ubuntu).

1. **Windows only:** in an administrator PowerShell run `wsl --install`, restart,
   and open *Ubuntu*. Everything below happens in Ubuntu. Windows drives are
   under `/mnt/c/...`.
2. Install Miniforge (a small conda distribution):
   ```bash
   curl -L -O "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh"
   bash "Miniforge3-$(uname)-$(uname -m).sh"
   ```
   Accept the defaults, answer *yes* to initializing conda, and open a new terminal.
3. Create the environment with Python and Spot:
   ```bash
   conda create -n ltl -c conda-forge python spot
   conda activate ltl
   ltl2tgba -B --low --any -f 'F p'      # should print text starting with HOA: v1
   ```
4. In every new terminal, run `conda activate ltl` before working on the project.

## Usage

```bash
python3 main.py 'F p'                                  # default: Tarjan, ordinary Büchi
python3 main.py 'G F p & G F q' --kind gba             # generalized Büchi (Tarjan only)
python3 main.py 'G (r -> F g) & F r' --algo ndfs       # nested DFS
python3 main.py 'G (r -> F g) & F r' --algo bfs        # shortest run lasso
python3 main.py 'G (r -> F g)' --negative              # a word that violates the formula
```

Each search also has its own small command-line entry point, for example
`python3 tarjan.py 'F p'`, `python3 ndfs.py 'F p'`, `python3 bfs.py 'F p'`.

Formula syntax (Spot): `!`, `&`, `|`, `->`, `<->`, `X`, `F`, `G`, `U`, `R`, `W`,
`true`, `false`, and lowercase proposition names such as `p`, `req`, `g1`.

## Tests

Run from the project root, inside the `ltl` environment:

```bash
python3 tests/test_search.py     # random automata: Tarjan, nested DFS and a simple check agree
python3 tests/test_bfs.py        # random automata: BFS lasso is valid and optimal (vs brute force)
python3 tests/test_formulas.py   # real formulas through Spot: same answers, words verified,
                                 # BFS never longer than the other searches
```

`test_formulas.py` also accepts your own formulas as arguments.

## Status

Done:
- Spot translation, HOA parser, Tarjan, nested DFS, BFS shortest lasso
- Example-word construction (positive and negative), independent checker
- Command-line tool and the three tests above

To do:
- Compare answers with Spot's own `ltlfilt --satisfiable` on many (random) formulas
- `benchmark.py`: running time, states visited and word length for both
  automaton types and all searches, on growing formula families
- Report

## Notes and limitations

- Nested DFS and BFS assume state-based acceptance with one accepting set, which
  `ltl2tgba -B` provides. They refuse generalized automata (`--kind gba`).
- Letters are chosen by trying all `2^n` assignments of the `n` propositions,
  fewest true propositions first. This is fine for a few propositions.
- Short words can be uninformative. For example, `G (r -> F g)` is satisfied by
  the word where nothing ever happens. Ask for `G (r -> F g) & F r` to force a request.
- The search is recursive; the recursion limit is raised for large automata.

## Working together (Git)

```bash
git pull --no-rebase           # before you start
git add <files>
git commit -m "Short description"
git pull --no-rebase
git push
```

## References

- Course lecture notes *LTL satisfiability and word examples*, 21 November 2026
  (Section 1: automata-based algorithm; Section 3: examples; Section 4: tools)
- Spot: <https://spot.lre.epita.fr>, in particular `ltl2tgba` and `ltlfilt`