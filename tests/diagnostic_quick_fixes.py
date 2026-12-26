import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import exchange, location, opened
from stdio import change


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-diagnostic-fixes.") as temporary:
        workspace = Path(temporary)
        uri = (workspace / "main.art").as_uri()
        source = 'import ./{legacy}! ; keep this\r\nprint.bogus 1\r\n'
        import_span = location(uri, 0, 7, 10)["range"]
        attribute_span = location(uri, 1, 5, 6)["range"]

        def actions(request, code, span, message, severity, version=1):
            diagnostic = {"code": code, "range": span, "message": message,
                          "severity": severity, "source": "ArtSP", "data": {"version": version}}
            return {"id": request, "method": "textDocument/codeAction", "params": {
                "textDocument": {"uri": uri}, "range": span,
                "context": {"diagnostics": [diagnostic], "only": ["quickfix"]},
            }}

        notifications = []
        results = exchange(workspace, [
            opened(uri, source),
            actions(1, "missing-local-import", import_span, "Cannot resolve local import: legacy", 1),
            actions(2, "unknown-attribute", attribute_span, "Unknown attribute bogus on print", 2),
            actions(3, "missing-local-import", import_span, "Cannot resolve local import: legacy", 1, 0),
            change(uri, 2, {"text": source.replace("; keep this",
                   "; artsp: ignore missing-local-import ; keep this")}),
            change(uri, 3, {"text": "result: prcie 4 print.bogus 1 ; artsp: ignore unknown-attribute "
                                   "; artsp: ignore unresolved-call"}),
            change(uri, 4, {"text": "import ./{legacy}! print 1"}),
            actions(4, "missing-local-import", import_span, "Cannot resolve local import: legacy", 1, 4),
        ], rootUri=workspace.as_uri(), notifications=notifications)

        def edit(action):
            change, = action["edit"]["documentChanges"]
            assert change["textDocument"] == {"uri": uri, "version": 1}
            edit, = change["edits"]
            return edit

        missing, warning = notifications[0]["params"]["diagnostics"][::-1]
        assert missing["code"] == "missing-local-import" and missing["severity"] == 1
        assert warning["code"] == "unknown-attribute" and warning["severity"] == 2
        remove, ignore = results[1]
        assert remove["title"] == "Remove import"
        assert edit(remove) == {"range": location(uri, 0, 0, 19)["range"], "newText": ""}
        assert edit(ignore) == {"range": location(uri, 0, 19, 0)["range"],
                               "newText": "; artsp: ignore missing-local-import "}
        ignore_warning, = results[2]
        assert edit(ignore_warning)["newText"] == " ; artsp: ignore unknown-attribute"
        assert results[3] == []
        assert [action["title"] for action in results[4]] == ["Add ignore comment"], results[4]
        assert [issue["code"] for issue in notifications[1]["params"]["diagnostics"]] == ["unknown-attribute"]
        assert notifications[2]["params"]["diagnostics"] == []
    print("ArtSP diagnostic ignore and import removal Quick Fix tests passed")


if __name__ == "__main__":
    main()
