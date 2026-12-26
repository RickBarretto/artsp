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
            "    it: method.public [description :string _action :block][\n"
            "        ;; description: « Run one test case.\n"
            "        ;; options: [\n"
            "        ;;     skip: :logical « Skip the case.\n"
            "        ;; ]\n"
            "        null\n"
            "    ]\n"
            "    expects: method.public [_expression :block][\n"
            "        ;; description: « Record an assertion.\n"
            "        ;; options: [\n"
            "        ;;     be: :literal « Choose the predicate.\n"
            "        ;; ]\n"
            "        null\n"
            "    ]\n"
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
        attributes_uri = (workspace / "attributes.spec.art").as_uri()
        attributes = source.replace('it "runs code"', 'it.skip: false "runs code"')
        attributes = attributes.replace("expects (double 5) 10", "expects.be: 'equal? @[double 5 10]")

        partial_uri = (workspace / "attribute-completion.spec.art").as_uri()
        partial = 'import.version:4.0.1 {unitt}!\ndescribe "Arturo" [\n    it.s\n    expects.b\n]\n'

        def at(request, method, line, column, document=uri):
            return {"id": request, "method": f"textDocument/{method}", "params": {
                "textDocument": {"uri": document}, "position": {"line": line, "character": column},
            }}

        notifications = []
        replies = exchange(workspace, [
            opened(uri, source),
            definition(1, uri, 3, 2),
            definition(2, uri, 4, 5),
            definition(3, uri, 5, 9),
            definition(4, uri, 5, 18),
            definition(5, uri, 6, 19),
            at(6, "hover", 4, 5),
            at(7, "hover", 5, 10),
            at(8, "signatureHelp", 4, len("    it ")),
            at(9, "signatureHelp", 4, len('    it "runs code" ')),
            at(10, "signatureHelp", 5, len("        expects ")),
            at(11, "signatureHelp", 6, len("        expects (calculate 10 ")),
            opened(attributes_uri, attributes),
            at(12, "signatureHelp", 4, len('    it.skip: false "runs code" '), attributes_uri),
            at(13, "signatureHelp", 5, len("        expects.be: 'equal? "), attributes_uri),
            at(14, "completion", 4, 8, attributes_uri),
            at(15, "completion", 5, 17, attributes_uri),
            at(16, "signatureHelp", 5, len("        expects.be:"), attributes_uri),
            at(17, "signatureHelp", 5, len("        expects.be: "), attributes_uri),
            opened(partial_uri, partial),
            at(18, "completion", 2, len("    it.s"), partial_uri),
            at(19, "completion", 3, len("    expects.b"), partial_uri),
            opened(helper.as_uri(), helper_source + "tripleVal: function [value][value * 3]\n"),
        ], rootUri=workspace.as_uri(), env={**os.environ, "HOME": str(home)},
           notifications=notifications)

        assert replies[1] == location(unitt.as_uri(), 1, 4, 8), replies[1]
        assert replies[2] == location(unitt.as_uri(), 2, 4, 2), replies[2]
        assert replies[3] == location(unitt.as_uri(), 9, 4, 7), replies[3]
        assert replies[4] == location(uri, 2, 0, 6), replies[4]
        assert replies[5] == location(helper.as_uri(), 0, 0, 9), replies[5]
        for hover, signature, summary in [
            (6, "it description :string _action :block", "Run one test case."),
            (7, "expects _expression :block", "Record an assertion."),
        ]:
            markdown = replies[hover]["contents"]["value"]
            assert signature in markdown and summary in markdown, markdown
        for request, name, parameter, index in [
            (8, "it", "description", 0), (9, "it", "action", 1),
            (10, "expects", "expression", 0), (11, "calculate", "quantity", 1),
            (12, "it", "action", 1), (13, "expects", "expression", 0),
        ]:
            response = replies[request]
            assert response["activeParameter"] == index, response
            signature, = response["signatures"]
            assert signature["label"].split()[0] == name, signature
            assert signature["parameters"][index]["label"] == parameter, signature
            assert parameter in signature["label"].split(), signature
            assert "_" + parameter not in signature["label"].split(), signature
        assert [item["label"] for item in replies[14]] == ["skip"]
        assert [item["label"] for item in replies[15]] == ["be"]
        assert "insertText" not in replies[15][0]
        for request in (16, 17):
            response = replies[request]
            assert response["activeParameter"] == 0, response
            signature, = response["signatures"]
            assert signature["label"] == "expects.be: :literal", signature
            assert signature["parameters"] == [
                {"label": ":literal", "documentation": "Choose the predicate."},
            ], signature
        flag, = replies[18]
        assert flag["label"] == "skip" and "insertText" not in flag, flag
        valued, = replies[19]
        assert valued["label"] == "be" and valued["insertText"] == "be: ", valued
        assert valued["command"]["command"] == "editor.action.triggerParameterHints"
        incomplete_uri = (workspace / "incomplete.spec.art").as_uri()
        incomplete = (
            'import.version:4.0.1 {unitt}!\n'
            'describe "Arturo" [\n'
            '    it.async\n'
            '    it "unfinished assertion" [\n'
            '        expects\n'
            '    ]\n'
            '    it "valid arrow form" [\n'
            '        expects -> true\n'
            '    ]\n'
            '    data: [expects]\n'
            ']\n'
        )
        unitt_diagnostics = []
        exchange(workspace, [
            opened(incomplete_uri, incomplete),
            change(incomplete_uri, 2, {"text": 'import.version:4.0.1 {unitt}!\ndescribe "Arturo" [\n    it.async '}),
            change(incomplete_uri, 3, {"text":
                   'import.version:4.0.1 {unitt}!\ndescribe "Arturo" [\n    it "typing" [\n        expects '}),
        ], rootUri=workspace.as_uri(), env={**os.environ, "HOME": str(home)},
           notifications=unitt_diagnostics)
        closed, typing_case, typing_assertion = [
            event["params"]["diagnostics"] for event in unitt_diagnostics
        ]
        assert [(issue["code"], issue["severity"], issue["message"]) for issue in closed] == [
            ("missing-argument", 2, "Possible missing argument for it: description"),
            ("missing-argument", 2, "Possible missing argument for expects: expression"),
        ], closed
        assert [issue["range"] for issue in closed] == [
            location(incomplete_uri, 2, 4, 2)["range"],
            location(incomplete_uri, 4, 8, 7)["range"],
        ]
        for typing in (typing_case, typing_assertion):
            assert typing and all(issue["code"] == "unclosed-delimiter" for issue in typing), typing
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
        assert all(issue["message"] ==
                   "Unresolved call: tripleVal. No declaration is visible from this file or its imports."
                   for issue in calls)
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
