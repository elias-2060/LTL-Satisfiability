import subprocess
import sys


def translate(formula, kind="ba"):
    """Run Spot's ltl2tgba and return the automaton as HOA text.

    kind = "ba"  -> ordinary Büchi automaton (state-based acceptance)
    kind = "gba" -> generalized Büchi automaton
    """
    if kind == "ba":
        flag = "-B"
    elif kind == "gba":
        flag = "--tgba"
    else:
        raise ValueError(f"unknown automaton kind: {kind}")

    command = ["ltl2tgba", flag, "--low", "--any", "-f", formula]
    result = subprocess.run(command, capture_output=True, text=True)

    if result.returncode != 0:
        raise ValueError(f"Spot could not translate the formula:\n{result.stderr}")

    return result.stdout


if __name__ == "__main__":
    kind = sys.argv[2] if len(sys.argv) > 2 else "ba"
    print(translate(sys.argv[1], kind))