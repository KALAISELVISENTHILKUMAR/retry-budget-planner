"""Retry Budget Planner: offline report from a JSON file."""
import argparse
import json
from pathlib import Path


def positive(value, name):
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")
    return value


def evaluate(data):
    deadline, timeout, delay, cap, count = (
        positive(data[k], k) for k in
        ("deadline_ms", "timeout_ms", "initial_delay_ms", "max_delay_ms", "max_attempts")
    )
    if count > 10000:
        raise ValueError("max_attempts exceeds 10000")
    attempts = []
    elapsed = 0
    for _ in range(count):
        if elapsed + timeout > deadline:
            break
        attempts.append({"start_ms": elapsed, "latest_finish_ms": elapsed + timeout})
        elapsed += timeout + min(delay, cap)
        delay = min(delay * 2, cap)
    return {"attempts": attempts, "remaining_ms": deadline - (attempts[-1]["latest_finish_ms"] if attempts else 0)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path, help="input JSON document")
    args = parser.parse_args()
    try:
        data = json.loads(args.fixture.read_text(encoding="utf-8"))
        result = evaluate(data)
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
