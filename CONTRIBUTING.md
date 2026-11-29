# Contributing to FAIRmorph

Thank you for your interest in FAIRmorph. The project is an early proof of concept maintained by Titus Keuler, so contributions are reviewed carefully and may take a few days.

## Ways to help

- **Questions and ideas:** open an issue in the relevant repository or write to [contact@fairmorph.org](mailto:contact@fairmorph.org).
- **Bug reports:** describe what you did, what you expected and what happened, plus your operating system and FAIRmorph version.
- **Code and documentation:** please open an issue first so we can agree on the approach before you invest time.

## Repositories

| Repository | Contents |
| --- | --- |
| [fairmorph-engine](https://github.com/FAIRmorph/fairmorph-engine) | Python processing core |
| [fairmorph-workbench](https://github.com/FAIRmorph/fairmorph-workbench) | Desktop app (Svelte, Tauri, Rust) |
| [fairmorph-validations](https://github.com/FAIRmorph/fairmorph-validations) | Reproducible real-data tests |
| [fairmorph.org](https://github.com/FAIRmorph/fairmorph.org) | Website and documentation portal |

All repositories are licensed under the [Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0).

Each repository's README and installation guide describe the development setup and tests.

## Principles

- **Scientific semantics are decided by people.** Field meanings, zero versus missing values and mappings are never inferred automatically.
- **Local first.** No telemetry, no accounts, no network access without an explicit user action.
- **Open standards.** Build on Frictionless, Darwin Core, EML and GeoJSON instead of new formats.
- **Traceability.** Original data and completed RUN evidence are never silently rewritten.

## How FAIRmorph is developed

Code and documentation are written with AI assistance (Claude). Every change is reviewed and released by the maintainer. If you use AI tools for a contribution, you remain responsible for it and should mention it in your pull request.

By contributing, you agree that your contribution is licensed under the Apache License 2.0 and that you follow our [Code of Conduct](CODE_OF_CONDUCT.md).
