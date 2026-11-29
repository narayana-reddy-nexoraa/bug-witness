"""Compare two checkout revisions with the same test from the demo head."""

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
ASSERTIONS = {
    "weak": "both taps return paid",
    "precise": "the ledger contains exactly one ₹500 charge for order-500",
}
CHARGE = ["order-500", 500]


def git(*args):
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, timeout=15
    )
    if result.returncode:
        detail = result.stderr.decode(errors="replace").strip()
        raise ValueError(f"git {args[0]} failed: {detail}")
    return result.stdout


def revision_source(revision):
    sha = git("rev-parse", "--verify", "--end-of-options",
              f"{revision}^{{commit}}").decode().strip()
    return sha, git("show", f"{sha}:checkout.py")


def run_test(test, source, mode):
    with TemporaryDirectory() as directory:
        path = Path(directory)
        (path / "checkout.py").write_bytes(source)
        (path / "witness_test.py").write_bytes(test)
        result = subprocess.run(
            [sys.executable, "-I", "-B", "witness_test.py", mode],
            cwd=path, capture_output=True, text=True, timeout=15,
        )
    if result.returncode not in (0, 10) or result.stderr:
        raise ValueError(f"test process exited {result.returncode}: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    if not isinstance(data, dict) or data.get("mode") != mode:
        raise ValueError("invalid test result")
    statuses, ledger = data.get("statuses"), data.get("ledger")
    if (not isinstance(statuses, list) or len(statuses) != 2
            or not all(isinstance(status, str) for status in statuses)
            or not isinstance(ledger, list)
            or not all(isinstance(row, list) and len(row) == 2
                       and isinstance(row[0], str) and type(row[1]) is int
                       for row in ledger)):
        raise ValueError("invalid statuses or ledger in test result")
    passed = result.returncode == 0
    expected = statuses == ["paid", "paid"] if mode == "weak" else ledger == [CHARGE]
    if passed != expected:
        raise ValueError("test exit code disagreed with its assertion")
    return passed, statuses, ledger


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=ASSERTIONS)
    parser.add_argument("--base", required=True)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--head")
    target.add_argument("--working-copy", action="store_true")
    args = parser.parse_args()

    report = [f"### Bug Witness: {args.mode}", "",
              "Two taps on the same ₹500 order (`order-500`).",
              f"Assertion: {ASSERTIONS[args.mode]}.", ""]
    try:
        base = revision_source(args.base)
        head = (("working copy", (ROOT / "checkout.py").read_bytes())
                if args.working_copy else revision_source(args.head))
        test = ((ROOT / "witness_test.py").read_bytes() if args.working_copy
                else git("show", f"{head[0]}:witness_test.py"))
        results = []
        for side, (revision, source) in (("Base", base), ("Head", head)):
            passed, statuses, ledger = run_test(test, source, args.mode)
            total = sum(amount for _, amount in ledger)
            report.append(
                f"- {side} ({revision}): **₹{total}** charged; "
                f"statuses `{json.dumps(statuses)}`; ledger `{json.dumps(ledger)}`; "
                f"assertion **{'PASS' if passed else 'FAIL'}**."
            )
            results.append((passed, ledger))
        if args.mode == "weak" and results == [(True, [CHARGE, CHARGE]), (True, [CHARGE])]:
            verdict, code = "WEAK — passes both; the status check misses the bug.", 0
        elif args.mode == "precise" and results == [(False, [CHARGE, CHARGE]), (True, [CHARGE])]:
            verdict, code = "PRECISE WITNESS — fails on the duplicate charge, passes on the fix.", 0
        else:
            verdict, code = "UNEXPECTED CLASSIFICATION — not the named demo result.", 1
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        verdict, code = f"ERROR — could not run the witness: {exc}", 2

    report.extend(("", f"Verdict: {verdict}"))
    summary = "\n".join(report) + "\n"
    print(summary, end="")
    if summary_path := os.environ.get("GITHUB_STEP_SUMMARY"):
        try:
            with open(summary_path, "a", encoding="utf-8") as output:
                output.write(summary)
        except OSError as exc:
            print(f"ERROR — could not write step summary: {exc}", file=sys.stderr)
            return 2
    return code


if __name__ == "__main__":
    sys.exit(main())
