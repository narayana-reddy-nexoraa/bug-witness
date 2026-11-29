"""Run two taps against the checkout copied next to this file."""

import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("weak", "precise"))
    mode = parser.parse_args().mode

    # The runner uses isolated Python; only add the staged source directory.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from checkout import Checkout

    checkout = Checkout()
    charge = ("order-500", 500)
    statuses = [checkout.pay(*charge), checkout.pay(*charge)]
    ledger = checkout.charges
    passed = statuses == ["paid", "paid"] if mode == "weak" else ledger == [charge]
    try:
        assert passed
    except AssertionError:
        result = 10  # An assertion failed, not an exception from checkout.
    else:
        result = 0

    print(json.dumps({"mode": mode, "statuses": statuses, "ledger": ledger}))
    return result


if __name__ == "__main__":
    sys.exit(main())
