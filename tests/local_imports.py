import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from stdio import change, decode, edit, encode


ROOT = Path(__file__).resolve().parents[1]


def opened(uri, text, version=1):
    return {"method": "textDocument/didOpen", "params": {
        "textDocument": {"uri": uri, "text": text, "version": version},
    }}


def definition(request, uri, line, column):
    return {"id": request, "method": "textDocument/definition", "params": {
        "textDocument": {"uri": uri}, "position": {"line": line, "character": column},
    }}


def exchange(workspace, messages, *, env=None, notifications=None, **initialize):
    messages = [
        {"id": 0, "method": "initialize", "params": initialize},
        *messages,
        {"id": 99, "method": "shutdown"},
        {"method": "exit"},
    ]
    process = subprocess.run(
        [ROOT / "bin" / "artsp", "--stdio"],
        cwd=workspace,
        env=env,
        input=b"".join(map(encode, messages)),
        capture_output=True,
        timeout=10,
        check=True,
    )
    assert not process.stderr, process.stderr.decode()
    responses = {}
    for message in decode(process.stdout):
        if "id" in message:
            assert "error" not in message, message
            responses[message["id"]] = message["result"]
        elif notifications is not None:
            notifications.append(message)
    return responses


def location(uri, line, column, length):
    return {"uri": uri, "range": {
        "start": {"line": line, "character": column},
        "end": {"line": line, "character": column + length},
    }}


def transitive_imports():
    with tempfile.TemporaryDirectory(prefix="artsp-transitive-imports.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        modules = workspace / "modules"
        modules.mkdir(parents=True)
        outside = base / "other-root"
        outside.mkdir()
        (outside / "outside.art").write_text("outside: 1\n", encoding="utf-8")
        (outside / "redirected.art").write_text("redirected: 1\n", encoding="utf-8")
        (modules / "link.art").symlink_to(outside / "redirected.art")

        main = (workspace / "main.art").as_uri()
        helper = modules / "helper.art"
        helper_source = (
            "import ./{shared.art}!\n"
            "import ./{link.art}!\n"
            "import ./{../../other-root/outside.art}!\n"
        )
        helper.write_text(helper_source, encoding="utf-8")
        shared = modules / "shared.art"
        shared_source = (
            "import ./{helper.art}!\n"
            "import ./{../main.art}!\n"
            "double: function [value][value * 2]\n"
        )
        shared.write_text(shared_source, encoding="utf-8")
        (modules / "alternate.art").write_text("import ./{./shared.art}!\n", encoding="utf-8")
        (modules / "other.art").write_text("double: function [value][value]\n", encoding="utf-8")
        (modules / "another.art").write_text("import ./{other.art}!\n", encoding="utf-8")

        source = (
            "import ./{modules/helper.art}!\n"
            "import ./{modules/alternate.art}!\n"
            "print double 5\nprint missing\nprint outside\nprint redirected\n"
        )
        direct = "import ./{modules/other.art}!\n"
        ambiguous = "import ./{modules/another.art}!\n"
        results = exchange(
            workspace,
            [
                opened(main, source),
                definition(1, main, 2, 8),
                definition(2, main, 3, 8),
                definition(3, main, 4, 8),
                definition(4, main, 5, 8),
                opened(main, direct + source, 2),
                definition(5, main, 3, 8),
                opened(main, ambiguous + source, 3),
                definition(6, main, 3, 8),
                opened(main, "import ./{modules/helper.art}!\nprint double 5", 4),
                opened(shared.as_uri(), shared_source),
                change(shared.as_uri(), 2, edit(0, 0, 0, 0, "\n")),
                definition(7, main, 1, 8),
                opened(helper.as_uri(), helper_source),
                change(helper.as_uri(), 2, {"text": "import ./{other.art}!\n"}),
                definition(8, main, 1, 8),
            ],
            workspaceFolders=[
                {"uri": workspace.as_uri(), "name": "workspace"},
                {"uri": outside.as_uri(), "name": "other root"},
            ],
        )

        other = (modules / "other.art").as_uri()
        assert results[1] == location(shared.as_uri(), 2, 0, 6), results[1]
        assert all(results[request] is None for request in (2, 3, 4, 6)), results
        assert results[5] == location(other, 0, 0, 6), results[5]
        assert results[7] == location(shared.as_uri(), 3, 0, 6), results[7]
        assert results[8] == location(other, 0, 0, 6), results[8]


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-local-imports.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        workspace.mkdir()
        origin = workspace / "main.art"
        helper = workspace / "helper + values.art"
        helper.write_text('print "🌍" calculate: function [price][price * 2]\n'
                          'write "executed" "marker.txt"\n', encoding="utf-8")
        duplicate = workspace / "duplicate.art"
        duplicate.write_text("calculate: function [price][price]\n", encoding="utf-8")
        outside = base / "outside.art"
        outside.write_text("outside: 1\n", encoding="utf-8")
        (workspace / "link.art").symlink_to(outside)
        os.mkfifo(workspace / "pipe.art")

        uri, target = origin.as_uri(), helper.as_uri()
        source = 'import relative "helper + values.art"!\nresult: calculate 5'
        scenarios = [
            opened(uri, source),
            definition(1, uri, 1, 10),
            opened(target, "\ncalculate: function [price][price * 3]"),
            definition(2, uri, 1, 10),
            opened(uri, 'import ./{helper + values.art}!\ncalculate: 10\nprint calculate', 2),
            definition(3, uri, 2, 9),
            opened(uri, 'import ./{helper + values.art}!\nimport ./{duplicate}!\nprint calculate', 3),
            definition(4, uri, 2, 9),
            opened(uri, 'import relative "../outside.art"!\nimport ./{link.art}!\nprint outside', 4),
            definition(5, uri, 2, 8),
            opened(uri, 'import ./{pipe.art}!\nprint unknown', 5),
            definition(6, uri, 1, 8),
            opened(uri, '; import ./{helper + values.art}!\n'
                        'print "import relative helper"\n'
                        'data: [import ./{helper + values.art}!]\nprint calculate', 6),
            definition(7, uri, 3, 9),
            opened(uri, 'print calculate\nimport ./{helper + values.art}!', 7),
            definition(8, uri, 0, 9),
            opened(uri, 'import ./{helper + values.art}!\nprint calculate', 8),
            definition(9, uri, 1, 9),
            opened(uri, 'note: « import ./{helper + values.art}!\n'
                        'html: {<b>{nested}</b> import ./{helper + values.art}!}\n'
                        'data: #[value: import ./{helper + values.art}!]\n'
                        'values: @[import ./{helper + values.art}!]\n'
                        'print calculate', 9),
            definition(10, uri, 4, 9),
        ]
        results = exchange(
            workspace, scenarios, workspaceFolders=[{"uri": workspace.as_uri(), "name": "test"}],
        )
        assert results[1] == location(target, 0, 11, 9), results[1]
        assert results[2] == location(target, 1, 0, 9), results[2]
        assert results[3] == location(uri, 1, 0, 9), results[3]
        assert all(results[request] is None for request in range(4, 9)), results
        assert results[9] == location(target, 1, 0, 9), results[9]
        assert results[10] is None
        assert not (workspace / "marker.txt").exists()

        without_root = exchange(workspace, [opened(uri, source), definition(1, uri, 1, 10)])
        assert without_root[1] is None
        with_root_uri = exchange(
            workspace, [opened(uri, source), definition(1, uri, 1, 10)], rootUri=workspace.as_uri(),
        )
        assert with_root_uri[1] == location(target, 0, 11, 9), with_root_uri

    transitive_imports()
    print("ArtSP local import navigation and filesystem boundary tests passed")


if __name__ == "__main__":
    main()
