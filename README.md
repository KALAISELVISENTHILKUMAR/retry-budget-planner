# Retry Budget Planner

Plan capped exponential backoff so retries fit within an overall request deadline. The first attempt starts immediately; each scheduled attempt consumes its timeout budget before the next wait.

## Setup

Use Python 3.10 or newer. No external packages, network connection or credentials are needed. Open a terminal in the repository root.

## Run the demo

```sh
python report.py example.json
```

The included `example.json` is synthetic; compare your JSON output with [expected.json](expected.json). To analyze another case, copy the example, keep its input structure, edit the values and pass your file in place of `example.json`.

## Tests

```sh
python -m unittest -v
```

The tests compare the CLI report with the expected fixture, verify that a missing file gives a useful CLI error and exercise a decision boundary.

## Limits

Amounts are integer milliseconds. This models worst-case timeouts and no jitter, so it is not a live client configuration recommendation.

## Credits

AI-assisted portfolio starter. The example data is fictional.

## Check recorded attempts without generating load

Provide authorized local telemetry grouped by **request**, already reduced to an opaque ID and attempt timing/outcome. This process never sends requests or changes retry settings:

```sh
python3 measurements.py example.json - < measurements.ndjson
python3 -m unittest discover -v
```

Each NDJSON record contains a unique nonsensitive `id` and an `attempts` array. Supply integer `start_ms` and `finish_ms` offsets from request start using the same exporter clock, and a `result` of success, error or timeout. A valid failed attempt is not itself a policy breach. Output checks deadline and timeout overruns, short backoff, attempts over the cap, and retries after success. Overlap, out-of-order times, duplicate IDs and malformed records are invalid. The process emits a flushed JSON result per record (up to 10,000 records, 256 KiB each); exit 0 clean, 1 policy findings, 2 invalid/empty data. This models a deterministic minimum backoff; do not reuse thresholds unmodified for jittered policies. Missing events, clock quality, idempotency and service load are not inferred. AI-assisted and tested with local example measurements, not production telemetry.
