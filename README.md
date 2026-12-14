# BitShift — Bittensor v11 migration scanner

**Working prototype · version 0.1.0 · 14 December 2026**

BitShift helps Bittensor developers identify legacy SDK usage before upgrading an existing Python project to the unified v11 SDK. It converts a migration guide into a deterministic repository-level checklist without importing the user's code or using a wallet.

## Why this matters

The v11 SDK reorganized the previous Subtensor method surface into typed namespaces, changed metagraph records, consolidated packages and changed some result shapes. Renaming a few imports is not enough. Developers need a source-located inventory of changes, especially paths that may modify chain state.

Official reference: https://www.bittensor.com/docs/migration
The rule catalog is a curated, partial interpretation of that guide, not a claim of comprehensive compatibility or an official Bittensor tool.

## Quick start

Requires Python 3.11+; tested on Python 3.12.16. No external dependency, Bittensor SDK installation, network connection or account is required to run the static analysis.

From the package root, choose new output filenames:

```bash
python3 -m bitshift examples/legacy_project --json my_report.json --html my_report.html
python3 -m unittest discover -s tests -v
```

For continuous integration, use the severity gate:

```bash
python3 -m bitshift /path/to/project --fail-on critical
```

Exit code 2 indicates that a configured severity threshold was met. The default exit code is 0, with findings returned in the report. Syntax/unreadable/oversized files are explicitly listed as skipped; review these before relying on the results. Report files must be new .json and .html paths (existing files are not overwritten).

## Features actually implemented

- Python AST analysis, not text replacement.
- Recognizes common direct imports, aliases, constructors, variable assignments, async context managers and conservative branch/loop binding merges.
- 105 catalogued API identifiers plus dependency checks for old SDK constraints and superseded packages.
- Legacy method names, removed SDK symbols and metagraph shapes, with official documentation links.
- State-changing legacy operations classified as critical manual-review items. No signing, transaction planning, payment, execution or automatic code changes.
- Machine-readable JSON, self-contained HTML and severity-based CI exit codes.
- Syntax failures and scan limits explicitly reported; hidden environments, virtual environments, symlinked files/directories and common generated folders excluded.
- No scanned source snippets, literals or credentials in report; only filenames, line/column, matched identifiers, rule explanations and warning categories.

## Demonstration

The included synthetic legacy project has two source/dependency files. It intentionally contains obsolete calls; do not execute the fixture. The generated demo report contains 11 findings (1 critical, 7 high, 3 medium). On the current development build, 23 unit test methods pass; individual mapping tests each exercise many cases. The JSON and HTML examples are generated from the same result. A clean v11-style synthetic fixture is included in test coverage.

## Safety and limitations

BitShift never imports the analyzed repository or sends its contents anywhere. It does not require or read a wallet key, sign a transaction, contact RPC nodes, deploy contracts, or estimate profit. Reports can still reveal source filenames and architecture: inspect them before sharing.

This is an early lightweight analyzer, not a full static type checker. Dynamic dispatch, custom wrappers, inferred instance attributes, complex imports, type annotations or cross-module flows may be missed. Dependency parsing is a conservative text heuristic; complex markers or generated dependency manifests need review. A finding is an advisory, not necessarily a runtime failure; a zero-finding result is NOT proof of v11 compatibility. Rule suggestions must be checked against the actual SDK version and runtime. This build has not been tested against live RPC or a real production repository, and does not claim end-to-end SDK compatibility. Financial/state-changing migrations require qualified human review and are intentionally not rewritten.

## Roadmap

- Benchmark precision and recall on publicly licensed v10/v11 examples.
- Improve dependency manifest parsing and cross-module inference.
- Add SARIF output and a reproducible CI example.
- Record a walkthrough showing the working local scanner.

## Development provenance and attribution

Original prototype written on 14 December 2026 for evaluation in the Bittensor Global Hackathon's Developer Tools & Infrastructure track. Built with AI coding assistance. Bittensor's SDK interfaces and names are referenced from https://www.bittensor.com/docs/migration; the analyzer is independent. Synthetic examples are written for this project. No third-party source repositories are included.

## License

Released under the MIT License. See [LICENSE](LICENSE) for details.
