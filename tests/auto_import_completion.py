import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from imported_completion import completion
from local_imports import exchange, location, opened
from stdio import change, completion_items


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-auto-import.") as temporary:
        root = Path(temporary)
        workspace = root / "workspace"
        library = workspace / "lib"
        library.mkdir(parents=True)
        nested = workspace / "examples"
        nested.mkdir()
        helper = library / "math.art"
        helper_source = (
            "calculate: function [value :integer][value * 2]\n"
            "show: function [value][print value]\n"
            "duplicate: function [value][value]\n"
            "outer: function [][privateNested: function [][1]]\n"
        )
        helper.write_text(helper_source, encoding="utf-8")
        (library / "other.art").write_text("duplicate: function [value][value]\n", encoding="utf-8")
        outside = root / "outside.art"
        outside.write_text("outsideCall: function [value][value]\n", encoding="utf-8")
        (library / "redirect.art").symlink_to(outside)
        unrelated = workspace / "extra.art"
        unrelated.write_text("extraValue: 1\n", encoding="utf-8")
        main_uri = (workspace / "main.art").as_uri()
        start_uri = (workspace / "start.art").as_uri()
        nested_uri = (nested / "main.art").as_uri()
        results = exchange(workspace, [
            opened(main_uri, "import ./{extra}!\r\nprint cal 5"),
            completion(12, main_uri, 1, 7),
            completion(13, main_uri, 1, 8),
            completion(1, main_uri, 1, 9),
            opened(start_uri, "cal 5"),
            completion(2, start_uri, 0, 3),
            opened(nested_uri, "print cal 5"),
            completion(3, nested_uri, 0, 9),
            change(main_uri, 2, {"text": "import ./{lib/math}!\nprint cal 5"}),
            completion(4, main_uri, 1, 9),
            change(main_uri, 3, {"text": "print cal 5\nimport ./{lib/math}!"}),
            completion(5, main_uri, 0, 9),
            change(main_uri, 4, {"text": "dup\nprivateN\noutsideC\nvalues: [cal]"}),
            completion(6, main_uri, 0, 3),
            completion(7, main_uri, 1, 8),
            completion(8, main_uri, 2, 8),
            completion(9, main_uri, 3, 12),
            opened(helper.as_uri(), "calculateUnsaved: function [value][value]\n"),
            completion(10, nested_uri, 0, 9),
            change(nested_uri, 2, {"text": "show: function [][calculateUnsaved: 1\n    print cal]"}),
            completion(11, nested_uri, 1, 13),
        ], rootUri=workspace.as_uri())

        fix_uri = (workspace / "fix.art").as_uri()
        fix_source = "show 5\nduplicate 5"
        fix_requests = [opened(fix_uri, fix_source, 4)]
        for request, name in enumerate(("show", "duplicate"), start=1):
            span = location(fix_uri, request - 1, 0, len(name))["range"]
            fix_requests.append({
                "id": request, "method": "textDocument/codeAction", "params": {
                    "textDocument": {"uri": fix_uri}, "range": span, "context": {
                        "only": ["quickfix"], "diagnostics": [{
                            "range": span, "severity": 1, "code": "unresolved-call",
                            "source": "ArtSP", "message": f"Unresolved call: {name}", "data": {"version": 4},
                        }],
                    },
                },
            })
        fix_requests.append(change(fix_uri, 5, {"text": "import {./lib/math.art}!\n" + fix_source}))
        notifications = []
        fixes = exchange(workspace, fix_requests, rootUri=workspace.as_uri(), notifications=notifications)
        action, = [item for item in fixes[1] if item["title"].startswith("Import ")]
        assert action["title"] == "Import show from ./lib/math.art" and action["isPreferred"]
        assert action["edit"]["documentChanges"] == [{
            "textDocument": {"uri": fix_uri, "version": 4},
            "edits": [{"range": location(fix_uri, 0, 0, 0)["range"],
                       "newText": "import {./lib/math.art}!\n"}],
        }], action
        assert not any(item["title"].startswith("Import ") for item in fixes[2]), fixes[2]
        assert notifications[-1]["params"]["diagnostics"] == [], notifications

        def selected(request, label):
            return next(item for item in completion_items(results[request]) if item["label"] == label)

        def labels(request):
            return {item["label"] for item in completion_items(results[request])}

        assert results[12]["isIncomplete"] is True
        assert "calculate" not in labels(12)
        assert selected(13, "calculate")["additionalTextEdits"]
        main = selected(1, "calculate")
        assert main["detail"].endswith("Add import"), main
        assert main["additionalTextEdits"] == [{
            "range": {"start": {"line": 1, "character": 0}, "end": {"line": 1, "character": 0}},
            "newText": "import {./lib/math.art}!\r\n",
        }], main
        first = selected(2, "calculate")
        assert first["textEdit"] == {
            "range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 3}},
            "newText": "import {./lib/math.art}!\ncalculate",
        }, first
        assert "additionalTextEdits" not in first
        child = selected(3, "calculate")
        assert child["additionalTextEdits"][0]["newText"] == "import {../lib/math.art}!\n"
        assert "additionalTextEdits" not in selected(4, "calculate")
        for request, label in [(5, "calculate"), (6, "duplicate"), (7, "privateNested"),
                               (8, "outsideCall"), (9, "calculate"), (10, "calculate"),
                               (11, "calculateUnsaved")]:
            assert label not in labels(request), (request, labels(request))
        assert selected(10, "calculateUnsaved")["detail"].endswith("Add import")

        # Execute only the synthetic fixture created by this test.
        program = nested / "verify.art"
        program.write_text(child["additionalTextEdits"][0]["newText"] + "print calculate 5",
                           encoding="utf-8")
        output = subprocess.check_output(["arturo", "--colorless", program], cwd=nested, text=True)
        assert output.strip() == "10", output
    print("ArtSP workspace auto-import completion tests passed")


def large_workspace():
    with tempfile.TemporaryDirectory(prefix="artsp-auto-import-large.") as root:
        workspace = Path(root)
        examples = workspace / "examples"
        examples.mkdir()
        for number in range(513):
            (examples / f"{number:04}.art").write_text("data: 1\n", encoding="utf-8")
        (examples / "other.art").write_text("show: $[x][print x]\n", encoding="utf-8")
        (workspace / "helpers.art").write_text(
            "show: $[x][print x]\ncalculate: $[x][x * 2]\n", encoding="utf-8",
        )
        uri = (workspace / "main.art").as_uri()
        source = "print cal\nsho"
        replies = exchange(workspace, [
            opened(uri, source), completion(1, uri, 0, 9), completion(2, uri, 1, 3),
        ], rootUri=workspace.as_uri())
        for request, name in [(1, "calculate"), (2, "show")]:
            candidate, = [item for item in completion_items(replies[request]) if item["label"] == name]
            assert candidate["additionalTextEdits"][0]["newText"] == "import {./helpers.art}!\n", candidate


if __name__ == "__main__":
    main()
