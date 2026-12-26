import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import definition, exchange, location, opened
from packages import package
from stdio import change


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-unitt.") as directory:
        root = Path(directory)
        workspace = root / "workspace"
        workspace.mkdir()
        home = root / "home"
        cache = home / ".arturo" / "packages" / "cache"
        unitt = package(
            cache, "unitt", "4.0.1",
            "export module [\n"
            "    describe: method.public [description actions][null]\n"
            "    it: method.public [description action][null]\n"
            "    expects: method.public [expression][null]\n"
            "]!\n",
        )
        helper = workspace / "helpers.art"
        helper_source = "calculate: function [price quantity][price * quantity]\n"
        helper.write_text(helper_source, encoding="utf-8")
        uri = (workspace / "example.spec.art").as_uri()
        source = (
            "import.version:4.0.1 {unitt}!\n"
            "import ./{helpers}!\n"
            "double: function [value][value * 2]\n"
            'describe "Arturo" [\n'
            '    it "runs code" [\n'
            "        expects (double 5) 10\n"
            "        expects (calculate 10 5) 50\n"
            "        tripleVal 4\n"
            "    ]\n"
            "]\n"
            "data: [tripleVal 4]\n"
            "tripleVal 4\n"
            "tripleVal 4 print.bogus 1 ; artsp: ignore unresolved-call\n"
            'tripleVal "; artsp: ignore unresolved-call"\n'
        )
        notifications = []
        replies = exchange(workspace, [
            opened(uri, source),
            definition(1, uri, 3, 2),
            definition(2, uri, 4, 5),
            definition(3, uri, 5, 9),
            definition(4, uri, 5, 18),
            definition(5, uri, 6, 19),
            opened(helper.as_uri(), helper_source + "tripleVal: function [value][value * 3]\n"),
            change(uri, 2, {"text": source}),
        ], rootUri=workspace.as_uri(), env={**os.environ, "HOME": str(home)},
           notifications=notifications)

        assert replies[1] == location(unitt.as_uri(), 1, 4, 8), replies[1]
        assert replies[2] == location(unitt.as_uri(), 2, 4, 2), replies[2]
        assert replies[3] == location(unitt.as_uri(), 3, 4, 7), replies[3]
        assert replies[4] == location(uri, 2, 0, 6), replies[4]
        assert replies[5] == location(helper.as_uri(), 0, 0, 9), replies[5]
        before, after = [event["params"]["diagnostics"] for event in notifications
                         if event["params"]["uri"] == uri]
        assert [issue["code"] for issue in after] == ["unknown-attribute"], after
        assert after[0]["range"]["start"]["line"] == 12
        calls = [issue for issue in before if issue["code"] == "unresolved-call"]
        assert [issue for issue in before if issue["code"] != "unresolved-call"] == after
        assert [issue["range"] for issue in calls] == [
            location(uri, 7, 8, 9)["range"],
            location(uri, 11, 0, 9)["range"],
            location(uri, 13, 0, 9)["range"],
        ]
        assert all(issue["message"] == "Unresolved call: tripleVal" for issue in calls)
        assert all(issue["severity"] == 1 for issue in calls), calls
    print("ArtSP Unitt navigation and unresolved call tests passed")


def quick_fixes():
    with tempfile.TemporaryDirectory(prefix="artsp-unresolved-actions.") as path:
        root = Path(path)
        uri = (root / "main.art").as_uri()
        source = "check: function [][\r\n    tripleVal 4 5 ; runtime binding\r\n]\r\n"

        def actions(request, version, line=1, column=4):
            span = location(uri, line, column, 9)["range"]
            diagnostic = {
                "code": "unresolved-call", "message": "Unresolved call: tripleVal",
                "range": span, "severity": 1, "source": "ArtSP", "data": {"version": version},
            }
            return {"id": request, "method": "textDocument/codeAction", "params": {
                "textDocument": {"uri": uri}, "range": span,
                "context": {"diagnostics": [diagnostic], "only": ["quickfix"]},
            }}

        notifications = []
        replies = exchange(root, [
            opened(uri, source),
            actions(1, 1),
            actions(2, 0),
            change(uri, 2, {"text": source.replace(
                "; runtime binding", "; artsp: ignore unresolved-call ; runtime binding",
            )}),
            actions(3, 2),
            change(uri, 3, {"text": "check: function [][tripleVal 4]"}),
            actions(4, 3, line=0, column=19),
        ], rootUri=root.as_uri(), notifications=notifications)

        ignore, create = replies[1]
        assert replies[2] == replies[3] == []
        assert ignore["title"] == "Add ignore comment"
        assert create["title"] == "Create definition in this scope"
        for action, column, replacement in [
            (ignore, 18, "; artsp: ignore unresolved-call "),
            (create, 4, "tripleVal: function [arg1 arg2][null]\r\n    "),
        ]:
            edit, = action["edit"]["documentChanges"]
            assert edit["textDocument"] == {"uri": uri, "version": 1}
            assert edit["edits"] == [{"range": location(uri, 1, column, 0)["range"],
                                      "newText": replacement}], edit
        assert notifications[-2]["params"]["diagnostics"] == []
        inline = replies[4][1]["edit"]["documentChanges"][0]["edits"]
        assert inline == [{"range": location(uri, 0, 19, 0)["range"],
                           "newText": "tripleVal: function [arg1][null] "}], inline
    print("ArtSP unresolved call Quick Fix tests passed")


if __name__ == "__main__":
    main()
    quick_fixes()
