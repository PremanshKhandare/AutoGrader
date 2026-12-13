#!/usr/bin/env python3
"""Problem profiles and test-case generation.

A *profile* is one problem: profile/<name>.json (the rules: statement, limits, metrics, weights)
plus the trusted reference problems/<name>.py named in it (how the program must behave).
This tool turns the reference into concrete test files and lets the instructor check each case by hand.

    python testgen.py profiles                                   # every profile and its tests
    python testgen.py generate multiply                          # build tests/multiply/NN.in + NN.out
    python testgen.py generate --all                             # every profile that has no tests yet
    python testgen.py show multiply                              # every case: category, input, expected
    python testgen.py run multiply prog.c                        # run every case, PASS/FAIL table
    python testgen.py run multiply prog.c --case 07              # one case in full detail
    python testgen.py run multiply prog.c --input "65536 65536"  # your own input ("\\n" = new line)
    python testgen.py add multiply --input "-3 4" --note "mixed signs"
    python testgen.py remove multiply 07
    python testgen.py refresh multiply                           # recompute NN.out after editing NN.in
    python testgen.py new divide                                 # scaffold problems/ + profile/ files

How a test set is built (same reference + same "testgen" settings = same files):
  1. the sample input of the problem statement;
  2. general_cases() of the reference (ordinary inputs), if it defines one;
  3. `per_category` inputs from each corner-case category (zero, negatives, overflow, ...);
  4. optional inputs proposed by the local LLM, kept only if valid_input() accepts them;
  5. seeded random inputs from fuzz_input() until there are `count` cases.
Expected outputs ALWAYS come from the reference's solve(), never from the LLM or a student.
Files: tests/<name>/NN.in and NN.out (read by the correctness metric) and cases.json (category,
note and source of every case). Cases added by hand are kept when the set is regenerated.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import sandbox                                                       # noqa: E402
from analyzers._common import describe, explain_failure, first_line, norm  # noqa: E402
from check_rules import (PROFILE_DIR, TESTGEN_PARAMS, RulesError,    # noqa: E402
                         load_rules, with_defaults)
from context import load_reference                                   # noqa: E402

MANIFEST = "cases.json"
REQUIRED = ("SAMPLE_INPUT", "solve", "valid_input", "corner_cases", "fuzz_input", "gen_input", "explain")
DEFAULT_FLAGS = "-O2 -Wall -Wextra -std=c11"


class ProfileError(Exception):
    pass


# ----------------------------------------------------------------------------- profiles
@dataclass
class Profile:
    name: str               # file stem: "multiply" for profile/multiply.json
    path: Path              # the rules file
    rules: dict             # validated content
    root: Path = ROOT
    _ref: object = field(default=None, repr=False)

    @property
    def ref(self):
        if self._ref is None:
            self._ref = load_reference(self.root / self.rules["problem"]["reference"])
            missing = missing_interface(self._ref)
            if missing:
                raise ProfileError(f"{self.rules['problem']['reference']} is missing: {', '.join(missing)}")
        return self._ref

    @property
    def label(self):
        """Path shown in reports: relative to the project when possible (no absolute paths)."""
        try:
            return self.path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            return self.path.name

    @property
    def statement(self):
        return self.rules["problem"]["statement"]

    @property
    def reference(self):
        return self.rules["problem"]["reference"]

    @property
    def tests_dir(self):
        p = Path(self.rules["problem"].get("tests_dir", f"tests/{self.name}/"))
        return p if p.is_absolute() else self.root / p

    @property
    def tests_label(self):
        return self.rules["problem"].get("tests_dir", f"tests/{self.name}/")

    @property
    def settings(self):
        return with_defaults(TESTGEN_PARAMS, self.rules.get("testgen") or {})

    @property
    def time_limit(self):
        return float(self.rules["time_limit_s"])

    @property
    def mem_mb(self):
        return int(self.rules["memory_limit_mb"])

    @property
    def compare(self):
        for m in self.rules.get("metrics", []):
            if m.get("analyzer") == "correctness":
                return (m.get("params") or {}).get("compare", "ignore_trailing_whitespace")
        return "ignore_trailing_whitespace"

    @property
    def compile_flags(self):
        return self.rules.get("first_pass", {}).get("compile_flags", DEFAULT_FLAGS)

    def has_tests(self):
        return self.tests_dir.is_dir() and any(self.tests_dir.glob("*.in"))


def missing_interface(ref):
    return [name for name in REQUIRED if not hasattr(ref, name)]


def list_profiles(root=ROOT):
    """Names of every profile/<name>.json, sorted."""
    return sorted(p.stem for p in (Path(root) / PROFILE_DIR).glob("*.json"))


def profile_path(spec, root=ROOT):
    """'multiply' -> profile/multiply.json; a path to any rules file is used as is."""
    root = Path(root)
    spec = str(spec)
    if spec.endswith(".json") or "/" in spec or "\\" in spec:
        p = Path(spec)
        for cand in (p, root / p):
            if cand.is_file():
                return cand
        raise ProfileError(f"rules file not found: {spec}")
    p = root / PROFILE_DIR / f"{spec}.json"
    if not p.is_file():
        raise ProfileError(f"no profile named {spec!r} (expected {PROFILE_DIR}/{spec}.json). "
                           f"Available: {', '.join(list_profiles(root)) or 'none'}")
    return p


def load_profile(spec, root=ROOT):
    """Read and validate a profile. Raises ProfileError or check_rules.RulesError."""
    path = profile_path(spec, root)
    rules = load_rules(path, root)[0]
    return Profile(name=path.stem, path=path, rules=rules, root=Path(root))


def detect_profile(src_path, root=ROOT):
    """Profile name for a submission file, or None.

    multiply.c -> multiply;  multiply_v2.c / array_sum-good.c -> longest matching profile name
    followed by '_' or '-';  submissions/multiply/anything.c -> the folder name."""
    names = list_profiles(root)
    p = Path(src_path)
    stem = p.stem.lower()
    if stem in names:
        return stem
    prefixed = [n for n in names if stem.startswith(n + "_") or stem.startswith(n + "-")]
    if prefixed:
        return max(prefixed, key=len)
    parent = p.parent.name.lower()
    return parent if parent in names else None


def resolve_rules(src_path, root=ROOT):
    """(rules path, how it was chosen) for a submission graded without explicit rules."""
    name = detect_profile(src_path, root)
    if name:
        return Path(root) / PROFILE_DIR / f"{name}.json", f"profile '{name}' matched the file name"
    return Path(root) / "rules.json", "no profile matched the file name; using the default rules.json"


# ----------------------------------------------------------------------------- building cases
def build_cases(profile, llm=None):
    """The list of {category, input, note} for a profile, plus info about what was skipped."""
    ref, cfg = profile.ref, profile.settings
    notes = getattr(ref, "CATEGORY_NOTES", {}) or {}
    picked, seen = [], set()
    info = {"skipped_invalid": [], "unknown_categories": [], "llm": None}

    def add(category, inp, note):
        if not isinstance(inp, str) or inp in seen:
            return
        try:
            ok = bool(ref.valid_input(inp))
        except Exception:
            ok = False
        if not ok:
            info["skipped_invalid"].append({"category": category, "input": inp[:80]})
            return
        seen.add(inp)
        picked.append({"category": category, "input": inp, "note": note})

    add("sample", ref.SAMPLE_INPUT, "sample input from the problem statement")
    general = ref.general_cases() if hasattr(ref, "general_cases") else []
    for inp, why in general:
        add("general", inp, why)
    library = ref.corner_cases()
    wanted = cfg["categories"] or list(library)
    info["unknown_categories"] = [c for c in wanted if c not in library]
    for cat in wanted:
        for inp in library.get(cat, [])[:cfg["per_category"]]:
            add(cat, inp, notes.get(cat, f"{cat} corner case"))
    if cfg["llm_cases"] and llm is not None:
        from analyzers.edge_cases import llm_inputs  # local import: only needed with an LLM
        ctx = SimpleNamespace(llm=llm, statement=profile.statement, ref=ref)
        extra, info["llm"] = llm_inputs(ctx, cfg["llm_cases"], seen)
        for label, inp in extra:
            add("llm", inp, "proposed by the local LLM: " + label.split(":", 1)[-1].strip())
    rng = random.Random(cfg["seed"])
    for _ in range(cfg["count"] * 20):  # bounded: a tiny input space cannot loop forever
        if len(picked) >= cfg["count"]:
            break
        add("random", ref.fuzz_input(rng), f"seeded random input (seed {cfg['seed']})")
    return picked[:cfg["count"]], info


# ----------------------------------------------------------------------------- files on disk
def _read(path):
    return path.read_bytes().decode("utf-8", "replace")  # keep \r\n exactly as written


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _manifest(profile):
    try:
        data = json.loads((profile.tests_dir / MANIFEST).read_text(encoding="utf-8"))
        return {c["id"]: c for c in data.get("cases", []) if isinstance(c, dict) and "id" in c}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def load_cases(profile):
    """Every NN.in / NN.out pair in tests_dir, with category / note / source from cases.json.
    Pairs not listed in cases.json are hand-written tests (source 'manual')."""
    d = profile.tests_dir
    if not d.is_dir():
        return []
    meta = _manifest(profile)
    out = []
    for f in sorted(d.glob("*.in")):
        exp = f.with_suffix(".out")
        m = meta.get(f.stem, {})
        out.append({"id": f.stem, "category": m.get("category", "hand-written"),
                    "source": m.get("source", "manual"), "note": m.get("note", ""),
                    "input": _read(f), "expected": _read(exp) if exp.exists() else None})
    return out


def _save(profile, cases):
    """Write cases (renumbered 01..NN) and cases.json. Cases with an 'expected' keep it;
    the others get the reference's solve()."""
    d = profile.tests_dir
    d.mkdir(parents=True, exist_ok=True)
    width = max(2, len(str(len(cases))))
    written = []
    for i, c in enumerate(cases, 1):
        cid = f"{i:0{width}d}"
        expected = c.get("expected")
        if expected is None:
            expected = profile.ref.solve(c["input"])
        _write(d / f"{cid}.in", c["input"])
        _write(d / f"{cid}.out", expected)
        written.append({**c, "id": cid, "expected": expected})
    _write_manifest(profile, written)
    return written


def _write_manifest(profile, cases):
    data = {"profile": profile.name, "problem": profile.rules["problem"]["id"],
            "reference": profile.reference, "settings": profile.settings,
            "note": "NN.in / NN.out are the test files; this file only labels them. "
                    "Edit an .in by hand, then run: python testgen.py refresh " + profile.name,
            "cases": [{"id": c["id"], "category": c["category"], "source": c["source"], "note": c["note"]}
                      for c in cases]}
    _write(profile.tests_dir / MANIFEST, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def _clear(profile):
    d = profile.tests_dir
    for f in list(d.glob("*.in")) + list(d.glob("*.out")) + [d / MANIFEST]:
        if f.exists():
            f.unlink()


def generate(profile, *, force=False, llm=None):
    """(Re)build the generated cases of a profile. Hand-written / manually added cases are kept
    (after the generated ones). Returns (cases, info)."""
    existing = load_cases(profile)
    if existing and not force:
        manual = sum(1 for c in existing if c["source"] != "generated")
        raise ProfileError(f"{profile.tests_label} already has {len(existing)} test case(s) "
                           f"({manual} hand-written/manual). Use --force to regenerate; "
                           "hand-written and manual cases are kept.")
    keep = [c for c in existing if c["source"] != "generated"]
    kept_inputs = {c["input"] for c in keep}
    cases, info = build_cases(profile, llm)
    cases = [{**c, "source": "generated"} for c in cases if c["input"] not in kept_inputs]
    _clear(profile)
    return _save(profile, cases + keep), info


def _next_id(cases):
    nums = [int(c["id"]) for c in cases if c["id"].isdigit()]
    width = max([2] + [len(c["id"]) for c in cases])
    return f"{(max(nums) + 1) if nums else 1:0{width}d}"


def add_case(profile, inp, category="manual", note=""):
    """Add one hand-made case; its expected output comes from the reference. Returns the case."""
    try:
        ok = bool(profile.ref.valid_input(inp))
    except Exception:
        ok = False
    if not ok:
        raise ProfileError(f"not a legal input for {profile.name} (valid_input() rejected {inp!r})")
    cases = load_cases(profile)
    dup = next((c for c in cases if c["input"] == inp), None)
    if dup:
        raise ProfileError(f"case {dup['id']} already has this input")
    profile.tests_dir.mkdir(parents=True, exist_ok=True)
    case = {"id": _next_id(cases), "category": category or "manual", "source": "manual",
            "note": note, "input": inp, "expected": profile.ref.solve(inp)}
    _write(profile.tests_dir / f"{case['id']}.in", inp)
    _write(profile.tests_dir / f"{case['id']}.out", case["expected"])
    _write_manifest(profile, cases + [case])
    return case


def remove_case(profile, case_id):
    cases = load_cases(profile)
    if case_id not in {c["id"] for c in cases}:
        raise ProfileError(f"no case {case_id!r} in {profile.tests_label}")
    for ext in (".in", ".out"):
        f = profile.tests_dir / f"{case_id}{ext}"
        if f.exists():
            f.unlink()
    _write_manifest(profile, [c for c in cases if c["id"] != case_id])


def refresh(profile):
    """Recompute every NN.out from the reference (after .in files were edited by hand).
    Returns (changed ids, invalid ids)."""
    changed, invalid = [], []
    cases = load_cases(profile)
    for c in cases:
        try:
            ok = bool(profile.ref.valid_input(c["input"]))
        except Exception:
            ok = False
        if not ok:
            invalid.append(c["id"])
            continue
        exp = profile.ref.solve(c["input"])
        if exp != c["expected"]:
            _write(profile.tests_dir / f"{c['id']}.out", exp)
            c["expected"] = exp
            changed.append(c["id"])
    if cases:
        _write_manifest(profile, cases)
    return changed, invalid


# ----------------------------------------------------------------------------- running a program
def compile_program(profile, src, workdir):
    """(binary or None, compiler messages) using the profile's first-pass flags."""
    binary = Path(workdir) / "prog_bin"
    c = sandbox.compile_c(Path(src), binary, profile.compile_flags)
    msg = "\n".join(re.sub(r"^.*?([\w.\-]+\.c:)", r"\1", ln) for ln in c["stderr"].strip().splitlines()[:8])
    return (binary if c["ok"] else None), msg


def check_case(profile, binary, inp, expected=None):
    """Run one input. expected=None -> computed by the reference (if the input is legal)."""
    valid = True
    if expected is None:
        try:
            valid = bool(profile.ref.valid_input(inp))
        except Exception:
            valid = False
        expected = profile.ref.solve(inp) if valid else None
    res = sandbox.run_binary(binary, inp, profile.time_limit, profile.mem_mb)
    got = res["stdout"] if res["status"] == "ok" else describe(res)
    stderr = first_line(res["stderr"])
    passed = (expected is not None and res["status"] == "ok"
              and norm(res["stdout"], profile.compare) == norm(expected, profile.compare))
    why = "" if passed or expected is None else explain_failure(profile.ref, inp, expected, got, stderr)
    return {"input": inp, "expected": expected, "got": got, "status": res["status"],
            "passed": passed, "valid": valid, "why": why, "stderr": stderr}


def run_all(profile, binary, cases=None):
    return [{**c, **check_case(profile, binary, c["input"], c["expected"])}
            for c in (load_cases(profile) if cases is None else cases)]


def matching_profiles(binary, root, exclude_reference, time_limit=1.0, mem_mb=64):
    """Profiles (other than the one graded with) whose sample + general inputs the binary solves.
    Used to flag a submission graded with the wrong profile."""
    hits = []
    exclude = (Path(root) / exclude_reference).resolve()
    for name in list_profiles(root):
        try:
            prof = load_profile(name, root)
            if (prof.root / prof.reference).resolve() == exclude:
                continue
            ref = prof.ref
            probes = [ref.SAMPLE_INPUT] + [i for i, _ in (ref.general_cases() if hasattr(ref, "general_cases") else [])][:4]
        except Exception:  # a broken profile must not sink a grading run
            continue
        ok = True
        for inp in probes:
            r = sandbox.run_binary(binary, inp, time_limit, mem_mb)
            if r["status"] != "ok" or norm(r["stdout"]) != norm(ref.solve(inp)):
                ok = False
                break
        if ok:
            hits.append(name)
    return hits


# ----------------------------------------------------------------------------- scaffolding
def scaffold(name, root=ROOT, base="add"):
    """Create problems/<name>.py (from problems/_template.py) and profile/<name>.json (from the
    `base` profile). Returns the two paths."""
    root = Path(root)
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise ProfileError("profile names use lower-case letters, digits and '_' (e.g. 'divide', 'gcd_two')")
    py, js = root / "problems" / f"{name}.py", root / PROFILE_DIR / f"{name}.json"
    for p in (py, js):
        if p.exists():
            raise ProfileError(f"{p.relative_to(root)} already exists")
    template = (root / "problems" / "_template.py").read_text(encoding="utf-8")
    rules = json.loads(profile_path(base, root).read_text(encoding="utf-8"))
    rules["problem"] = {"id": name,
                        "statement": "TODO: describe the exact input and output, the limits and the sample.",
                        "reference": f"problems/{name}.py", "tests_dir": f"tests/{name}/"}
    rules["testgen"] = with_defaults(TESTGEN_PARAMS, {})
    for m in rules["metrics"]:
        if m["analyzer"] == "edge_cases":
            m["params"]["cases"] = []
        elif m["analyzer"] == "originality":
            m["params"]["corpus_dirs"] = [f"submissions/{name}/"]
        elif m["analyzer"] == "complexity":
            m["params"].update(required="O(1)", sizes=[1, 10, 100])
    py.write_text(template.replace("__NAME__", name), encoding="utf-8")
    js.parent.mkdir(exist_ok=True)
    js.write_text(json.dumps(rules, indent=2) + "\n", encoding="utf-8")
    (root / "submissions" / name).mkdir(parents=True, exist_ok=True)
    return py, js


# ----------------------------------------------------------------------------- command line
def _short(s, n=26):
    if s is None:
        return "(n/a)"
    r = repr(s.rstrip("\n")) if s.strip() else "(empty)"
    if len(r) <= n:
        return r
    tail = f"...' [{len(s)} ch]"
    return r[:max(4, n - len(tail))] + tail


def _decode(text, raw=False):
    """Command-line input: "\\n", "\\t", "\\r" become real characters; a final newline is added."""
    for esc, ch in (("\\n", "\n"), ("\\t", "\t"), ("\\r", "\r")):
        text = text.replace(esc, ch)
    return text if raw or text.endswith("\n") else text + "\n"


def _llm_for(profile, enabled):
    if not enabled or not profile.settings["llm_cases"]:
        return None
    from llm import OllamaClient
    return OllamaClient(profile.rules.get("llm", {}), cache_dir=profile.root / ".cache" / "llm")


def _print_cases(profile, cases):
    print(f"{profile.tests_label}  ({len(cases)} cases, profile {profile.name}: {profile.label})")
    print(f"{'ID':<4}{'CATEGORY':<14}{'SOURCE':<10}{'INPUT':<32}{'EXPECTED':<24}NOTE")
    for c in cases:
        print(f"{c['id']:<4}{c['category'][:13]:<14}{c['source']:<10}{_short(c['input'], 30):<32}"
              f"{_short(c['expected'], 22):<24}{c['note']}")


def _print_detail(c):
    print(f"  INPUT:    {c['input']!r}")
    print(f"  EXPECTED: {c['expected']!r}" if c["expected"] is not None else
          "  EXPECTED: (not a legal input for this problem: valid_input() is False)")
    print(f"  GOT:      {c['got']!r}")
    if c.get("stderr"):
        print(f"  STDERR:   {c['stderr']}")
    if c.get("why"):
        print(f"  WHY:      {c['why']}")


def cmd_profiles(a):
    print(f"{'PROFILE':<14}{'PROBLEM ID':<24}{'REFERENCE':<26}TESTS")
    for name in list_profiles(a.root):
        try:
            p = load_profile(name, a.root)
            cases = load_cases(p)
            gen = sum(1 for c in cases if c["source"] == "generated")
            tests = f"{len(cases)} in {p.tests_label} ({gen} generated, {len(cases) - gen} hand-written/manual)" \
                if cases else f"none yet in {p.tests_label} (python testgen.py generate {name})"
            print(f"{name:<14}{p.rules['problem']['id']:<24}{p.reference:<26}{tests}")
        except (ProfileError, RulesError) as e:
            print(f"{name:<14}INVALID: {e}")
    return 0


def cmd_generate(a):
    names = list_profiles(a.root) if a.all else [a.profile]
    if not a.all and not a.profile:
        raise ProfileError("name a profile (e.g. multiply) or use --all")
    for name in names:
        p = load_profile(name, a.root)
        if a.all and p.has_tests() and not a.force:
            print(f"{p.name}: {p.tests_label} already has tests (skipped; --force regenerates)")
            continue
        if a.count is not None:
            p.rules.setdefault("testgen", {})["count"] = a.count
        if a.seed is not None:
            p.rules.setdefault("testgen", {})["seed"] = a.seed
        cases, info = generate(p, force=a.force, llm=_llm_for(p, not a.no_llm))
        print(f"{p.name}: wrote {len(cases)} test cases to {p.tests_label}")
        if info["unknown_categories"]:
            print(f"  note: categories not in the reference were ignored: {info['unknown_categories']}")
        if info["skipped_invalid"]:
            print(f"  note: {len(info['skipped_invalid'])} input(s) rejected by valid_input()")
        if info["llm"]:
            print(f"  LLM: {info['llm']}")
        if not a.all:
            _print_cases(p, cases)
    return 0


def cmd_show(a):
    p = load_profile(a.profile, a.root)
    cases = load_cases(p)
    if not cases:
        print(f"no tests in {p.tests_label} yet: python testgen.py generate {p.name}")
        return 1
    if a.case:
        c = next((c for c in cases if c["id"] == a.case), None)
        if not c:
            raise ProfileError(f"no case {a.case!r}")
        print(f"case {c['id']} [{c['category']}] ({c['source']}) {c['note']}")
        print(f"  INPUT:    {c['input']!r}\n  EXPECTED: {c['expected']!r}")
        return 0
    _print_cases(p, cases)
    return 0


def cmd_run(a):
    p = load_profile(a.profile, a.root)
    with tempfile.TemporaryDirectory(prefix="testgen_") as td:
        binary, msg = compile_program(p, a.program, td)
        print(f"compile {Path(a.program).name} ({p.compile_flags}): {'ok' if binary else 'FAILED'}")
        if msg:
            print("  " + msg.replace("\n", "\n  "))
        if not binary:
            return 2
        if a.input is not None:
            r = check_case(p, binary, _decode(a.input, a.raw))
            verdict = "PASS" if r["passed"] else ("RAN (no expected output)" if r["expected"] is None else "FAIL")
            print(f"your input -> {verdict}")
            _print_detail(r)
            return 0 if r["passed"] else 1
        cases = load_cases(p)
        if not cases:
            print(f"no tests in {p.tests_label} yet: python testgen.py generate {p.name}")
            return 1
        if a.case:
            cases = [c for c in cases if c["id"] == a.case]
            if not cases:
                raise ProfileError(f"no case {a.case!r}")
        results = run_all(p, binary, cases)
        if a.case:
            r = results[0]
            print(f"case {r['id']} [{r['category']}] {r['note']} -> {'PASS' if r['passed'] else 'FAIL'}")
            _print_detail(r)
            return 0 if r["passed"] else 1
        print(f"{'ID':<4}{'CATEGORY':<14}{'RESULT':<8}{'INPUT':<32}{'EXPECTED':<24}GOT")
        for r in results:
            print(f"{r['id']:<4}{r['category'][:13]:<14}{'PASS' if r['passed'] else 'FAIL':<8}"
                  f"{_short(r['input'], 30):<32}{_short(r['expected'], 22):<24}{_short(r['got'], 30)}")
        n = sum(r["passed"] for r in results)
        print(f"\n{n}/{len(results)} cases pass.")
        failed = [r for r in results if not r["passed"]]
        if failed:
            print(f"First failure, case {failed[0]['id']}:")
            _print_detail(failed[0])
            print(f"Details of any case: python testgen.py run {p.name} {a.program} --case <ID>")
        return 0 if not failed else 1


def cmd_add(a):
    p = load_profile(a.profile, a.root)
    c = add_case(p, _decode(a.input, a.raw), a.category, a.note)
    print(f"added case {c['id']} to {p.tests_label}: input {c['input']!r} -> expected {c['expected']!r}")
    return 0


def cmd_remove(a):
    p = load_profile(a.profile, a.root)
    remove_case(p, a.case)
    print(f"removed case {a.case} from {p.tests_label}")
    return 0


def cmd_refresh(a):
    p = load_profile(a.profile, a.root)
    changed, invalid = refresh(p)
    print(f"{p.tests_label}: {len(changed)} expected output(s) recomputed {changed or ''}".rstrip())
    if invalid:
        print(f"  WARNING: cases {invalid} are not legal inputs (valid_input() is False); left unchanged")
    return 1 if invalid else 0


def cmd_new(a):
    py, js = scaffold(a.name, a.root, a.base)
    print(f"created {py.relative_to(a.root)} and {js.relative_to(a.root)}")
    print(f"next: fill in {py.relative_to(a.root)} and the statement in {js.relative_to(a.root)}, then\n"
          f"      python testgen.py generate {a.name} && python testgen.py show {a.name}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="AutoGrader problem profiles and test-case generator")
    ap.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("profiles", help="list every profile and its tests").set_defaults(fn=cmd_profiles)

    g = sub.add_parser("generate", help="build tests/<name>/ from the reference")
    g.add_argument("profile", nargs="?", help="profile name (multiply) or a rules file path")
    g.add_argument("--all", action="store_true", help="every profile without tests (with --force: all)")
    g.add_argument("--force", action="store_true", help="regenerate; hand-written/manual cases are kept")
    g.add_argument("--count", type=int, help="override testgen.count")
    g.add_argument("--seed", type=int, help="override testgen.seed")
    g.add_argument("--no-llm", action="store_true", help="ignore testgen.llm_cases")
    g.set_defaults(fn=cmd_generate)

    s = sub.add_parser("show", help="list the cases of a profile")
    s.add_argument("profile")
    s.add_argument("--case", help="show one case in full")
    s.set_defaults(fn=cmd_show)

    r = sub.add_parser("run", help="run a C program on the cases (or on your own input)")
    r.add_argument("profile")
    r.add_argument("program", help="the .c file to test")
    r.add_argument("--case", help="run only this case, with full detail")
    r.add_argument("--input", help='your own stdin, e.g. "3 4" or "5\\n1 2 3 4 5" (\\n = new line)')
    r.add_argument("--raw", action="store_true", help="do not append a trailing newline to --input")
    r.set_defaults(fn=cmd_run)

    ad = sub.add_parser("add", help="add a hand-made case (expected output from the reference)")
    ad.add_argument("profile")
    ad.add_argument("--input", required=True)
    ad.add_argument("--category", default="manual")
    ad.add_argument("--note", default="")
    ad.add_argument("--raw", action="store_true", help="do not append a trailing newline")
    ad.set_defaults(fn=cmd_add)

    rm = sub.add_parser("remove", help="delete one case")
    rm.add_argument("profile")
    rm.add_argument("case")
    rm.set_defaults(fn=cmd_remove)

    rf = sub.add_parser("refresh", help="recompute every NN.out from the reference")
    rf.add_argument("profile")
    rf.set_defaults(fn=cmd_refresh)

    n = sub.add_parser("new", help="scaffold problems/<name>.py and profile/<name>.json")
    n.add_argument("name")
    n.add_argument("--base", default="add", help="profile to copy limits and metrics from")
    n.set_defaults(fn=cmd_new)

    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except RulesError as e:
        print("rules error:\n  - " + "\n  - ".join(e.errors), file=sys.stderr)
        return 2
    except (ProfileError, NotImplementedError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
