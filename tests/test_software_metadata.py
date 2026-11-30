"""Tests for scripts/software_metadata.py (standard library only)."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import software_metadata  # noqa: E402

PYPROJECT = """\
[project]
name = "example-tool"
version = "1.2.0"
description = "An example."
requires-python = ">=3.11"
license = "Apache-2.0"
authors = [{ name = "Titus Keuler" }]
keywords = ["one", "two"]
dependencies = ["typer>=0.12.0"]
classifiers = [
    "Programming Language :: Python :: 3",
    "Operating System :: Microsoft :: Windows",
    "Operating System :: MacOS",
    "Operating System :: POSIX :: Linux",
]

[project.urls]
Repository = "https://github.com/FAIRmorph/example-tool"

[tool.fairmorph.metadata]
title = "Example Tool"
development-status = "wip"
related-repositories = ["fairmorph-engine"]
"""

PACKAGE_JSON = {
    "name": "example-app",
    "version": "0.3.0",
    "description": "An example app.",
    "author": {"name": "Titus Keuler"},
    "license": "Apache-2.0",
    "repository": {"type": "git", "url": "https://github.com/FAIRmorph/example-app.git"},
    "fairmorph": {"metadata": {"title": "Example App", "identifier": "org.example.app"}},
}

TAURI_CONF = {
    "productName": "old",
    "version": "../package.json",
    "identifier": "old",
    "app": {"windows": [{"title": "old"}]},
    "bundle": {"publisher": "kept", "license": "MIT"},
}

CARGO_TOML = """\
[package]
name = "example-app"
version = "0.0.1"
publish = false
description = "old"
edition = "2021"
license = "MIT"
"""

CARGO_LOCK = """\
[[package]]
name = "example-app"
version = "0.0.1"
dependencies = []
"""


def run(*args: str) -> tuple[int, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = software_metadata.main(list(args))
    return code, out.getvalue() + err.getvalue()


class PythonRepository(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "pyproject.toml").write_text(PYPROJECT, encoding="utf-8")
        (self.root / "NOTICE").write_text("Example\nCopyright 2026 Titus Keuler\n", encoding="utf-8")
        (self.root / "README.md").write_text("# Example\n", encoding="utf-8")
        (self.root / "CHANGELOG.md").write_text("# Changelog\n\n## 1.2.0 – Unreleased\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_write_then_check_is_current_and_stable(self):
        self.assertEqual(run(str(self.root))[0], 0)
        first = (self.root / "CITATION.cff").read_bytes()
        self.assertEqual(run("--check", str(self.root))[0], 0)
        self.assertEqual(run(str(self.root))[0], 0)
        self.assertEqual((self.root / "CITATION.cff").read_bytes(), first)

    def test_generated_content(self):
        run(str(self.root))
        cff = (self.root / "CITATION.cff").read_text(encoding="utf-8")
        self.assertIn('title: "Example Tool"', cff)
        self.assertIn('version: "1.2.0"', cff)
        self.assertNotIn("date-released", cff)
        codemeta = json.loads((self.root / "codemeta.json").read_text(encoding="utf-8"))
        self.assertEqual(codemeta["author"][0]["familyName"], "Keuler")
        self.assertEqual(codemeta["runtimePlatform"], ["Python >=3.11"])
        self.assertEqual(codemeta["softwareRequirements"], ["typer>=0.12.0"])
        self.assertEqual(
            codemeta["relatedLink"], ["https://github.com/FAIRmorph/fairmorph-engine"]
        )
        self.assertNotIn("datePublished", codemeta)

    def test_check_fails_on_a_hand_edit(self):
        run(str(self.root))
        path = self.root / "codemeta.json"
        path.write_text(path.read_text(encoding="utf-8").replace("1.2.0", "9.9.9"), encoding="utf-8")
        code, output = run("--check", str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("codemeta.json", output)

    def test_release_needs_matching_tag_and_dated_entry(self):
        run(str(self.root))
        self.assertEqual(run("--release", "v1.2.0", str(self.root))[0], 1)
        (self.root / "CHANGELOG.md").write_text("## 1.2.0 – 2026-12-01\n", encoding="utf-8")
        run(str(self.root))
        self.assertIn(
            'date-released: "2026-12-01"', (self.root / "CITATION.cff").read_text(encoding="utf-8")
        )
        self.assertEqual(run("--release", "v1.2.1", str(self.root))[0], 1)
        self.assertEqual(run("--release", "v1.2.0", str(self.root))[0], 0)

    def test_operating_systems_come_from_the_classifiers(self):
        run(str(self.root))
        codemeta = json.loads((self.root / "codemeta.json").read_text(encoding="utf-8"))
        self.assertEqual(codemeta["operatingSystem"], ["Linux", "Windows", "macOS"])

    def test_operating_systems_have_one_source(self):
        text = PYPROJECT + 'operating-systems = ["Linux"]\n'
        (self.root / "pyproject.toml").write_text(text, encoding="utf-8")
        code, output = run(str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("operating-systems", output)

    def test_unknown_operating_system_classifier_fails(self):
        text = PYPROJECT.replace("Operating System :: MacOS", "Operating System :: Android")
        (self.root / "pyproject.toml").write_text(text, encoding="utf-8")
        self.assertEqual(run(str(self.root))[0], 1)

    def test_authors_must_match_the_organisation(self):
        text = PYPROJECT.replace("Titus Keuler", "Someone Else")
        (self.root / "pyproject.toml").write_text(text, encoding="utf-8")
        code, output = run(str(self.root))
        self.assertEqual(code, 1)
        self.assertIn("authors", output)

    def test_engine_pin_becomes_a_requirement(self):
        (self.root / "ENGINE_REVISION").write_text("a" * 40 + "\n", encoding="utf-8")
        run(str(self.root))
        codemeta = json.loads((self.root / "codemeta.json").read_text(encoding="utf-8"))
        self.assertIn(
            "https://github.com/FAIRmorph/fairmorph-engine/tree/" + "a" * 40,
            codemeta["softwareRequirements"],
        )


class TauriRepository(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "package.json").write_text(json.dumps(PACKAGE_JSON), encoding="utf-8")
        (self.root / "NOTICE").write_text("Copyright 2026 Titus Keuler\n", encoding="utf-8")
        (self.root / "README.md").write_text("# Example\n", encoding="utf-8")
        app = self.root / "src-tauri"
        app.mkdir()
        (app / "tauri.conf.json").write_text(json.dumps(TAURI_CONF), encoding="utf-8")
        (app / "Cargo.toml").write_text(CARGO_TOML, encoding="utf-8")
        (app / "Cargo.lock").write_text(CARGO_LOCK, encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_tauri_and_cargo_follow_package_json(self):
        self.assertEqual(run(str(self.root))[0], 0)
        app = self.root / "src-tauri"
        config = json.loads((app / "tauri.conf.json").read_text(encoding="utf-8"))
        self.assertEqual(config["productName"], "Example App")
        self.assertEqual(config["identifier"], "org.example.app")
        self.assertEqual(config["app"]["windows"][0]["title"], "Example App")
        self.assertEqual(config["bundle"]["copyright"], "Copyright © 2026 Titus Keuler")
        self.assertEqual(config["bundle"]["license"], "Apache-2.0")
        self.assertEqual(config["bundle"]["publisher"], "kept")
        self.assertIn('version = "0.3.0"', (app / "Cargo.toml").read_text(encoding="utf-8"))
        self.assertIn('version = "0.3.0"', (app / "Cargo.lock").read_text(encoding="utf-8"))
        self.assertEqual(run("--check", str(self.root))[0], 0)


if __name__ == "__main__":
    unittest.main()
