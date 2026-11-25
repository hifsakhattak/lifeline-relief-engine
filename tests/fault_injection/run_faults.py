"""Run the whole test suite once without faults and once per deliberate fault.
The clean run must pass and every faulty run must fail. Writes
results/fault_injection.txt.

    python tests/fault_injection/run_faults.py
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))
from faults import FAULTS  # noqa: E402


def run(fault):
    env = dict(os.environ)
    env.pop("LIFELINE_FAULT", None)
    if fault:
        env["LIFELINE_FAULT"] = fault
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        os.path.join(ROOT, "tests")], cwd=ROOT, env=env, capture_output=True, text=True)
    summary = (p.stdout.strip().splitlines() or ["(no output)"])[-1]
    failed = re.findall(r"^FAILED (\S+)", p.stdout, re.M)
    return p.returncode, summary, failed


def main():
    lines = ["Fault-injection tests (Section 7.2)", "=" * 70, ""]
    ok_all = True
    code, summary, _ = run(None)
    clean_ok = code == 0
    ok_all &= clean_ok
    lines += [f"Without faults: {summary}  -> {'PASS (as expected)' if clean_ok else 'UNEXPECTED FAILURE'}", ""]
    for name, what in FAULTS.items():
        code, summary, failed = run(name)
        caught = code != 0 and failed
        ok_all &= bool(caught)
        lines.append(f"Fault {name}: {what}")
        lines.append(f"  suite result: {summary}")
        lines.append(f"  -> {'CAUGHT: the suite fails' if caught else 'NOT CAUGHT'}; failing tests:")
        lines += [f"     {t}" for t in failed[:8]]
        if len(failed) > 8:
            lines.append(f"     ... and {len(failed) - 8} more")
        lines.append("")
    lines.append(f"OVERALL: {'every fault is caught and the clean suite passes' if ok_all else 'PROBLEMS'}")
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    out = os.path.join(ROOT, "results", "fault_injection.txt")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    sys.exit(0 if ok_all else 1)


if __name__ == "__main__":
    main()
