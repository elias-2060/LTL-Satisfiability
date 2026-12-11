# LTL Satisfiability Checker

Project for the course *Specification and Verification*.
Authors: [Name 1], [Name 2]

## What it does

Given an LTL formula (Spot syntax), the program decides whether it is
**satisfiable**. If it is, it prints an example word `u v^ω` (a finite prefix
`u` followed by a loop `v` repeated forever). With `--negative` it looks for a
word that *violates* the formula, which also tells us whether the formula is
*valid*. Two further utilities are built on the same machinery: deciding whether
two formulas are equivalent, and generating many distinct positive or negative
traces of a formula.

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
| `compare.py` | Decides whether two formulas are equivalent (or one implies the other), with a counterexample word |
| `traces.py` | Generates several distinct positive / negative example traces of a formula |
| `main.py` | Command-line tool |
| `benchmark.py` | Times the searches on growing formula families, writes a CSV and optional charts |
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
   If a program stops with `FileNotFoundError: ... 'ltl2tgba'`, the environment
   is not active (the prompt should start with `(ltl)`, not `(base)`).
5. Optional, for benchmark charts: `pip install matplotlib`.

## Usage

```bash
python3 main.py 'F p'                                  # default: Tarjan, ordinary Büchi
python3 main.py 'G F p & G F q' --kind gba             # generalized Büchi (Tarjan only)
python3 main.py 'G (r -> F g) & F r' --algo ndfs       # nested DFS
python3 main.py 'G (r -> F g) & F r' --algo bfs        # shortest run lasso
python3 main.py 'G (r -> F g)' --negative              # a word that violates the formula
python3 main.py 'F p' --traces 5                       # 5 distinct satisfying traces
python3 main.py 'F p' --traces 5 --negative            # 5 distinct violating traces
python3 compare.py 'G (p -> F q)' 'G (!p | F q)'       # equivalent?
python3 traces.py 'G (r -> F g) & F r' -n 5            # 5 satisfying and 5 violating traces
python3 traces.py 'p U q' --which negative --max-len 4 # only violating traces
python3 benchmark.py --max-n 8 --plot                  # measurements, see below
```

Each search also has its own small command-line entry point, for example
`python3 tarjan.py 'F p'`, `python3 ndfs.py 'F p'`, `python3 bfs.py 'F p'`.

Formula syntax (Spot): `!`, `&`, `|`, `->`, `<->`, `X`, `F`, `G`, `U`, `R`, `W`,
`true`, `false`, and lowercase proposition names such as `p`, `req`, `g1`.

## Formula comparison

`compare.py f g` checks `f -> g` and `g -> f` separately. `f -> g` holds iff
`f & !g` is unsatisfiable; otherwise the word found satisfies `f` but not `g` and
is shown as a counterexample (verified by the independent checker). Equivalent
means both directions hold, which is the same as `f <-> g` being valid.

Here "comparison" means checking whether two given formulas are equivalent.

## Trace generation

`traces.py` lists many different words instead of one. Positive traces come from
the automaton of `φ`, negative traces from the automaton of `¬φ`.

1. Enumerate run lassos (path + loop containing an accepting state) by increasing
   length, up to `--max-len` edges.
2. Each edge label stands for several letters; all of them are enumerated.
3. Different lassos can give the same infinite word (nondeterminism, and
   `u v^ω = u' v'^ω`). Each word is reduced to a canonical form (primitive loop,
   as much of the prefix as possible absorbed into the loop) and reported once.
4. Every word is checked by the independent checker (`holds` must be true for
   positive and false for negative traces).

Limits: only words with a run lasso of at most `--max-len` edges are found, so
"none within the length bound" is not a proof (unsatisfiable / valid formulas are
reported as such). The cost grows quickly with `--max-len` and the number of propositions.

## Benchmark

```bash
python3 benchmark.py                          # 6 formula families, sizes 1..4
python3 benchmark.py --max-n 8 --plot         # bigger, with charts (needs matplotlib)
python3 benchmark.py --family gf_conj         # one family only
python3 benchmark.py --formula 'F p' 'G F p'  # your own formulas
```

For every formula, Spot builds an ordinary (`ba`) and a generalized (`gba`) Büchi
automaton. Tarjan runs on both, nested DFS and BFS on the ordinary one. We record
the automaton size, the states visited, the time to decide, the time to decide and
build the word, and the word length. Results go to `benchmark_results.csv` (and
`benchmark_results_decide_ms.png`, `benchmark_results_word_len.png` with `--plot`).
Every word is verified by the independent checker, and the run reports if the
searches ever disagree.

Formula families (`n` = size parameter):

| Family | Formula | Purpose |
|---|---|---|
| `gf_conj` | `G F p1 & ... & G F pn` | `n` accepting sets: generalized vs ordinary Büchi |
| `f_conj` | `F p1 & ... & F pn` | ordinary automaton with `2^n` states |
| `until_chain` | `p1 U (p2 U (... U pn))` | nested untils |
| `x_chain` | `X X ... X p1` | long prefix before the loop |
| `response_chain` | `G (p1 -> F p2) & ... & F p1` | typical specification |
| `unsat_gf` | `G F p1 & ... & G F pn & F G !p1` | unsatisfiable |

## Results

Measured with `python3 benchmark.py --max-n 8` (times are the best of 5 runs in
Python, in milliseconds, on one laptop; use the trends, not exact numbers).

| Formula (n = 8) | Automaton `ba` / `gba` (states) | Tarjan `ba` | Tarjan `gba` | Nested DFS | BFS | Word length (Tarjan / nested DFS / BFS) |
|---|---|---|---|---|---|---|
| `f_conj` | 256 / 256 | 0.298 | 0.294 | 0.004 | 0.776 | 2 / 2 / 2 |
| `response_chain` | 384 / 192 | 2.193 | 1.103 | 0.073 | 31.859 | 2 / 4 / 2 |
| `gf_conj` | 9 / 1 | 0.010 | 0.028 | 0.006 | 0.013 | 1 / 1 / 1 |

Observations:

- **All searches agree** on every formula, every word passes the independent
  checker, and the BFS word is never longer than the others.
- **Nested DFS is the fastest but can give longer words.** It stops at the first
  accepting cycle, visiting only 2 of 256 states on `f_conj` and 81 of 384 on
  `response_chain`. Its words are longer on `response_chain` (4 edges, up to 6 at
  n = 4, against 2). Our Tarjan computes all SCCs before checking them and does not
  stop early, so part of this gap is a design choice, not a property of the algorithm.
- **BFS gives the shortest words but is the slowest**, because it runs a BFS from
  every accepting state. On `response_chain` with n = 8 it needs 31.9 ms against
  2.2 ms for Tarjan, and the gap widens with `n`.
- **Generalized vs ordinary Büchi:** on `response_chain` the generalized automaton has
  half the states (192 against 384) and Tarjan is about twice as fast. On `gf_conj` it
  has a single state, but Spot lists `2^n` edges (256 at n = 8), and from n = 7 on it is
  slower than the ordinary automaton (0.028 ms against 0.010 ms at n = 8).
- **The automaton grows exponentially for `f_conj`** (`2^n` states, `3^n` edges), and
  Spot's translation (23.5 ms at n = 8) takes much longer than the search itself.
- **`unsat_gf` says little about the searches on `ba`:** Spot proves these formulas
  unsatisfiable during the translation, so the ordinary automaton is empty (0 edges).
  Only the `gba` rows (2 states, `2^n + 1` edges) require any search work.
- **`x_chain`:** the automaton is a path, so all searches find a word of `n + 2` edges
  and differ only in speed.
- A shortest *run* is not the same as a shortest *word*: `gf_conj` with n = 1 needs
  2 edges on the ordinary automaton, but 1 on the generalized one.

## Tests

Run from the project root, inside the `ltl` environment:

```bash
python3 tests/test_search.py     # random automata: Tarjan, nested DFS and a simple check agree
python3 tests/test_bfs.py        # random automata: BFS lasso is valid and optimal (vs brute force)
python3 tests/test_formulas.py   # real formulas through Spot: same answers, words verified,
                                 # BFS never longer than the other searches
python3 tests/test_compare.py    # equivalence on known pairs, cross-checked with Spot's ltlfilt
python3 tests/test_traces.py     # generated traces are verified and pairwise distinct
```

`test_formulas.py` and `test_traces.py` also accept your own formulas as arguments.

## Status

Done:
- Spot translation, HOA parser, Tarjan, nested DFS, BFS shortest lasso
- Example-word construction (positive and negative), independent checker
- Formula comparison (`compare.py`) and trace generation (`traces.py`)
- Command-line tool, five tests and the benchmark

To do:
- (optional) Compare satisfiability answers with Spot's `ltlfilt --satisfiable` on random formulas

## Notes and limitations

- Nested DFS and BFS assume state-based acceptance with one accepting set, which
  `ltl2tgba -B` provides. They refuse generalized automata (`--kind gba`).
- Letters are chosen by trying all `2^n` assignments of the `n` propositions,
  fewest true propositions first. This is fine for a few propositions.
- Short words can be uninformative. For example, `G (r -> F g)` is satisfied by
  the word where nothing ever happens. Ask for `G (r -> F g) & F r` to force a request.
- The search is recursive; the recursion limit is raised for large automata.
- Spot simplifies during translation, so some unsatisfiable formulas never reach our search.
- The benchmark skips automata with more than 2000 states (`--max-states`).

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