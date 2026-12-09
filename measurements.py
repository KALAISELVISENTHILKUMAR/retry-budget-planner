"""Compare locally exported per-request latency measurements with a retry budget."""
import argparse
from contextlib import nullcontext
import json
import re
import sys

LIMIT = 256 * 1024
ROWS = 10000
MAX_MS = 10**9
POLICY = {"deadline_ms", "timeout_ms", "initial_delay_ms", "max_delay_ms", "max_attempts"}


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def valid_policy(row):
    if not isinstance(row, dict) or set(row) != POLICY:
        raise ValueError("wrong policy fields")
    if any(type(value) is not int or not 1 <= value <= MAX_MS for value in row.values()):
        raise ValueError("policy values must be positive bounded integers")
    if row["max_attempts"] > 10000:
        raise ValueError("max_attempts exceeds 10000")
    return row


def inspect(request, policy):
    if not isinstance(request, dict) or set(request) != {"id", "attempts"}:
        raise ValueError("expected id and attempts")
    label, attempts = request["id"], request["attempts"]
    if not isinstance(label, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", label):
        raise ValueError("expected nonsensitive request label")
    if not isinstance(attempts, list) or not 1 <= len(attempts) <= 10000:
        raise ValueError("attempts must be a nonempty bounded array")
    last_end, success, violations = 0, False, []
    delay = min(policy["initial_delay_ms"], policy["max_delay_ms"])
    for n, a in enumerate(attempts, 1):
        if not isinstance(a, dict) or set(a) != {"start_ms", "finish_ms", "result"}:
            raise ValueError("invalid attempt fields")
        start, finish, outcome = a["start_ms"], a["finish_ms"], a["result"]
        if any(type(value) is not int or not 0 <= value <= MAX_MS for value in (start, finish)):
            raise ValueError("time offsets must be bounded nonnegative integers")
        if start < last_end or finish < start or outcome not in ("success", "error", "timeout"):
            raise ValueError("invalid order, overlapping attempts or unknown outcome")
        if success:
            violations.append({"attempt": n, "rule": "retry_after_success"})
        if n > 1:
            gap = start-last_end
            if gap < delay:
                violations.append({"attempt": n, "rule": "backoff_short", "observed_ms": gap, "minimum_ms": delay})
            delay = min(delay*2, policy["max_delay_ms"])
        if finish-start > policy["timeout_ms"]:
            violations.append({"attempt": n, "rule": "timeout_exceeded", "observed_ms": finish-start})
        if finish > policy["deadline_ms"]:
            violations.append({"attempt": n, "rule": "deadline_exceeded", "observed_ms": finish})
        if n > policy["max_attempts"]:
            violations.append({"attempt": n, "rule": "attempt_cap_exceeded"})
        success = success or outcome == "success"
        last_end = finish
    return {"id": label, "attempt_count": len(attempts), "wall_ms": last_end, "any_success": success,
            "violations": violations, "status": "review" if violations else "pass"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    parser.add_argument("measurements", help="local NDJSON export or - for stdin")
    args = parser.parse_args()
    total, final, labels = 0, 0, set()
    try:
        with open(args.policy, "rb") as f:
            raw = f.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("policy exceeds size limit")
        policy = valid_policy(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object))
        with (nullcontext(sys.stdin.buffer) if args.measurements == "-" else open(args.measurements, "rb")) as source:
            for number in range(1, ROWS + 2):
                raw = source.readline(LIMIT+1)
                if not raw:
                    break
                if len(raw) > LIMIT or number > ROWS:
                    raise ValueError("measurement limits exceeded")
                total += 1
                try:
                    result = inspect(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object), policy)
                    if result["id"] in labels:
                        raise ValueError("repeated request ID")
                    labels.add(result["id"])
                    code = int(bool(result["violations"]))
                except (ValueError, RecursionError):
                    result, code = {"status": "invalid"}, 2
                result["record"] = number
                final = max(final, code)
                print(json.dumps(result, sort_keys=True), flush=True)
    except (OSError, ValueError, RecursionError) as exc:
        print(f"Cannot measure retry budget: {exc}", file=sys.stderr)
        return 2
    return final if total else 2


if __name__ == "__main__":
    sys.exit(main())
