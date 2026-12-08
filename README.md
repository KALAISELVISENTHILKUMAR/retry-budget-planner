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
