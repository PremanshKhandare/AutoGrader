"""AutoGrader web front end (Streamlit).

    streamlit run main.py            # then open http://localhost:8501

The page only collects input and shows output; all grading is done by coordinator.grade().
"""
from __future__ import annotations

import csv
import io
import json
import tempfile
from pathlib import Path

import streamlit as st

import sandbox
import testgen
from check_rules import RulesError, validate_rules, with_defaults  # noqa: F401
from coordinator import ROOT, grade
from llm import OllamaClient

PROFILE_AUTO = "Auto: match the file name"
PROFILE_DEFAULT = "rules.json (default)"
PROFILE_OTHER = "Other rules file..."

st.set_page_config(page_title="AutoGrader", page_icon="🧪", layout="wide")


# ----------------------------------------------------------------------------- helpers
def read_rules_file(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as e:
        return f"// could not read {path}: {e}"


def ollama_status(rules_path, force=False):
    """Cached (ok, message) for the Ollama server named in the rules file."""
    key = f"ollama::{rules_path}"
    if force or key not in st.session_state:
        try:
            cfg = json.loads(read_rules_file(rules_path)).get("llm", {})
        except json.JSONDecodeError:
            cfg = {}
        st.session_state[key] = OllamaClient(cfg).status(refresh=True)
    return st.session_state[key]


def list_sources():
    files = []
    for folder in ("submissions", "samples", "uploads"):
        files += sorted((ROOT / folder).rglob("*.c"))
    return files


def rel(path):
    try:
        return Path(path).resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return Path(path).name


def rules_for(target):
    """The rules file grade() will use for `target` (sidebar choice, or detected from the name)."""
    if rules_path is not None or target is None:
        return rules_path, None
    path, how = testgen.resolve_rules(target, ROOT)
    return path, how


def save_upload(name, data):
    up = ROOT / "uploads"
    up.mkdir(exist_ok=True)
    path = up / Path(name).name  # strip any directory part
    path.write_bytes(data if isinstance(data, bytes) else data.encode())
    return path


def metric_rows(report):
    rows = []
    for m in report["metrics"]:
        pts = "n/a" if m["status"] in ("skipped_tool_missing", "analyzer_error") else \
            f"{m['contribution']:.1f} / {m['effective_weight'] * 100:.0f}"
        rows.append({"Metric": m["name"], "Weight %": round(m["weight"] * 100), "Points": pts,
                     "Status": m["status"], "Note": m["feedback"]})
    return rows


def show_report(report):
    if report.get("profile"):
        st.caption(f"Graded with **{report['profile']}**")
    c1, c2, c3 = st.columns(3)
    c1.metric("Overall grade", f"{report['grade']:.1f} / 100")
    c2.metric("Report", "PARTIAL" if report["partial"] else "complete")
    c3.metric("Local LLM", report["llm"]["model"] if report["llm"]["enabled"] else "not used")
    for fl in report["flags"]:
        st.warning(f"FLAG: {fl}")
    fp = report["first_pass"]
    st.caption(f"First pass: compiled={fp['compiled']}, smoke run={fp['smoke_status']}, "
               f"suspected_infinite_loop={fp['suspected_infinite_loop']}, "
               f"static sanity={fp['static_sanity']}")
    st.subheader("Metrics")
    st.dataframe(metric_rows(report), hide_index=True)
    st.bar_chart({m["name"]: m["contribution"] for m in report["metrics"]})

    if report["counterexamples"]:
        st.subheader("Where the program fails")
        shown = 0
        seen = set()
        for c in report["counterexamples"]:
            key = (c["category"].split(":")[0], c["why"][:40])
            if key in seen:
                continue
            seen.add(key)
            shown += 1
            with st.expander(f"[{c['category']}]  input {c['input'].strip()!r}", expanded=shown <= 2):
                st.write("**Input**");    st.code(repr(c["input"]), language="text")
                st.write("**Expected**"); st.code(repr(c["expected"]), language="text")
                st.write("**Got**");      st.code(repr(c["got"]), language="text")
                st.info(c["why"])
        st.caption(f"{len(report['counterexamples'])} failing input(s) found in total.")
    if report["suggestions"]:
        st.subheader("Suggestions")
        for s in report["suggestions"]:
            st.markdown(f"- {s}")
    if report.get("llm_summary"):
        st.subheader("Tutor summary")
        st.caption(f"Written by local model {report['llm_summary']['model']}; it does not affect the grade.")
        st.write(report["llm_summary"]["text"])

    with st.expander("Evidence per metric (JSON)"):
        for m in report["metrics"]:
            st.markdown(f"**{m['name']}** ({m['analyzer']})")
            st.json(m["evidence"], expanded=False)
    with st.expander("What the agent did (log)"):
        st.code("\n".join(report["agent_log"]), language="text")
    ul = report.get("usefulness_limitations")
    if ul:
        with st.expander("Usefulness and limitations of this evaluation"):
            st.markdown("**Useful for**")
            for u in ul["usefulness"]:
                st.markdown(f"- **{u['use_case']}**: {u['example']} *{u['benefit']}*")
            st.markdown("**Limitations**")
            for u in ul["limitations"]:
                st.markdown(f"- **{u['limitation']}**: {u['example']} *Mitigation: {u['mitigation']}*")

    stem = Path(report["submission"]).stem
    txt = (ROOT / "reports" / f"{stem}.txt")
    d1, d2 = st.columns(2)
    d1.download_button("Download JSON report", json.dumps(report, indent=2, default=str),
                       file_name=f"{stem}.json", mime="application/json")
    if txt.exists():
        d2.download_button("Download text report", txt.read_text(), file_name=f"{stem}.txt")


# ----------------------------------------------------------------------------- sidebar
st.sidebar.title("AutoGrader")
_profiles = testgen.list_profiles(ROOT)
profile_choice = st.sidebar.selectbox(
    "Problem profile", [PROFILE_AUTO] + _profiles + [PROFILE_DEFAULT, PROFILE_OTHER],
    help="Each profile is profile/<name>.json (rules) + problems/<name>.py (reference). "
         "Auto picks the profile whose name matches the file: multiply_v2.c -> multiply.")
if profile_choice == PROFILE_AUTO:
    rules_path = None                     # decided per file by testgen.resolve_rules
elif profile_choice == PROFILE_DEFAULT:
    rules_path = ROOT / "rules.json"
elif profile_choice == PROFILE_OTHER:
    rules_path = ROOT / st.sidebar.text_input("Rules file", "rules.json")
else:
    rules_path = ROOT / "profile" / f"{profile_choice}.json"
settings_path = rules_path or ROOT / "rules.json"   # LLM settings / editor default
use_llm = st.sidebar.checkbox("Use local LLM (Ollama)", value=True,
                              help="Readability review, extra edge cases, LLM-copy check, tutor summary.")
ok, msg = ollama_status(settings_path)
if st.sidebar.button("Re-check Ollama"):
    ok, msg = ollama_status(settings_path, force=True)
(st.sidebar.success if ok else st.sidebar.warning)(msg)
if not ok:
    st.sidebar.caption("Without Ollama the agent still grades; readability uses a heuristic and the "
                       "report is flagged.")
if not sandbox.SUPPORTED:
    st.sidebar.error(sandbox.UNSUPPORTED_MSG)

tab_grade, tab_tests, tab_batch, tab_rules, tab_about = st.tabs(
    ["Grade one", "Test cases", "Batch", "Rules editor", "How it works"])

# ----------------------------------------------------------------------------- grade one
with tab_grade:
    st.header("Grade a submission")
    mode = st.radio("Source", ["Pick a file", "Upload a .c file", "Paste code"], horizontal=True)
    target = None
    if mode == "Pick a file":
        options = list_sources()
        choice = st.selectbox("File", options, format_func=rel) if options else None
        target = choice
        if choice:
            with st.expander("Show source"):
                st.code(choice.read_text(), language="c")
    elif mode == "Upload a .c file":
        up = st.file_uploader("C source file", type=["c"])
        if up is not None:
            target = save_upload(up.name, up.getvalue())
    else:
        code = st.text_area("C code", height=260, value="#include <stdio.h>\n\nint main(void) {\n    return 0;\n}\n")
        if code.strip():
            target = save_upload("pasted.c", code)

    if target is not None:
        _rp, _how = rules_for(target)
        st.caption(f"Will be graded with **{rel(_rp)}**" + (f" ({_how})" if _how else ""))
    if st.button("Run grading", type="primary", disabled=target is None or not sandbox.SUPPORTED):
        log_box = st.empty()
        lines = []

        def on_event(e):
            lines.append(f"{e['stage']:<10} {e['message']}")
            log_box.code("\n".join(lines), language="text")

        try:
            with st.spinner("The agent is working..."):
                st.session_state["report"] = grade(target, rules_path, ROOT / "reports",
                                                   progress=on_event, use_llm=use_llm)
            log_box.empty()
        except RulesError as e:
            st.session_state.pop("report", None)
            st.error("The rules file is invalid:")
            for err in e.errors:
                st.write(f"- {err}")
        except Exception as e:  # show the problem instead of a stack trace page
            st.session_state.pop("report", None)
            st.error(f"{type(e).__name__}: {e}")
    if "report" in st.session_state:
        show_report(st.session_state["report"])

# ----------------------------------------------------------------------------- test cases
def _show_text(label, text, col=None):
    (col or st).write(f"**{label}**")
    (col or st).code("(not a legal input)" if text is None else repr(text), language="text")


def _short(text, n=40):
    r = repr(text.rstrip("\n")) if text and text.strip() else "(empty)"
    return r if len(r) <= n else r[:n - 12] + f"...' [{len(text)} ch]"


def _binary_for(prof, program):
    """Compile `program` with the profile's flags once per (file, mtime, flags); None if it fails."""
    work = st.session_state.setdefault("tc_workdir", tempfile.mkdtemp(prefix="ag_ui_"))
    key = (str(program), program.stat().st_mtime_ns, prof.compile_flags)
    cache = st.session_state.setdefault("tc_binaries", {})
    if key not in cache:
        sub = Path(tempfile.mkdtemp(dir=work))
        cache[key] = testgen.compile_program(prof, program, sub)
    return cache[key]


with tab_tests:
    st.header("Test cases per problem")
    st.caption("Cases are generated from the problem's trusted reference (problems/<name>.py): sample input, "
               "ordinary inputs, one input per corner-case category, then seeded random inputs. Expected outputs "
               "always come from the reference's solve(). Run any case on a program to check it by hand.")
    if not _profiles:
        st.info("No profiles in profile/ yet. Create one with:  python testgen.py new <name>")
    else:
        pname = st.selectbox("Profile", _profiles,
                             index=_profiles.index(profile_choice) if profile_choice in _profiles else 0,
                             key="tc_profile")
        prof = None
        try:
            prof = testgen.load_profile(pname, ROOT)
            _ = prof.ref  # import the reference now so a broken one is reported here (bare expressions are rendered by Streamlit)
        except Exception as e:  # rules error, missing reference function, NotImplementedError ...
            msg = "; ".join(e.errors) if isinstance(e, RulesError) else f"{type(e).__name__}: {e}"
            st.error(f"Profile {pname} cannot be used: {msg}")
            prof = None
    if _profiles and prof is not None:
        st.markdown(f"**Problem:** {prof.statement}")
        st.caption(f"rules {prof.label} · reference {prof.reference} · tests in {prof.tests_label}")
        cases = testgen.load_cases(prof)
        res_key = f"tc_results::{pname}"
        results = st.session_state.setdefault(res_key, {})

        with st.expander("Generate test cases", expanded=not cases):
            s = prof.settings
            g1, g2, g3 = st.columns(3)
            count = g1.number_input("Number of cases", 1, 500, int(s["count"]), key=f"tc_count_{pname}")
            per_cat = g2.number_input("Inputs per corner-case category", 0, 50, int(s["per_category"]),
                                      key=f"tc_per_{pname}")
            seed = g3.number_input("Random seed", value=int(s["seed"]), step=1, key=f"tc_seed_{pname}")
            manual = sum(1 for c in cases if c["source"] != "generated")
            force = st.checkbox(f"Replace the {len(cases) - manual} generated case(s) "
                                f"(the {manual} hand-written / manual case(s) are kept)",
                                key=f"tc_force_{pname}") if cases else True
            st.caption("These settings apply to this run; to make them permanent edit the \"testgen\" "
                       "section of the profile in the Rules editor.")
            if st.button("Generate", type="primary", disabled=not force, key=f"tc_gen_{pname}"):
                prof.rules["testgen"] = {**(prof.rules.get("testgen") or {}), "count": int(count),
                                         "per_category": int(per_cat), "seed": int(seed)}
                try:
                    new, info = testgen.generate(prof, force=bool(cases), llm=testgen._llm_for(prof, use_llm))
                    st.session_state[res_key] = {}
                    st.session_state["tc_flash"] = f"Wrote {len(new)} test cases to {prof.tests_label}."
                    st.rerun()
                except (testgen.ProfileError, NotImplementedError) as e:
                    st.error(str(e))
        if st.session_state.get("tc_flash"):
            st.success(st.session_state.pop("tc_flash"))

        st.subheader("Program to check")
        src_mode = st.radio("Program", ["Pick a file", "Upload a .c file"], horizontal=True, key="tc_src_mode",
                            label_visibility="collapsed")
        program = None
        if src_mode == "Pick a file":
            files = list_sources()
            files.sort(key=lambda f: (testgen.detect_profile(f, ROOT) != pname, rel(f)))  # this problem first
            program = st.selectbox("File", files, format_func=rel, key=f"tc_file_{pname}") if files else None
        else:
            up = st.file_uploader("C source file", type=["c"], key="tc_upload")
            if up is not None:
                program = save_upload(up.name, up.getvalue())
        binary = None
        if program is not None and sandbox.SUPPORTED:
            binary, cmsg = _binary_for(prof, Path(program))
            if binary is None:
                st.error(f"{Path(program).name} does not compile with {prof.compile_flags}")
                st.code(cmsg or "(no compiler output)", language="text")
            elif testgen.detect_profile(program, ROOT) not in (None, pname):
                st.warning(f"{Path(program).name} looks like it belongs to profile "
                           f"'{testgen.detect_profile(program, ROOT)}', not '{pname}'.")
        prog_key = str(program)
        if results.get("_program") != prog_key:  # results belong to one program
            results.clear()
            results["_program"] = prog_key

        st.subheader(f"{len(cases)} case(s) in {prof.tests_label}")
        if not cases:
            st.info("No test cases yet: use Generate above, or save your own input below.")
        else:
            b1, b2, _ = st.columns([1, 1.4, 2])
            if b1.button("Run all cases", type="primary", disabled=binary is None, key=f"tc_runall_{pname}"):
                for r in testgen.run_all(prof, binary, cases):
                    results[r["id"]] = r
            if b2.button("Recompute expected outputs", key=f"tc_refresh_{pname}",
                         help="After editing NN.in files by hand: rewrite every NN.out from the reference."):
                changed, invalid = testgen.refresh(prof)
                results.clear()
                st.session_state["tc_flash"] = (f"{len(changed)} expected output(s) recomputed."
                                                + (f" Not legal inputs: {invalid}" if invalid else ""))
                st.rerun()
            done = [results[c["id"]] for c in cases if c["id"] in results]
            if done:
                n_pass = sum(r["passed"] for r in done)
                st.metric("Passing", f"{n_pass} / {len(done)}")
            st.dataframe([{"ID": c["id"], "Category": c["category"], "Source": c["source"],
                           "Input": _short(c["input"]), "Expected": _short(c["expected"] or "", 30),
                           "Result": ("PASS" if results[c["id"]]["passed"] else "FAIL") if c["id"] in results else "",
                           "Got": _short(results[c["id"]]["got"], 30) if c["id"] in results else "",
                           "Note": c["note"]} for c in cases], hide_index=True)

            for c in cases:
                r = results.get(c["id"])
                mark = "" if r is None else ("  :green[**PASS**]" if r["passed"] else "  :red[**FAIL**]")
                with st.expander(f"{c['id']}  [{c['category']}]  {_short(c['input'], 34)}{mark}"):
                    st.caption(f"{c['note'] or 'no note'} · source: {c['source']}")
                    k1, k2, k3 = st.columns(3)
                    _show_text("Input", c["input"], k1)
                    _show_text("Expected", c["expected"], k2)
                    if r:
                        _show_text("Got", r["got"], k3)
                    if r and r["why"]:
                        st.info(r["why"])
                    if r and r.get("stderr"):
                        st.caption(f"stderr: {r['stderr']}")
                    a1, a2, _ = st.columns([1, 1, 3])
                    if a1.button("Run this case", disabled=binary is None, key=f"tc_run_{pname}_{c['id']}"):
                        results[c["id"]] = {**c, **testgen.check_case(prof, binary, c["input"], c["expected"])}
                        st.rerun()
                    if a2.button("Delete case", key=f"tc_del_{pname}_{c['id']}"):
                        testgen.remove_case(prof, c["id"])
                        results.pop(c["id"], None)
                        st.rerun()

        st.subheader("Try your own input")
        custom = st.text_area("stdin (exactly what the program reads)", value=prof.ref.SAMPLE_INPUT,
                              height=110, key=f"tc_custom_{pname}")
        add_nl = st.checkbox("Add a trailing newline if missing", value=True, key=f"tc_nl_{pname}")
        inp = custom if (not add_nl or custom.endswith("\n")) else custom + "\n"
        try:
            legal = bool(prof.ref.valid_input(inp))
        except Exception:
            legal = False
        if not legal:
            st.warning("Not a legal input for this problem (the reference's valid_input() rejects it), so there "
                       "is no expected output. You can still run it to see what the program does.")
        note = st.text_input("Note for the saved case (optional)", key=f"tc_note_{pname}")
        c1, c2, _ = st.columns([1, 1, 3])
        run_custom = c1.button("Run on this input", disabled=binary is None, key=f"tc_runc_{pname}")
        if c2.button("Save as a test case", disabled=not legal, key=f"tc_save_{pname}"):
            try:
                case = testgen.add_case(prof, inp, "manual", note)
                st.session_state["tc_flash"] = f"Saved as case {case['id']} (expected {case['expected']!r})."
                st.rerun()
            except testgen.ProfileError as e:
                st.error(str(e))
        if run_custom:
            r = testgen.check_case(prof, binary, inp)
            verdict = "PASS" if r["passed"] else ("ran (no expected output)" if r["expected"] is None else "FAIL")
            (st.success if r["passed"] else st.error if r["expected"] is not None else st.info)(verdict)
            k1, k2, k3 = st.columns(3)
            _show_text("Input", inp, k1)
            _show_text("Expected", r["expected"], k2)
            _show_text("Got", r["got"], k3)
            if r["why"]:
                st.info(r["why"])
        elif legal:
            st.caption(f"Expected output from the reference: {prof.ref.solve(inp)!r}")

# ----------------------------------------------------------------------------- batch
with tab_batch:
    st.header("Grade many submissions")
    files = list_sources()
    picked = st.multiselect("Files", files, default=[f for f in files if "submissions" in f.parts],
                            format_func=rel)
    if rules_path is None:
        st.caption("Profile: auto, chosen per file from its name (pick one in the sidebar to force it).")
    if st.button("Grade all selected", disabled=not picked or not sandbox.SUPPORTED):
        bar, rows = st.progress(0.0), []
        try:
            for i, f in enumerate(picked, 1):
                r = grade(f, rules_path, ROOT / "reports", use_llm=use_llm)
                rows.append({"submission": rel(f), "profile": r["profile"], "grade": r["grade"],
                             "partial": r["partial"], "flags": "; ".join(r["flags"])})
                bar.progress(i / len(picked))
            st.session_state["batch"] = rows
        except RulesError as e:
            st.error("The rules file is invalid: " + "; ".join(e.errors))
    if st.session_state.get("batch"):
        st.dataframe(st.session_state["batch"], hide_index=True)
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(st.session_state["batch"][0]))
        w.writeheader()
        w.writerows(st.session_state["batch"])
        st.download_button("Download CSV", buf.getvalue(), file_name="grades.csv", mime="text/csv")
        st.caption("Full per-student reports are in the reports/ folder.")

# ----------------------------------------------------------------------------- rules editor
with tab_rules:
    st.header("Rules editor")
    st.caption("Metrics, weights, thresholds and LLM settings live in this JSON file. Weights must sum to 1.00.")
    _files = ["rules.json"] + [f"profile/{n}.json" for n in _profiles]
    _cur = rel(settings_path)
    rules_name = st.selectbox("File to edit", _files if _cur in _files else _files + [_cur],
                              index=(_files.index(_cur) if _cur in _files else len(_files)))
    edit_path = ROOT / rules_name
    key = f"rules_text::{edit_path}"
    if key not in st.session_state:
        st.session_state[key] = read_rules_file(edit_path)
    text = st.text_area(rules_name, key=key, height=480)
    b1, b2, _ = st.columns([1, 1, 4])
    check = b1.button("Validate")
    save = b2.button("Save")
    if check or save:
        try:
            parsed = json.loads(text)
            errors, warnings = validate_rules(parsed, ROOT)
        except json.JSONDecodeError as e:
            parsed, errors, warnings = None, [f"not valid JSON: {e}"], []
        for err in errors:
            st.error(err)
        for w_ in warnings:
            st.warning(w_)
        if not errors:
            total = sum(m["weight"] for m in parsed["metrics"] if m.get("enabled", True))
            st.success(f"Rules are valid. {len(parsed['metrics'])} metrics, weights sum to {total:.2f}.")
            if save:
                edit_path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")  # keep the instructor's formatting
                st.session_state.pop(f"ollama::{edit_path}", None)
                st.success(f"Saved to {rules_name}.")
        elif save:
            st.error("Not saved: fix the errors above first.")

# ----------------------------------------------------------------------------- about
with tab_about:
    st.header("How the agent works")
    st.markdown("""
0. **Profile** - each problem is `profile/<name>.json` (rules) + `problems/<name>.py` (trusted reference).
   The profile is picked in the sidebar or matched from the file name (`multiply_v2.c` -> `multiply`).
   Missing tests are generated from the reference (see the *Test cases* tab or `python testgen.py`).
1. **Rules check** - `check_rules.py` validates the profile (weights sum to 1, known analyzers, parameter types).
2. **First pass (sanity check)** - compile with gcc, smoke-run the sample input under time and memory limits,
   check there is a `main`, a reader and a writer. A hang sets `suspected_infinite_loop` and execution-based
   analyzers are skipped (partial report).
3. **Dispatch** - one analyzer per metric: correctness, syntax, structure, modularity, logical (edge cases),
   complexity, memory safety, readability, originality.
4. **Collation** - weighted sum, counter-examples with expected output and explanation, suggestions,
   JSON report for machines and text report for students. If correctness is below 50% and the program
   solves another profile's samples, the report is flagged `possible_wrong_profile`.

**Reproducibility:** fixed seeds, instruction counts instead of wall-clock time, LLM at temperature 0 with a
fixed seed and an on-disk cache, no timestamps in reports.
""")
    st.markdown("**Analyzers available:** " + ", ".join(sorted(__import__("analyzers").REGISTRY)))
