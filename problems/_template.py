"""Trusted reference for the problem '__NAME__'.   (created by: python testgen.py new __NAME__)

How the program is used        <- TODO: describe the exact input and output
    stdin : ...
    stdout: ...
    sample: "..."  ->  "..."

Spec decisions: write down every choice a student could argue about (overflow, empty input,
output format). The grade follows this file, so it must be right.

Fill in every function below, then run:
    python testgen.py generate __NAME__      # writes tests/__NAME__/NN.in + NN.out from solve()
    python testgen.py show __NAME__          # review every generated case by hand
    python coordinator.py my_solution.c --profile __NAME__
"""

SAMPLE_INPUT = "TODO\n"          # the sample input from the problem statement (smoke run uses it)

CATEGORY_NOTES = {               # optional: one line per corner-case category, shown in the test list
    "boundaries": "TODO",
}


def solve(inp):
    """Return the exact expected stdout for `inp` (a str). This is the trusted reference."""
    raise NotImplementedError("problems/__NAME__.py: write solve() first")


def valid_input(inp):
    """True if `inp` is a legal input (used to vet LLM-proposed and hand-written test cases)."""
    raise NotImplementedError("problems/__NAME__.py: write valid_input()")


def general_cases():
    """Optional: (input, why) pairs with ordinary inputs a first test file should contain."""
    return []


def corner_cases():
    """category -> list of inputs, in a fixed order (reproducibility)."""
    return {"boundaries": []}


def fuzz_input(rng):
    """One random legal input built only from `rng` (a seeded random.Random)."""
    raise NotImplementedError("problems/__NAME__.py: write fuzz_input()")


def gen_input(n, rng):
    """An input of 'size' n for the complexity metric. Return SAMPLE_INPUT if there is no size."""
    return SAMPLE_INPUT


def explain(inp, expected, got, note=""):
    """One or two sentences telling the student why `got` is wrong for `inp`."""
    if got.strip() == "":
        return "The program printed nothing for this input (did it reach printf?)."
    if got.split() == expected.split():
        return "The value is right but the output format differs (check spaces / the trailing newline)."
    return "Output differs from the expected output."
