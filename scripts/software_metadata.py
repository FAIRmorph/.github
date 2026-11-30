#!/usr/bin/env python3
"""Write or check the software metadata of a FAIRmorph repository.

Sources, edited by people:

- ``pyproject.toml`` or ``package.json``: name, version, description, licence,
  keywords, URLs, authors, runtime dependencies and, in pyproject.toml, the
  operating systems (``Operating System ::`` classifiers); descriptive fields
  without a place in the manifest go into ``[tool.fairmorph.metadata]`` (pyproject.toml) or
  ``"fairmorph": {"metadata": {...}}`` (package.json)
- ``CHANGELOG.md``: the release date of the current version
  (``## 0.1.0 – 2026-11-29``; ``Unreleased`` means no release date)
- ``NOTICE``: copyright year and holder
- ``ENGINE_REVISION``: the Engine commit a repository pins
- ``metadata/organisation.json`` in FAIRmorph/.github: authors, copyright holder
  and contact, the same for every repository

Generated, never edited by hand: ``CITATION.cff``, ``codemeta.json`` and, in a
Tauri app, the version, description and licence in ``src-tauri/Cargo.toml`` and
``src-tauri/Cargo.lock`` and the product and bundle fields in
``src-tauri/tauri.conf.json``. The output depends only on the sources, never on
the clock.

Usage::

    python scripts/software_metadata.py REPOSITORY            # write
    python scripts/software_metadata.py --check REPOSITORY    # fail if stale
    python scripts/software_metadata.py --release v0.1.0 REPOSITORY

``--release`` checks as ``--check`` does and also requires that the tag names
the version and that the changelog dates this version.

Standard library only (Python 3.11+).
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

ORGANISATION = Path(__file__).resolve().parent.parent / "metadata" / "organisation.json"
CODEMETA_CONTEXT = "https://doi.org/10.5063/schema/codemeta-2.0"
REPOSTATUS = {
    "concept", "wip", "suspended", "abandoned", "active", "inactive", "unsupported", "moved",
}
ENGINE_REPOSITORY = "fairmorph-engine"
CHANGELOG_HEADING = re.compile(
    r"^## (?P<version>\S+) [–-] (?P<date>\d{4}-\d{2}-\d{2}|Unreleased)\s*$", re.MULTILINE
)
NOTICE_COPYRIGHT = re.compile(
    r"^Copyright (?P<years>\d{4}(?:[–-]\d{4})?) (?P<holder>.+?)\s*$", re.MULTILINE
)
EXTRA_KEYS = {
    "title",
    "identifier",
    "application-category",
    "operating-systems",
    "programming-languages",
    "runtime-platforms",
    "development-status",
    "date-created",
    "related-repositories",
    "continuous-integration",
    "readme",
    "build-instructions",
    "documentation",
    "additional-licences",
}


# Operating system classifiers (pyproject.toml) and their CodeMeta names, in
# the order CodeMeta lists them.
OPERATING_SYSTEMS = (
    ("Operating System :: POSIX :: Linux", "Linux"),
    ("Operating System :: Microsoft :: Windows", "Windows"),
    ("Operating System :: MacOS", "macOS"),
)


class MetadataError(Exception):
    """A source is missing, malformed or contradicts another source."""


@dataclass
class Facts:
    root: Path
    manifest: str
    name: str
    version: str | None
    description: str
    licences: list[str]
    keywords: list[str]
    repository: str
    issues: str | None
    homepage: str
    authors: list[dict]
    copyright_holder: dict
    copyright_years: str
    contact: dict
    requirements: list[str]
    runtime_platforms: list[str]
    operating_systems: list[str]
    release_date: str | None
    engine_revision: str | None
    extra: dict = field(default_factory=dict)

    @property
    def title(self) -> str:
        return self.extra.get("title", self.name)

    @property
    def owner_url(self) -> str:
        return self.repository.rsplit("/", 1)[0]

    def repository_file(self, path: str, label: str) -> str:
        if "://" in path:
            return path
        if not (self.root / path).exists():
            raise MetadataError(f"{label} names {path}, which does not exist")
        return f"{self.repository}/blob/main/{path}"


def person_name(person: dict) -> str:
    return f"{person['given-names']} {person['family-names']}"


def normalise_url(url: str) -> str:
    url = url.strip().removeprefix("git+").rstrip("/")
    return url.removesuffix(".git")


def spdx(licence) -> str:
    if not isinstance(licence, str) or not licence:
        raise MetadataError("the licence must be an SPDX identifier string, e.g. \"Apache-2.0\"")
    return licence


def operating_systems(classifiers: list[str]) -> list[str]:
    """CodeMeta names for the ``Operating System ::`` classifiers."""
    found = set()
    for classifier in classifiers:
        if not classifier.startswith("Operating System ::"):
            continue
        if classifier == "Operating System :: OS Independent":
            continue
        names = [name for prefix, name in OPERATING_SYSTEMS if classifier.startswith(prefix)]
        if not names:
            raise MetadataError(f"no CodeMeta name for the classifier {classifier!r}")
        found.add(names[0])
    return [name for _, name in OPERATING_SYSTEMS if name in found]


def load_organisation() -> dict:
    return json.loads(ORGANISATION.read_text(encoding="utf-8"))


def read_manifest(root: Path) -> dict:
    pyproject, package = root / "pyproject.toml", root / "package.json"
    if pyproject.exists() and package.exists():
        raise MetadataError("found both pyproject.toml and package.json; one manifest is the source")
    if pyproject.exists():
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        project = data.get("project")
        if not project:
            raise MetadataError("pyproject.toml has no [project] table")
        version = project.get("version")
        if version is None and "version" not in project.get("dynamic", []):
            raise MetadataError("pyproject.toml declares no version")
        urls = {key.lower(): value for key, value in project.get("urls", {}).items()}
        runtime = [f"Python {project['requires-python']}"] if "requires-python" in project else []
        return {
            "manifest": "pyproject.toml",
            "name": project["name"],
            "version": version,
            "description": project.get("description", ""),
            "licence": spdx(project.get("license")),
            "keywords": list(project.get("keywords", [])),
            "repository": urls.get("repository") or urls.get("source"),
            "issues": urls.get("issues"),
            "homepage": urls.get("homepage"),
            "authors": [author.get("name") for author in project.get("authors", [])],
            "requirements": list(project.get("dependencies", [])),
            "runtime": runtime,
            "systems": operating_systems(project.get("classifiers", [])),
            "extra": data.get("tool", {}).get("fairmorph", {}).get("metadata", {}),
        }
    if package.exists():
        data = json.loads(package.read_text(encoding="utf-8"))
        author = data.get("author")
        if isinstance(author, str):
            authors = [re.sub(r"\s*[<(].*$", "", author).strip()]
        elif isinstance(author, dict):
            authors = [author.get("name")]
        else:
            authors = []
        repository = data.get("repository")
        if isinstance(repository, dict):
            repository = repository.get("url")
        bugs = data.get("bugs")
        if isinstance(bugs, dict):
            bugs = bugs.get("url")
        return {
            "manifest": "package.json",
            "name": data["name"],
            "version": data.get("version"),
            "description": data.get("description", ""),
            "licence": spdx(data.get("license")),
            "keywords": list(data.get("keywords", [])),
            "repository": repository,
            "issues": bugs,
            "homepage": data.get("homepage"),
            "authors": authors,
            "requirements": [],
            "runtime": [],
            "systems": [],
            "extra": data.get("fairmorph", {}).get("metadata", {}),
        }
    raise MetadataError("found neither pyproject.toml nor package.json")


def collect(root: Path, organisation: dict) -> Facts:
    manifest = read_manifest(root)
    source = manifest["manifest"]
    extra = manifest["extra"]
    unknown = sorted(set(extra) - EXTRA_KEYS)
    if unknown:
        raise MetadataError(f"unknown metadata keys in {source}: {', '.join(unknown)}")
    if not manifest["repository"]:
        raise MetadataError(f"{source} names no repository URL")
    if not manifest["description"]:
        raise MetadataError(f"{source} has no description")

    expected_authors = [person_name(person) for person in organisation["authors"]]
    if manifest["authors"] != expected_authors:
        raise MetadataError(
            f"{source} names the authors {manifest['authors']}; "
            f"metadata/organisation.json names {expected_authors}"
        )

    notice = root / "NOTICE"
    if not notice.exists():
        raise MetadataError("NOTICE is missing")
    match = NOTICE_COPYRIGHT.search(notice.read_text(encoding="utf-8"))
    holder = person_name(organisation["copyright-holder"])
    if not match or match["holder"] != holder:
        raise MetadataError(f"NOTICE must contain a line 'Copyright <year> {holder}'")

    version = manifest["version"]
    release_date = None
    changelog = root / "CHANGELOG.md"
    if version and changelog.exists():
        for entry in CHANGELOG_HEADING.finditer(changelog.read_text(encoding="utf-8")):
            if entry["version"] == version:
                release_date = None if entry["date"] == "Unreleased" else entry["date"]
                break

    engine_revision = None
    pin = root / "ENGINE_REVISION"
    if pin.exists():
        engine_revision = pin.read_text(encoding="utf-8").strip()
        if not re.fullmatch(r"[0-9a-f]{40}", engine_revision):
            raise MetadataError("ENGINE_REVISION must hold one full commit hash")

    if manifest["systems"] and "operating-systems" in extra:
        raise MetadataError(
            f"{source} names the operating systems in its classifiers; "
            "remove operating-systems from its metadata table"
        )
    systems = manifest["systems"] or list(extra.get("operating-systems", []))

    status = extra.get("development-status")
    if status is not None and status not in REPOSTATUS:
        raise MetadataError(f"development-status must be one of {sorted(REPOSTATUS)}")

    return Facts(
        root=root,
        manifest=source,
        name=manifest["name"],
        version=version,
        description=manifest["description"],
        licences=[manifest["licence"], *extra.get("additional-licences", [])],
        keywords=manifest["keywords"],
        repository=normalise_url(manifest["repository"]),
        issues=normalise_url(manifest["issues"]) if manifest["issues"] else None,
        homepage=manifest["homepage"] or organisation["homepage"],
        authors=organisation["authors"],
        copyright_holder=organisation["copyright-holder"],
        copyright_years=match["years"],
        contact=organisation["contact"],
        requirements=manifest["requirements"],
        runtime_platforms=[*manifest["runtime"], *extra.get("runtime-platforms", [])],
        operating_systems=systems,
        release_date=release_date,
        engine_revision=engine_revision,
        extra=extra,
    )


def quoted(value: str) -> str:
    # A JSON string is a valid YAML double-quoted scalar.
    return json.dumps(value, ensure_ascii=False)


def citation_cff(facts: Facts) -> str:
    sources = [facts.manifest, "NOTICE"]
    sources += [name for name in ("CHANGELOG.md", "ENGINE_REVISION") if (facts.root / name).exists()]
    lines = [
        "# Generated by scripts/software_metadata.py in FAIRmorph/.github; do not edit.",
        f"# Sources: {', '.join(sources)} and the organisation metadata.",
        "cff-version: 1.2.0",
        'message: "If you use this software, please cite it using the metadata from this file."',
        "type: software",
        f"title: {quoted(facts.title)}",
        f"abstract: {quoted(facts.description)}",
    ]
    if facts.version:
        lines.append(f"version: {quoted(facts.version)}")
    if facts.release_date:
        lines.append(f"date-released: {quoted(facts.release_date)}")
    if len(facts.licences) == 1:
        lines.append(f"license: {facts.licences[0]}")
    else:
        lines.append("license:")
        lines += [f"  - {licence}" for licence in facts.licences]
    lines.append(f"repository-code: {quoted(facts.repository)}")
    lines.append(f"url: {quoted(facts.homepage)}")
    lines.append("authors:")
    for person in facts.authors:
        lines.append(f"  - given-names: {quoted(person['given-names'])}")
        lines.append(f"    family-names: {quoted(person['family-names'])}")
        if person.get("orcid"):
            lines.append(f"    orcid: {quoted('https://orcid.org/' + person['orcid'])}")
    lines.append("contact:")
    contact = facts.contact
    lines.append(f"  - name: {quoted(contact['name'])}")
    for key in ("email", "website"):
        if contact.get(key):
            lines.append(f"    {key}: {quoted(contact[key])}")
    if facts.keywords:
        lines.append("keywords:")
        lines += [f"  - {quoted(keyword)}" for keyword in facts.keywords]
    return "\n".join(lines) + "\n"


def codemeta_person(person: dict) -> dict:
    entry = {"@type": "Person"}
    if person.get("orcid"):
        entry["@id"] = f"https://orcid.org/{person['orcid']}"
    entry["givenName"] = person["given-names"]
    entry["familyName"] = person["family-names"]
    return entry


def codemeta_json(facts: Facts) -> str:
    extra = facts.extra
    licences = [f"https://spdx.org/licenses/{licence}" for licence in facts.licences]
    data: dict = {"@context": CODEMETA_CONTEXT, "@type": "SoftwareSourceCode"}
    if "identifier" in extra:
        data["identifier"] = extra["identifier"]
    data["name"] = facts.title
    if facts.version:
        data["version"] = facts.version
    data["description"] = facts.description
    data["license"] = licences[0] if len(licences) == 1 else licences
    data["author"] = [codemeta_person(person) for person in facts.authors]
    data["copyrightHolder"] = [codemeta_person(facts.copyright_holder)]
    data["copyrightYear"] = int(facts.copyright_years[:4])
    if "date-created" in extra:
        data["dateCreated"] = extra["date-created"]
    if facts.release_date:
        data["datePublished"] = facts.release_date
    if "development-status" in extra:
        data["developmentStatus"] = f"https://www.repostatus.org/#{extra['development-status']}"
    data["isAccessibleForFree"] = True
    data["codeRepository"] = facts.repository
    if facts.issues:
        data["issueTracker"] = facts.issues
    if "continuous-integration" in extra:
        workflow = extra["continuous-integration"]
        if not (facts.root / ".github" / "workflows" / workflow).exists():
            raise MetadataError(f"continuous-integration names {workflow}, which does not exist")
        data["contIntegration"] = f"{facts.repository}/actions/workflows/{workflow}"
    data["url"] = facts.homepage
    data["readme"] = facts.repository_file(extra.get("readme", "README.md"), "readme")
    if "build-instructions" in extra:
        data["buildInstructions"] = facts.repository_file(
            extra["build-instructions"], "build-instructions"
        )
    if "documentation" in extra:
        data["documentation"] = facts.repository_file(extra["documentation"], "documentation")
    if extra.get("related-repositories"):
        data["relatedLink"] = [f"{facts.owner_url}/{name}" for name in extra["related-repositories"]]
    if extra.get("programming-languages"):
        data["programmingLanguage"] = list(extra["programming-languages"])
    if facts.runtime_platforms:
        data["runtimePlatform"] = facts.runtime_platforms
    if facts.operating_systems:
        data["operatingSystem"] = facts.operating_systems
    requirements = list(facts.requirements)
    if facts.engine_revision:
        requirements.append(
            f"{facts.owner_url}/{ENGINE_REPOSITORY}/tree/{facts.engine_revision}"
        )
    if requirements:
        data["softwareRequirements"] = requirements
    if "application-category" in extra:
        data["applicationCategory"] = extra["application-category"]
    if facts.keywords:
        data["keywords"] = facts.keywords
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def replace_once(text: str, pattern: str, replacement: str, where: str) -> str:
    result, count = re.subn(pattern, replacement, text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise MetadataError(f"{where}: expected a line matching {pattern!r}")
    return result


def toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def tauri_files(facts: Facts) -> dict[Path, str]:
    app = facts.root / "src-tauri"
    config_path = app / "tauri.conf.json"
    if not config_path.exists():
        return {}
    if facts.manifest != "package.json" or not facts.version:
        raise MetadataError("a Tauri app takes its version from package.json")
    outputs: dict[Path, str] = {}

    config = json.loads(config_path.read_text(encoding="utf-8"))
    config["productName"] = facts.title
    config["version"] = "../package.json"
    if "identifier" in facts.extra:
        config["identifier"] = facts.extra["identifier"]
    for window in config.get("app", {}).get("windows", [])[:1]:
        window["title"] = facts.title
    bundle = config.setdefault("bundle", {})
    bundle["copyright"] = (
        f"Copyright © {facts.copyright_years} {person_name(facts.copyright_holder)}"
    )
    bundle["license"] = facts.licences[0]
    bundle["longDescription"] = facts.description
    bundle["homepage"] = facts.homepage
    outputs[config_path] = json.dumps(config, indent=2, ensure_ascii=False) + "\n"

    cargo_path = app / "Cargo.toml"
    cargo = cargo_path.read_text(encoding="utf-8")
    crate = re.search(r'^name\s*=\s*"([^"]+)"', cargo, flags=re.MULTILINE)
    if not crate:
        raise MetadataError("src-tauri/Cargo.toml names no package")
    where = "src-tauri/Cargo.toml"
    cargo = replace_once(cargo, r'^version\s*=\s*".*"$', f"version = {toml_string(facts.version)}", where)
    cargo = replace_once(
        cargo, r'^description\s*=\s*".*"$', f"description = {toml_string(facts.description)}", where
    )
    cargo = replace_once(cargo, r'^license\s*=\s*".*"$', f"license = {toml_string(facts.licences[0])}", where)
    outputs[cargo_path] = cargo

    lock_path = app / "Cargo.lock"
    if lock_path.exists():
        lock = lock_path.read_text(encoding="utf-8")
        outputs[lock_path] = replace_once(
            lock,
            rf'^(\[\[package\]\]\nname = "{re.escape(crate[1])}"\nversion = )".*"$',
            rf"\g<1>{toml_string(facts.version)}",
            "src-tauri/Cargo.lock",
        )
    return outputs


def render(facts: Facts) -> dict[Path, str]:
    outputs = {
        facts.root / "CITATION.cff": citation_cff(facts),
        facts.root / "codemeta.json": codemeta_json(facts),
    }
    outputs.update(tauri_files(facts))
    return outputs


def check_release(facts: Facts, tag: str) -> None:
    if not facts.version:
        raise MetadataError(f"{facts.manifest} declares no version; nothing can be released")
    if tag != f"v{facts.version}":
        raise MetadataError(
            f"release tag {tag} does not name the version {facts.version} in {facts.manifest}; "
            "set the version on main first"
        )
    if not facts.release_date:
        raise MetadataError(
            f"CHANGELOG.md has no dated entry '## {facts.version} – YYYY-MM-DD'"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("repository", type=Path, help="root folder of the repository")
    parser.add_argument("--check", action="store_true", help="fail if a generated file is stale")
    parser.add_argument("--release", metavar="TAG", help="also check a release tag")
    args = parser.parse_args(argv)
    root = args.repository.resolve()

    try:
        facts = collect(root, load_organisation())
        outputs = render(facts)
        if args.release:
            check_release(facts, args.release)
    except MetadataError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if args.check or args.release:
        stale = []
        for path, expected in outputs.items():
            actual = path.read_text(encoding="utf-8") if path.exists() else ""
            if actual != expected:
                name = path.relative_to(root).as_posix()
                stale.append(name)
                sys.stdout.writelines(
                    difflib.unified_diff(
                        actual.splitlines(keepends=True),
                        expected.splitlines(keepends=True),
                        f"a/{name}",
                        f"b/{name}",
                    )
                )
        if stale:
            print(
                f"error: stale generated metadata: {', '.join(stale)}; run "
                "'python <FAIRmorph/.github>/scripts/software_metadata.py .' and commit the result",
                file=sys.stderr,
            )
            return 1
        print("Software metadata are current.")
        return 0

    for path, content in outputs.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != content:
            path.write_text(content, encoding="utf-8", newline="\n")
            print(f"wrote {path.relative_to(root).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
