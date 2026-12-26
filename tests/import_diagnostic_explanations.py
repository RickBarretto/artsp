import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import exchange, location, opened
from packages import package


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-import-explanations.") as temporary:
        root = Path(temporary)
        workspace = root / "workspace"
        workspace.mkdir()
        home = root / "home"
        cache = home / ".arturo" / "packages" / "cache"
        declaration = "calculate: function [value][value]\n"
        helper = workspace / "helper.art"
        helper.write_text(declaration, encoding="utf-8")
        legacy = workspace / "legacy.art"
        legacy.write_text(declaration, encoding="utf-8")
        (workspace / "bridge.art").write_text("import ./{legacy}!\n", encoding="utf-8")
        first = package(cache, "first", "1.0.0", declaration)
        second = package(cache, "second", "1.0.0", declaration)

        cases = {
            "ambiguous-local": "import ./{helper}!\nimport ./{legacy}!\ncalculate 5",
            "ambiguous-bare": "import ./{helper}!\nimport ./{legacy}!\ncalculate",
            "ambiguous-nested": "import ./{helper}!\nimport ./{legacy}!\nprint calculate 5",
            "ambiguous-package": "import {first}!\nimport {second}!\ncalculate 5",
            "missing-symbol": "import ./{helper}!\nmissingValue 5",
            "missing-package": "import {unknown}!\ncalculate 5",
            "wrong-version": "import.version:2.0.0 {first}!\ncalculate 5",
            "missing-bare": "import ./{helper}!\nmissingValue",
            "wrong-minimum": "import.min.version:2.0.0 {first}!\ncalculate 5",
            "nearest-local": "import ./{helper}!\nimport ./{bridge}!\ncalculate 5",
            "local-before-package": "import ./{helper}!\nimport {first}!\ncalculate 5",
        }
        notifications = []
        exchange(workspace, [opened((workspace / f"{name}.art").as_uri(), text)
                             for name, text in cases.items()],
                 env={**os.environ, "HOME": str(home)}, rootUri=workspace.as_uri(),
                 notifications=notifications)
        diagnostics = {
            Path(event["params"]["uri"]).stem: [
                issue for issue in event["params"]["diagnostics"] if issue["code"] != "unpinned-package"
            ]
            for event in notifications
        }

        local, = diagnostics["ambiguous-local"]
        assert local["code"] == "ambiguous-call" and local["severity"] == 1
        assert local["message"] == "Ambiguous call: calculate. Matching imports: helper.art, legacy.art."
        assert [item["location"] for item in local["relatedInformation"]] == [
            location(helper.as_uri(), 0, 0, 9), location(legacy.as_uri(), 0, 0, 9),
        ]
        assert local["range"]["start"] == {"line": 2, "character": 0}
        for name, column in [("ambiguous-bare", 0), ("ambiguous-nested", 6)]:
            issue, = diagnostics[name]
            assert issue["code"] == "ambiguous-call" and issue["severity"] == 1
            assert issue["range"]["start"] == {"line": 2, "character": column}
            assert issue["relatedInformation"] == local["relatedInformation"]
        installed, = diagnostics["ambiguous-package"]
        assert installed["code"] == "ambiguous-call"
        assert installed["message"] == "Ambiguous call: calculate. Matching imports: first 1.0.0, second 1.0.0."
        assert [item["location"] for item in installed["relatedInformation"]] == [
            location(first.as_uri(), 0, 0, 9), location(second.as_uri(), 0, 0, 9),
        ]
        symbol, = diagnostics["missing-symbol"]
        assert symbol["code"] == "unresolved-call"
        assert symbol["message"].endswith("No declaration is visible from this file or its imports.")
        missing, = diagnostics["missing-package"]
        assert missing["code"] == "missing-package" and "unknown is not installed" in missing["message"]
        version, = diagnostics["wrong-version"]
        assert version["code"] == "missing-package" and version["severity"] == 1
        assert "first 2.0.0 is not installed. Installed versions: 1.0.0." in version["message"]
        minimum, = diagnostics["wrong-minimum"]
        assert minimum["severity"] == 1 and "first >= 2.0.0" in minimum["message"]
        assert (diagnostics["nearest-local"] == diagnostics["local-before-package"]
                == diagnostics["missing-bare"] == [])
    print("ArtSP import diagnostic explanation tests passed")


if __name__ == "__main__":
    main()
