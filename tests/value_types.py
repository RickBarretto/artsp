import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import exchange, opened
from stdio import change


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-value-types.") as temporary:
        workspace = Path(temporary)
        uri = (workspace / "values.art").as_uri()
        lines = [
            "value: 2",
            "scaled: value | add 3 | mul 4",
            'length: "hello"',
            "    | upper",
            "    | size",
            "double: function [value :integer][value * 2]",
            "result: 5 | double",
            "print scaled",
            'unknown: value | dynamicStage',
            "incomplete: 2 | add",
            "data: [hidden: 2]",
            "show: function [][inner: 2]",
            "items: [1 2 3 4 5]",
            "output: items",
            "    | map => inc",
            "    | filter => odd?",
            'mixed: [1 "two"]',
            "nested: [[1 2] [3]]",
            "tight:1",
            "partlyKnown: 1 | add 2 | dynamicStage",
        ]
        source = "\n".join(lines)

        def request(number, method, **params):
            return {"id": number, "method": f"textDocument/{method}",
                    "params": {"textDocument": {"uri": uri}, **params}}

        def hint(number, start, end):
            return request(number, "inlayHint", range={
                "start": {"line": start, "character": 0},
                "end": {"line": end, "character": len(lines[end])},
            })

        messages = [opened(uri, source), hint(1, 0, len(lines) - 1), hint(2, 1, 1)]
        for number, line, column in [(3, 0, 2), (4, 1, 2), (5, 7, 8), (6, 8, 3), (7, 11, 20), (9, 12, 2), (10, 13, 2), (11, 16, 2)]:
            messages.append(request(number, "hover", position={"line": line, "character": column}))
        messages.extend([
            change(uri, 2, {"text": source.replace("value: 2", "value: 2.5")}),
            request(8, "hover", position={"line": 1, "character": 2}),
        ])
        results = exchange(workspace, messages, rootUri=workspace.as_uri())
        assert results[0]["capabilities"]["inlayHintProvider"] is True
        expected = [
            (0, 6, ":integer"),
            (1, 7, ":integer"), (1, 21, ":integer"), (1, len(lines[1]), ":integer"),
            (2, 7, ":integer"), (3, len(lines[3]), ":string"), (4, len(lines[4]), ":integer"),
            (6, 7, ":integer"), (6, len(lines[6]), ":integer"),
            (10, 5, ":block"),
            (11, lines[11].index("inner:") + len("inner:"), ":integer"),
            (12, 6, "[:integer]"), (13, 7, "[:integer]"),
            (14, len(lines[14]), "[:integer]"), (15, len(lines[15]), "[:integer]"),
            (16, 6, ":block"), (17, 7, "[[:integer]]"), (18, 6, ":integer"),
            (19, lines[19].index(" | dynamicStage"), ":integer"),
        ]
        hints = results[1]
        assert [(item["position"]["line"], item["position"]["character"], item["label"])
                for item in hints] == expected, hints
        assert results[2] == hints[1:4]
        assert next(item for item in hints if item["position"]["line"] == 18)["paddingRight"] is True
        for number, text in [(3, "value :integer"), (4, "scaled :integer"),
                             (5, "scaled :integer"), (7, "inner :integer"), (8, "scaled :floating"),
                             (9, "items [:integer]"), (10, "output [:integer]"), (11, "mixed :block")]:
            assert results[number]["contents"]["value"] == f"\x60\x60\x60arturo\n{text}\n\x60\x60\x60", results[number]
        assert results[6] is None, results[6]
    print("ArtSP inferred value type hints and hover tests passed")


if __name__ == "__main__":
    main()
