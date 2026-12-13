"""translate.py -- asks Spot to turn an LTL formula into a Büchi automaton.

PLACE IN THE PIPELINE
    formula (text)  ->  **translate.py**  ->  HOA text  ->  hoa.py  ->  Automaton

This is the only place where our program calls Spot. Spot's tool `ltl2tgba` does the
hard part (LTL -> automaton). We only start it as an external program and capture
what it prints. Everything after this step is our own code.

WHAT TO SAY IN THE PRESENTATION
    "We use Spot for the translation, which the professor allowed. The searches,
    the example words, the checker and the experiments are our own work.
    The correctness of our answers therefore relies on Spot's translation being correct."
"""
import subprocess   # lets Python start another program (here: ltl2tgba) and read its output
import sys          # gives access to the command-line arguments (sys.argv)


def translate(formula, kind="ba"):
    """Run Spot's ltl2tgba and return the automaton as HOA text.

    kind = "ba"  -> ordinary Büchi automaton (state-based acceptance)
    kind = "gba" -> generalized Büchi automaton
    """
    # Choose the Spot option that selects the automaton type.
    if kind == "ba":
        flag = "-B"          # -B: Büchi automaton with the accepting marks on the STATES
    elif kind == "gba":
        flag = "--tgba"      # --tgba: generalized Büchi, accepting marks on the TRANSITIONS
    else:
        raise ValueError(f"unknown automaton kind: {kind}")

    # The command as a list of words, exactly as we would type it in a terminal:
    #   ltl2tgba -B --low --any -f 'F p'
    #   --low  = do few optimisations (fast, and the automaton stays closer to the textbook one)
    #   --any  = do not try to make the automaton small or deterministic
    #   -f     = the next word is the formula
    command = ["ltl2tgba", flag, "--low", "--any", "-f", formula]

    # Run it. capture_output=True collects what the program prints instead of showing it.
    # text=True gives us normal strings instead of bytes.
    result = subprocess.run(command, capture_output=True, text=True)

    # A return code other than 0 means that Spot reported an error (e.g. a syntax error in
    # the formula). We pass Spot's own error message on, so the user can see what is wrong.
    if result.returncode != 0:
        raise ValueError(f"Spot could not translate the formula:\n{result.stderr}")

    # What Spot printed on its standard output is the automaton in HOA format.
    return result.stdout


# This block only runs when the file is started directly (python3 translate.py 'F p'),
# not when another file imports translate().
if __name__ == "__main__":
    kind = sys.argv[2] if len(sys.argv) > 2 else "ba"   # optional second argument: ba or gba
    print(translate(sys.argv[1], kind))                 # first argument: the formula