import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import ROOT, location, opened
from packages import package
from recovery import StdioClient
from stdio import encode


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-rename.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        workspace.mkdir()
        home = base / "home"
        package(home / ".arturo/packages/cache", "fixture", "1.0.0", "packageValue: 1")
        helper = workspace / "helpers.art"
        helper.write_text("doubleValue: function [x][x * 2]\nprint doubleValue 1", encoding="utf-8")
        (workspace / "bridge.art").write_text("import ./{helpers}!", encoding="utf-8")
        caller = workspace / "caller.art"
        caller.write_text("import ./{bridge}!\nprint doubleValue 2", encoding="utf-8")
        main = workspace / "main.art"
        source = "import ./{helpers}!\nprint doubleValue 3"

        with subprocess.Popen([ROOT / "bin/artsp", "--stdio"], cwd=workspace,
                              env={**os.environ, "HOME": str(home)}, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            client = StdioClient(process)

            def request(method, **params):
                client.send(encode({"id": 1, "method": method, "params": params}))
                while True:
                    message = client.receive()
                    if "id" in message:
                        return message
                    assert message["method"] == "textDocument/publishDiagnostics", message

            def rename(name):
                return request("textDocument/rename", textDocument={"uri": main.as_uri()},
                               position={"line": 1, "character": 8}, newName=name)

            try:
                request("initialize", rootUri=workspace.as_uri(), capabilities={
                    "workspace": {"workspaceEdit": {"documentChanges": True}},
                })
                client.send(encode(opened(main.as_uri(), source, 7)))
                prepared = request("textDocument/prepareRename", textDocument={"uri": main.as_uri()},
                                   position={"line": 1, "character": 8})
                assert prepared["result"]["placeholder"] == "doubleValue", prepared
                result = rename("twiceValue")
                changes = result["result"]["documentChanges"]
                by_uri = {item["textDocument"]["uri"]: item for item in changes}
                assert set(by_uri) == {main.as_uri(), helper.as_uri(), caller.as_uri()}, result
                assert by_uri[main.as_uri()]["textDocument"]["version"] == 7
                assert by_uri[helper.as_uri()]["textDocument"]["version"] is None
                assert by_uri[caller.as_uri()]["textDocument"]["version"] is None
                assert by_uri[main.as_uri()]["edits"] == [{"range": location(main.as_uri(), 1, 6, 11)["range"],
                                                         "newText": "twiceValue"}]
                assert len(by_uri[helper.as_uri()]["edits"]) == 2

                client.send(encode(opened(caller.as_uri(), "import ./{bridge}!\n\nprint doubleValue 9", 11)))
                dirty = rename("twiceValue")["result"]["documentChanges"]
                dirty_caller = next(item for item in dirty if item["textDocument"]["uri"] == caller.as_uri())
                assert dirty_caller["textDocument"]["version"] == 11
                assert dirty_caller["edits"][0]["range"] == location(caller.as_uri(), 2, 6, 11)["range"]

                conflict = workspace / "conflict.art"
                for text, reason in [
                    ("import ./{helpers}!\nprint doubleValue 1\ntwiceValue: 1", "already occurs"),
                    ("import ./{helpers}!\nprint twiceValue 1", "already occurs"),
                    ("import chosenPackage\nprint doubleValue 1", "import"),
                    ("var 'doubleValue", "literal or a path"),
                    ('var "doubleValue"', "literal or a path"),
                    ("print doubleValue 1", "cannot resolve"),
                    ("var computedName\nprint doubleValue 1", "dynamic symbol lookup"),
                    ("; " + "x" * 65536, f"Cannot index this Arturo file: {conflict}"),
                ]:
                    conflict.write_text(text, encoding="utf-8")
                    rejected = rename("twiceValue")
                    assert rejected["error"]["code"] == -32602, rejected
                    assert reason in rejected["error"]["message"], rejected
                conflict.unlink()
                assert rename("print")["error"]["code"] == -32602
                assert "result" in rename("twiceValue")

                unrelated = workspace / "unrelated"
                unrelated.mkdir()
                for index in range(520):
                    (unrelated / f"example{index}.art").write_text(
                        "import computedName\ntwiceValue: 1", encoding="utf-8",
                    )
                (workspace / "outside.art").symlink_to(base / "external.art")
                assert "result" in rename("twiceValue")

                client.send(encode(opened(main.as_uri(), "import {fixture}!\nprint packageValue", 8)))
                rejected = rename("otherValue")
                assert "Installed package" in rejected["error"]["message"], rejected
                assert request("shutdown")["result"] is None
                client.send(encode({"method": "exit"}))
                assert process.wait(timeout=5) == 0
                assert not process.stderr.read()
            finally:
                if process.poll() is None:
                    process.kill()

    print("ArtSP cross-file rename safety and versioned edit tests passed")


if __name__ == "__main__":
    main()
