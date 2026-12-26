import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import definition, exchange, location, opened
from stdio import change, edit


def package(cache, name, version, source, *, entry="main.art", descriptor=None):
    folder = cache / name / version
    path = folder / entry
    path.parent.mkdir(parents=True)
    path.write_text(source, encoding="utf-8")
    if descriptor is not None:
        (folder / "info.art").write_text(descriptor, encoding="utf-8")
    return path


def package_import_navigation():
    with tempfile.TemporaryDirectory(prefix="artsp-package-hover.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        workspace.mkdir()
        test_home = base / "home"
        cache = test_home / ".arturo" / "packages" / "cache"
        uri = (workspace / "main.art").as_uri()
        readme_package = package(
            cache, "fixture", "2.0.0", ";; description: « Entry fallback.\nvalue: 1\n",
            descriptor='provides: #[reporter: "src/reporter" formatter: {src/formatter/main}]\n'
                       'repository: "https://github.com/example/fixture"\n',
        )
        folder = readme_package.parent
        readme = folder / "ReAdMe.MaRkDoWn"
        readme.write_text(
            '<h1>Fixture</h1>\n\n[![Badge](https://example.invalid/badge.svg)](#)\n\n'
            'Readme description for the package.\nContinued on the next line.\n\n## Examples\n\n'
            '```markdown\n![Preserve code](example.png)\n```\n\n## More\n\nComplete README.\n\n'
            '[Guide](<docs/Guide Page.md#two-words>) and [Reference][quick] and [More](#more).\n'
            '[Handbook](/docs/Guide%20Page.md) and [External](https://example.invalid/doc?v=1#section).\n'
            '[quick]: docs/Guide%20Page.md#two-words "Guide"\n'
            '[continued]:\n  docs/Guide%20Page.md#two-words\n'
            '[Escape](../../../../../../external.md)\n\n'
            '> [!NOTE]\n> Note body.\n\n'
            '> [!TIP]\n> Tip body.\n\n'
            '> [!IMPORTANT]\n> Important body.\n\n'
            '> [!WARNING]\n> Warning body with [guide](<docs/Guide Page.md>).\n\n'
            '> > [!caution]\n> > Nested caution.\n\n'
            '> ```markdown\n> [!NOTE]\n> ```\n\n'
            '> [!CUSTOM]\n> Unknown marker.\n',
            encoding="utf-8",
        )
        guide = folder / "docs" / "Guide Page.md"
        guide.parent.mkdir()
        guide.write_text("# Guide\n\n## Two words\n", encoding="utf-8")
        changelog = folder / "cHaNgElOg.MD"
        changelog.write_text("# Changes\n", encoding="utf-8")
        license_file = folder / "LiCeNsE"
        license_file.write_text("Fixture license.\n", encoding="utf-8")
        reporter = folder / "src" / "reporter.art"
        reporter.parent.mkdir()
        reporter.write_text(";; description: « Render reports without changing results.\n"
                            "renderReport: function [x][x]\n", encoding="utf-8")
        formatter = reporter.parent / "formatter" / "main.art"
        formatter.parent.mkdir()
        formatter.write_text("; Source fallback for formatting.\nformatReport: function [x][x]\n",
                             encoding="utf-8")
        (formatter.parent / "readme.md").write_text("# Formatter\n\nModule README description.\n",
                                                   encoding="utf-8")

        older = package(cache, "fixture", "1.0.0",
                        ";; description: « Description from the pinned entry.\nvalue: 1\n")
        legacy = package(cache, "legacy", "1.0.0",
                         ";; description: « Source fallback.\nvalue: 1\n")
        (legacy.parent / "readme.md").write_text(
            '<h1>Legacy</h1>\r\n\r\n'
            '<div align="center">\r\n  <i>\r\n'
            '    Legacy description for <a href="https://example.invalid">Arturo</a>\r\n'
            '  </i>\r\n  <img src="https://example.invalid/logo.svg">\r\n</div>\r\n\r\n'
            '## Installation\r\n\r\nRun the installer.\r\n',
            encoding="utf-8",
        )
        plain = package(cache, "plain", "1.0.0", "value: 1\n")
        (plain.parent / "ReadMe.RsT").write_text("Plain documentation\n===================\n", encoding="utf-8")
        descriptor_only = package(
            cache, "description", "1.0.0", "value: 1\n", descriptor='description: "Descriptor fallback."\n',
        )
        external = base / "external.md"
        external.write_text("Do not read this linked README.\n", encoding="utf-8")
        (descriptor_only.parent / "README.md").symlink_to(external)

        cases = [
            ('import {fixture}!', readme_package, "Readme description for the package.\nContinued on the next line."),
            ('import "fixture"!', readme_package, "Readme description for the package.\nContinued on the next line."),
            ('import.version:1.0.0 "fixture"!', older, "Description from the pinned entry."),
            ('import {fixture/reporter}!', reporter, "Render reports without changing results."),
            ('import "fixture/formatter"!', formatter, "Module README description."),
            ('import {description}!', descriptor_only, "Descriptor fallback."),
            ('import {legacy}!', legacy, "## Installation\n\nRun the installer."),
            ('import {plain}!', plain, "```text\nPlain documentation\n===================\n"),
            ('import {fixture/unlisted}!', None, None),
            ('import {fixture/../external}!', None, None),
            ('print "fixture"', None, None),
        ]
        messages = [opened(uri, "\n".join(source for source, _, _ in cases))]
        for line, (source, _, _) in enumerate(cases):
            column = source.index(next(name for name in ("fixture", "description", "legacy", "plain") if name in source))
            if "fixture/" in source:
                column += len("fixture/")
            messages.extend([
                {"id": 10 + line, "method": "textDocument/hover", "params": {
                    "textDocument": {"uri": uri}, "position": {"line": line, "character": column},
                }},
                definition(30 + line, uri, line, column),
            ])
        results = exchange(
            workspace, messages, env={**os.environ, "HOME": str(test_home)}, rootUri=workspace.as_uri(),
        )

        for line, (source, target, description) in enumerate(cases):
            hover = results[10 + line]
            destination = results[30 + line]
            if target is None:
                assert hover is None and destination is None, (source, hover, destination)
                continue
            assert hover["contents"]["kind"] == "markdown"
            assert description in hover["contents"]["value"], hover
            assert hover["range"]["start"]["line"] == line
            assert hover["range"]["end"]["character"] == source.index("!")
            assert destination == location(target.as_uri(), 0, 0, 0), destination
        readme_hover = results[10]["contents"]["value"]
        assert "## Examples\n\n```markdown\n![Preserve code](example.png)\n```" in readme_hover
        assert "## More\n\nComplete README." in readme_hover
        assert "[Badge](<#>)" not in readme_hover
        assert f"[Badge](<{readme.as_uri()}>)" in readme_hover
        assert f"[Guide](<{guide.as_uri()}#L3>)" in readme_hover, readme_hover
        assert f"[continued]: <{guide.as_uri()}#L3>" in readme_hover
        assert f'[quick]: <{guide.as_uri()}#L3> "Guide"' in readme_hover
        assert f"[Handbook](<{guide.as_uri()}>)" in readme_hover
        assert f"[More](<{readme.as_uri()}#L14>)" in readme_hover
        assert "[External](<https://example.invalid/doc?v=1#section>)" in readme_hover
        assert "> **ℹ️ Note**\n>\n> Note body." in readme_hover
        assert "> **💡 Tip**\n>\n> Tip body." in readme_hover
        assert "> **❗ Important**\n>\n> Important body." in readme_hover
        assert f"> **⚠️ Warning**\n>\n> Warning body with [guide](<{guide.as_uri()}>)." in readme_hover
        assert "> > **🛑 Caution**\n> >\n> > Nested caution." in readme_hover
        assert "> ```markdown\n> [!NOTE]\n> ```" in readme_hover
        assert "> [!CUSTOM]\n> Unknown marker." in readme_hover
        assert "[Escape](" not in readme_hover
        assert readme_hover.endswith(
            f"\n\n---\n\n[Changelog](<{changelog.as_uri()}>) · [License](<{license_file.as_uri()}>) · "
            f"[Repository](<https://github.com/example/fixture>) · [README](<{readme.as_uri()}>)"
            " · [View on pkgr.art](<https://fixture.pkgr.art/>)"
        ), readme_hover
        assert results[12]["contents"]["value"].startswith("`fixture` · `1.0.0`")
        module_hover = results[13]["contents"]["value"]
        assert module_hover.startswith("`fixture/reporter` · `2.0.0`")
        assert module_hover.endswith("[View on pkgr.art](<https://fixture.pkgr.art/>)")


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-packages.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        workspace.mkdir()
        test_home = base / "home"
        packages = test_home / ".arturo" / "packages"
        cache = packages / "cache"
        uri = (workspace / "main.art").as_uri()
        newest = package(
            cache, "fixture", "1.10.0",
            'write "executed" "source-marker.txt"\n'
            'export module [\n'
            '    privateName: method [][1]\n'
            '    fromPackage: method.public [x][x]\n'
            ']!\n',
            entry="src/api.art",
            descriptor='entry: "this-is-overridden-by-the-installed-spec"\n',
        )
        spec = packages / "specs" / "fixture" / "1.10.0.art"
        spec.parent.mkdir(parents=True)
        spec.write_text(
            'write "executed" "descriptor-marker.txt"\n'
            'entry: {src/api} ; static entry\n',
            encoding="utf-8",
        )
        older = package(cache, "fixture", "1.2.0", "fromPackage: function [x][x]\n")
        preview = package(cache, "fixture", "2.0.0-rc.1", "\nfromPackage: function [x][x]\n")
        custom = package(cache, "fixture", "3.0.0-custom.2+build-tag", "fromPackage: 3\n")
        package(cache, "fixture", "not-a-version", "fromPackage: 0\n")
        second = package(
            cache, "second", "1.0.0", "api: module [\n  fromPackage: method.public [x][x]\n]\nexport api!\n",
            entry="entry.art", descriptor='entry: "./entry.art"\n',
        )
        package(
            cache, "dynamic", "1.0.0", "fromPackage: 0\n",
            descriptor='entry: "main" ++ ".art"\n',
        )
        escaped = cache / "escaped" / "1.0.0"
        escaped.mkdir(parents=True)
        outside = base / "outside.art"
        outside.write_text("fromPackage: 0\n", encoding="utf-8")
        (escaped / "info.art").write_text(f'entry: "{outside}"\n', encoding="utf-8")
        linked = cache / "linked" / "1.0.0"
        linked.mkdir(parents=True)
        (linked / "main.art").symlink_to(outside)
        redirected_version = cache / "redirected" / "1.0.0"
        redirected_version.parent.mkdir()
        redirected_version.symlink_to(newest.parents[1], target_is_directory=True)
        shadowed = (workspace / "shadow.art")
        shadowed.write_text("localName: 1\n", encoding="utf-8")
        package(cache, "shadow", "1.0.0", "fromPackage: 0\n")

        normal = 'import "fixture"!\nprint fromPackage 1'
        cases = [
            (1, normal, 1, location(newest.as_uri(), 3, 4, 11)),
            (2, "import 'fixture!\nprint privateName", 1, None),
            (3, 'import.version:1.2.0 {fixture}!\nprint fromPackage 1', 1, location(older.as_uri(), 0, 0, 11)),
            (4, 'import.min.version:1.1.0 "fixture"!\nprint fromPackage 1', 1, location(newest.as_uri(), 3, 4, 11)),
            (5, 'import.version:2.0.0-rc.1 "fixture"!\nprint fromPackage 1', 1, location(preview.as_uri(), 1, 0, 11)),
            (6, 'import "second"!\nprint fromPackage 1', 1, location(second.as_uri(), 1, 2, 11)),
            (7, 'import "second"!\n' + normal, 2, None),
            (8, 'import "fixture"!\n' + normal, 2, location(newest.as_uri(), 3, 4, 11)),
            (9, 'import "missing"!\nprint fromPackage 1', 1, None),
            (10, 'import "dynamic"!\nprint fromPackage 1', 1, None),
            (11, 'import "escaped"!\nprint fromPackage 1', 1, None),
            (12, 'import "linked"!\nprint fromPackage 1', 1, None),
            (13, 'import.version:1.0.0 "redirected"!\nprint fromPackage 1', 1, None),
            (14, '; import "fixture"!\nvalue: [import "fixture"!]\nprint fromPackage 1', 2, None),
            (15, 'print fromPackage 1\nimport "fixture"!', 0, None),
            (16, 'import.latest "fixture"!\nprint fromPackage 1', 1, None),
            (17, 'import.lean "fixture"!\nprint fromPackage 1', 1, None),
            (18, 'import "shadow"!\nprint fromPackage 1', 1, None),
            (19, 'import.version:99.0.0 "fixture"!\nprint fromPackage 1', 1, None),
            (20, 'import "https://example.invalid/fixture"!\nprint fromPackage 1', 1, None),
            (23, 'import.version:3.0.0-custom.2+build-tag "fixture"!\nprint fromPackage 1',
             1, location(custom.as_uri(), 0, 0, 11)),
            (21, 'import "fixture"!\nfromPackage: 2\nprint fromPackage', 2, location(uri, 1, 0, 11)),
        ]
        messages = []
        for request, source, line, _ in cases:
            messages.extend([opened(uri, source, request), definition(request, uri, line, 8)])
        messages.extend([
            opened(uri, normal, 22),
            opened(newest.as_uri(), newest.read_text(encoding="utf-8")),
            change(newest.as_uri(), 2, edit(0, 0, 0, 0, "\n")),
            definition(22, uri, 1, 8),
        ])
        environment = {**os.environ, "HOME": str(test_home)}
        results = exchange(workspace, messages, env=environment, rootUri=workspace.as_uri())
        for request, _, _, expected in cases:
            assert results[request] == expected, (request, results[request])
        assert results[22] == location(newest.as_uri(), 4, 4, 11), results[22]
        assert not (workspace / "descriptor-marker.txt").exists()
        assert not (workspace / "source-marker.txt").exists()
        assert not (cache / "missing").exists()

        missing = 'import.version:4.0.0-local.2+custom "fixture"!\n'
        name_start = missing.index('"')
        name_end = missing.rindex('"') + 1
        span = location(uri, 0, name_start, name_end - name_start)["range"]
        issue = {
            "range": span, "source": "ArtSP", "severity": 1, "code": "missing-package",
            "message": "Arturo package fixture 4.0.0-local.2+custom is not installed. "
                       "Installed versions: 1.10.0, 1.2.0, 2.0.0-rc.1, 3.0.0-custom.2+build-tag. "
                       "Run `arturo --package install fixture 4.0.0-local.2+custom` to install it.",
            "data": {"version": 1},
        }
        action = {
            "id": 1, "method": "textDocument/codeAction",
            "params": {"textDocument": {"uri": uri}, "range": span,
                       "context": {"diagnostics": [issue], "only": ["quickfix"]}},
        }
        notifications = []
        response = exchange(
            workspace,
            [opened(uri, missing), action, {"method": "artsp/packagesChanged"}, change(uri, 2, {"text": normal}),
             {**action, "id": 2}],
            env=environment, notifications=notifications, rootUri=workspace.as_uri(),
            initializationOptions={"packageInstallQuickFix": True, "packageLatestQuickFix": True},
        )
        title = "Install Arturo package fixture 4.0.0-local.2+custom"
        exact, latest, remove, ignore = response[1]
        assert exact == {
            "title": title, "kind": "quickfix", "diagnostics": [issue],
            "command": {"title": title, "command": "arturo.package.installFromArtSP",
                        "arguments": ["fixture", "4.0.0-local.2+custom"]},
        }, response
        assert latest["command"]["arguments"] == [
            "fixture", None, True, {"uri": uri, "version": 1, "position": span["start"]},
        ], latest
        assert remove["title"] == "Remove import" and ignore["title"] == "Add ignore comment"
        assert response[2] == []
        assert all(issue in message["params"]["diagnostics"] for message in notifications[:2])
        assert not any(item["code"] == "missing-package" for item in notifications[-1]["params"]["diagnostics"])
        standard_client = exchange(
            workspace, [opened(uri, missing), action], env=environment, rootUri=workspace.as_uri(),
        )
        assert [fix["title"] for fix in standard_client[1]] == ["Remove import", "Add ignore comment"]

    package_import_navigation()
    print("ArtSP installed package navigation, documentation, and filesystem boundary tests passed")


if __name__ == "__main__":
    main()
