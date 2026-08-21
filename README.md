# docwatch

Local documentation freshness watchdog.

## About
`docwatch` scans local documentation trees and reports freshness drift based on file modification age. It classifies untouched files as `ok`, `warn`, or `stale` and can surface created, modified, and deleted documentation events across runs.

## Features
- Recursive doc-tree scanning for Markdown, MDX, reStructuredText, HTML, and plain-text files
- Configurable age thresholds for `warn` and `stale` drift levels
- Deletion detection for previously seen files
- Text and JSON report formats
- Optional file-output write and CI-friendly `--fail-on` exit codes
- Stateful scanning across invocations for event detection

## Installation
```bash
python -m pip install -e .
```

## Usage
```bash
# Scan docs and print drift report
docwatch ./docs

# Use custom thresholds and write JSON report
docwatch ./docs --format json --output report.json --warn-after 604800 --stale-after 2592000

# Fail CI when any stale files are detected
docwatch ./docs --fail-on stale --stale-after 1

# Show created/modified/deleted events
docwatch ./docs --show-events
```

## Project structure
```
docwatch/
  docwatch/
    __init__.py
    cli.py
    models.py
    reporter.py
    scanner.py
  tests/
    test_scanner.py
    test_cli.py
  pyproject.toml
  README.md
  .gitignore
```

## Tags / keywords
documentation, watchdog, drift, freshness, cli, python, markdown, docs, stale, ci
