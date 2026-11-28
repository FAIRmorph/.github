# Security policy

FAIRmorph is an early proof of concept and not yet intended for production use. We still take security reports seriously.

## Reporting a vulnerability

Please **do not** open a public issue. Write to [contact@fairmorph.org](mailto:contact@fairmorph.org) with a description of the problem, the affected repository and version, and steps to reproduce it. You will receive an acknowledgement within a week.

## Scope

All repositories of the [FAIRmorph organisation](https://github.com/FAIRmorph). Relevant topics include, for example, path handling in project folders, integrity checks, the Engine–Workbench interface, the Content Security Policy of the Workbench and the handling of sensitive metadata such as GPS positions in image files.

## Network and data boundaries

These are design commitments; a deviation from them is a security issue and worth reporting:

- **Local first.** FAIRmorph processes data on the user's computer. It has no accounts and sends no telemetry.
- **Network access only on explicit user action.** Network access (for example a future data retrieval from an API) runs only through the Engine and only when the user starts it. Retrieved data are treated like imports: stored unchanged, with checksum, source and retrieval time recorded in the audit.
- **No remote content in the desktop app.** The Workbench web view is restricted by a Content Security Policy to bundled content and the local connection to its own backend; it loads no remote scripts, styles, fonts or data.
- **Nothing is uploaded automatically.** Exports and any publication happen only on explicit user action.
- **Originals stay unchanged.** Imported files are stored byte for byte and identified by SHA-256 checksums; completed RUN evidence is never silently rewritten.

## Supported versions

Only the latest state of the `main` branch and the most recent pre-release receive fixes.
