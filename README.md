# Bug Witness

Tap Pay twice on one ₹500 order. Both taps return `paid` on both revisions,
but `main` charges ₹1000 and the fix charges ₹500.

## Run the demo locally

Clone the demo branch, then run both modes with Python 3.8+ (no dependencies):

```sh
git clone --branch demo/one-charge https://github.com/narayana-reddy-nexoraa/bug-witness.git
cd bug-witness
base=$(git rev-parse origin/main)
head=$(git rev-parse HEAD)
python3 run_witness.py weak --base "$base" --head "$head"
python3 run_witness.py precise --base "$base" --head "$head"
```

The **weak** test checks only `paid`, passes on both revisions, and misses the
duplicate charge. The **precise** test checks for exactly one ₹500 ledger entry
for the order. It fails on the two identical charges on base and passes on head.
The runner exits 0 for either expected result, 1 for an unexpected classification,
and 2 for a runner error.

Use `--working-copy` instead of `--head "$head"` to try an uncommitted fix.
If `main` has moved, set `base` to the demo PR's base SHA. In the
[demo PR](https://github.com/narayana-reddy-nexoraa/bug-witness/pulls), the workflow
uses the event's base and head SHAs and runs the same head test file in separate
processes. See the job summaries for both verdicts.
