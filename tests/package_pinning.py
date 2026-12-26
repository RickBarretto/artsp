import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import exchange, location, opened
from packages import package
from stdio import change


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-package-pinning.") as temporary:
        directory = Path(temporary)
        root = directory / "workspace"
        root.mkdir()
        home = directory / "home"
        cache = home / ".arturo" / "packages" / "cache"
        for version in ["1.2.0", "1.10.0", "2.0.0-rc.1"]:
            package(cache, "fixture", version, "fixtureValue: 1")
        uri = (root / "main.art").as_uri()
        unpinned = "import {fixture}!\nprint fixtureValue"
        pinned = unpinned.replace("import ", "import.version:1.10.0 ")
        minimum = unpinned.replace("import ", "import.min.version:4.0.0 ")
        span = location(uri, 0, 7, 9)["range"]

        def pin(request, document_version, package_version, column):
            return {"id": request, "method": "artsp/pinInstalledPackage", "params": {
                "uri": uri, "version": document_version, "position": {"line": 0, "character": column},
                "name": "fixture", "packageVersion": package_version,
            }}

        notifications = []
        result = exchange(root, [
            opened(uri, unpinned),
            {"id": 1, "method": "textDocument/codeAction", "params": {
                "textDocument": {"uri": uri}, "range": span, "context": {"diagnostics": [
                    {"code": "unpinned-package", "severity": 2, "range": span,
                     "message": "Arturo package version is not pinned: fixture",
                     "data": {"version": 1}},
                ], "only": ["quickfix"]},
            }},
            pin(2, 1, "1.10.0", 7),
            pin(3, 1, "3.0.0", 7),
            change(uri, 2, {"text": pinned}),
            pin(4, 1, "1.2.0", 7),
            pin(5, 2, "1.2.0", pinned.index("{")),
            change(uri, 3, {"text": minimum}),
            pin(6, 3, "1.10.0", minimum.index("{")),
        ], rootUri=root.as_uri(), env={**os.environ, "HOME": str(home)}, notifications=notifications,
           initializationOptions={"packageInstallQuickFix": True, "packageLatestQuickFix": True})

        local, remote, ignore = result[1]
        assert local["title"] == "Pin latest installed version 1.10.0", local
        expected = {"range": location(uri, 0, 6, 0)["range"], "newText": ".version:1.10.0"}
        assert local["edit"]["documentChanges"] == [
            {"textDocument": {"uri": uri, "version": 1}, "edits": [expected]},
        ]
        assert remote["command"]["arguments"] == [
            "fixture", None, True, {"uri": uri, "version": 1, "position": span["start"]},
        ]
        assert ignore["title"] == "Add ignore comment"
        assert result[2] == expected
        assert result[3] is result[4] is None
        assert result[5] == {
            "range": location(uri, 0, 6, len(".version:1.10.0"))["range"],
            "newText": ".version:1.2.0",
        }
        assert result[6] == {
            "range": location(uri, 0, 6, len(".min.version:4.0.0"))["range"],
            "newText": ".version:1.10.0",
        }
        before, after, unavailable = [message["params"]["diagnostics"] for message in notifications]
        issue, = before
        assert issue["code"] == "unpinned-package" and issue["severity"] == 2
        assert after == []
        assert [issue["code"] for issue in unavailable] == ["missing-package"]
    print("ArtSP package version pinning tests passed")


if __name__ == "__main__":
    main()
