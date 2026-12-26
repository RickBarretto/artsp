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
        assert [issue["code"] for issue in before] == ["unresolved-call", "unresolved-call"], before
        assert [issue["range"] for issue in before] == [
            location(uri, 7, 8, 9)["range"],
            location(uri, 11, 0, 9)["range"],
        ]
        assert all(issue["message"] == "Unresolved call: tripleVal" for issue in before)
        assert all(issue["severity"] == 1 for issue in before), before
        assert not after, after
    print("ArtSP Unitt navigation and unresolved call tests passed")


if __name__ == "__main__":
    main()
