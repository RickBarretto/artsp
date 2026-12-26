import tempfile
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from local_imports import exchange, location, opened


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-alias-actions.") as temporary:
        workspace = Path(temporary)
        uri = (workspace / "aliases.art").as_uri()
        lines = [
            "direct: function [x][x]",
            "back: $[x][x]",
            "choice: switch (true) [1] [2]",
            "other: (true ? [1] [2])",
            "result: add 1 2",
            "again: (1 + 2)",
            "mixed: 1 + 2 * 3",
            "data: [switch true [1] [2]]",
            "piped: 1 | add 2",
            'print "function"',
            "lookup: #[key: 1]",
            "flags: dictionary [key: 1]",
        ]
        markers = [
            "function", "$", "switch", "?", "add", "+", "+", "switch", "add",
            "function", "#", "dictionary",
        ]
        requests = [opened(uri, "\n".join(lines))]
        for index, (line, marker) in enumerate(zip(lines, markers)):
            column = line.index(marker)
            span = location(uri, index, column, 0)["range"]
            requests.append({
                "id": index + 1, "method": "textDocument/codeAction",
                "params": {"textDocument": {"uri": uri}, "range": span,
                           "context": {"diagnostics": [], "only": ["quickfix"]}},
            })
        replies = exchange(workspace, requests, rootUri=workspace.as_uri())
        expected = {
            1: ("Replace function with $", "function", "$"),
            2: ("Replace $ with function", "$", "function "),
            3: ("Replace switch with ?", "switch (true) [1] [2]", "((true) ? [1] [2])"),
            4: ("Replace ? with switch", "true ? [1] [2]", "switch true [1] [2]"),
            5: ("Replace add with +", "add 1 2", "(1 + 2)"),
            6: ("Replace + with add", "1 + 2", "add 1 2"),
            11: ("Replace # with dictionary", "#", "dictionary "),
            12: ("Replace dictionary with #", "dictionary", "#"),
        }
        for request, (title, original, replacement) in expected.items():
            action, = replies[request]
            assert action["title"] == title, action
            change, = action["edit"]["documentChanges"]
            assert change["textDocument"] == {"uri": uri, "version": 1}
            edit, = change["edits"]
            line = lines[request - 1]
            span = location(uri, request - 1, line.index(original), len(original))["range"]
            assert edit == {"range": span, "newText": replacement}, edit
        for request in (7, 8, 9, 10):
            assert replies[request] == [], replies[request]
    print("ArtSP bidirectional alias Quick Fix tests passed")


if __name__ == "__main__":
    main()
