# report.py - writes validation_report.txt (written up by Hifsa Khattak).
# Part 1: the validator on all 50 cases. Part 2: every valid test copy must PASS and every
# broken copy must be rejected for the rule in manifest.txt. Part 3: the generator is run
# again with seed 65 and the fingerprints are compared, to prove the data is reproducible.

"""Write validation_report.txt.

    python validator/report.py cases.xlsx validation_report.txt

Part 1  the validator on cases.xlsx (every case, the variety rules, a summary by category).
Part 2  the validator on every workbook in validator/tests/: valid copies must PASS,
        broken copies must be rejected for every rule named in tests/manifest.txt.
Part 3  reproducibility: the generator is run again with the same seed into a
        temporary file and the content fingerprints of the two workbooks are compared.
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from fingerprint import fingerprint  # noqa: E402


def run(args):
    p = subprocess.run([sys.executable] + args, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).rstrip()


def main():
    book = sys.argv[1] if len(sys.argv) > 1 else "cases.xlsx"
    out = sys.argv[2] if len(sys.argv) > 2 else "validation_report.txt"
    validate = os.path.join(HERE, "validate.py")
    bar = "=" * 78
    lines = ["LIFELINE - Iteration 1 - validation report", bar, ""]

    # ---------------- part 1
    lines += [f"PART 1. Validator on {os.path.basename(book)}", "-" * 78]
    code, text = run([validate, book])
    lines.append(text)
    part1_ok = code == 0
    lines += ["", f"Part 1 verdict: {'PASS - all 50 cases and all workbook checks pass' if part1_ok else 'FAIL'}", ""]

    # ---------------- part 2
    lines += [bar, "PART 2. Validator on the test copies in validator/tests/",
              "Valid copies must PASS. Broken copies must FAIL, and the failure must include",
              "every rule listed for that copy.", "-" * 78]
    with open(os.path.join(HERE, "tests", "manifest.txt"), encoding="utf-8") as fh:
        manifest = [l.rstrip("\n").split("|") for l in fh if l.strip() and not l.startswith("#")]
    summary, part2_ok = [], True
    for fname, expect, why in manifest:
        code, text = run([validate, os.path.join(HERE, "tests", fname), "--partial"])
        if expect == "PASS":
            ok = code == 0
            verdict = "PASS (accepted, as expected)" if ok else "UNEXPECTED FAILURE"
        else:
            tags = expect.split(",")
            missing = [t for t in tags if f"[{t}]" not in text]
            ok = code != 0 and not missing
            verdict = f"REJECTED for {expect} (as expected)" if ok else \
                f"NOT REJECTED for {','.join(missing) or expect}"
        part2_ok &= ok
        summary.append(f"  {fname:<48} {verdict}")
        lines += [f"{fname}", f"  what was changed : {why}", f"  must be caught by: {expect}",
                  "  validator output:"]
        lines += ["    " + l for l in text.splitlines()]
        lines += [f"  => {verdict}", ""]
    lines += ["Test summary:"] + summary + \
        ["", f"Part 2 verdict: {'every valid copy accepted, every broken copy rejected' if part2_ok else 'PROBLEMS'}", ""]

    # ---------------- part 3
    lines += [bar, "PART 3. Reproducibility", "-" * 78]
    from openpyxl import load_workbook
    wb = load_workbook(book, read_only=True)
    seed = next(wb["cases"].iter_rows(min_row=2, max_row=2, values_only=True))[1]
    wb.close()
    with tempfile.TemporaryDirectory() as tmp:
        again = os.path.join(tmp, "again.xlsx")
        code, _ = run([os.path.join(ROOT, "generator", "generate.py"), "--seed", str(seed), "--out", again])
        f1, f2 = fingerprint(book), fingerprint(again) if code == 0 else "generator failed"
    part3_ok = f1 == f2
    lines += [f"Generator run again with --seed {seed} into a temporary file.",
              f"  fingerprint of {os.path.basename(book)}: {f1}",
              f"  fingerprint of the new run : {f2}",
              f"Part 3 verdict: {'IDENTICAL data - the workbook is reproducible' if part3_ok else 'DIFFERENT'}", ""]

    all_ok = part1_ok and part2_ok and part3_ok
    lines += [bar, f"OVERALL: {'ALL CHECKS BEHAVE AS EXPECTED' if all_ok else 'PROBLEMS FOUND'}"]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(summary))
    print("reproducible:", part3_ok)
    print("OVERALL:", "OK" if all_ok else "PROBLEMS")
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
