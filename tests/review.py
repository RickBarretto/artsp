import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from stdio import completion_items, decode, document_requests, encode


ROOT = Path(__file__).resolve().parents[1]


def main():
    messages = [
        {"id": 0, "method": "initialize", "params": {}},
        *document_requests(
            "textDocument/documentSymbol", "untitled:strings",
            "note: « remember: [draft\n"
            "html: {<b>{bold}</b> [link}\n"
            "long: «« imaginary: [draft\nsecond: ] »»\n"
            "after: 1",
            [(1, 0, 0)],
        ),
        *document_requests(
            "textDocument/definition", "untitled:loop",
            "double: $[x][x * 2]\n"
            "total: 0\n"
            "loop 1..3 'i [\n"
            "    step: double i\n"
            "    total: total + step\n"
            "]\n"
            "print total",
            [(2, 3, 11), (3, 4, 20), (4, 4, 12)],
        ),
        {"id": 5, "method": "textDocument/rename", "params": {
            "textDocument": {"uri": "untitled:loop"},
            "position": {"line": 6, "character": 7}, "newName": "sumTotal",
        }},
        *document_requests(
            "textDocument/definition", "untitled:condition",
            "price: 100\nif positive? price ; comment\n[\n   shown: price\n   print shown\n]",
            [(6, 4, 10)],
        ),
        *document_requests(
            "textDocument/documentSymbol", "untitled:object",
            'define :person [\n'
            '    describe: method [name :string][print name]\n'
            ']\n'
            'square: function [x].memoize [x * x]\n'
            'print square 2',
            [(7, 0, 0)],
        ),
        {"id": 8, "method": "textDocument/definition", "params": {
            "textDocument": {"uri": "untitled:object"}, "position": {"line": 1, "character": 44},
        }},
        {"id": 9, "method": "textDocument/hover", "params": {
            "textDocument": {"uri": "untitled:object"}, "position": {"line": 4, "character": 8},
        }},
        *document_requests(
            "textDocument/completion", "untitled:function-attribute", "function [x].",
            [(10, 0, len("function [x]."))],
        ),
        *document_requests(
            "textDocument/completion", "untitled:filtered-completion", "app",
            [(11, 0, 3)],
        ),
        *document_requests(
            "textDocument/signatureHelp", "untitled:literal-arguments",
            "set #[a: 1] \nto :integer ",
            [(12, 0, len("set #[a: 1] ")), (13, 1, len("to :integer "))],
        ),
        *document_requests(
            "textDocument/definition", "untitled:collection-data",
            "loop [pretend: 1] 'value [actual: 2]\nprint pretend\nprint actual",
            [(14, 1, 8), (15, 2, 8)],
        ),
        {"id": 16, "method": "textDocument/hover", "params": {
            "textDocument": {"uri": "untitled:object"}, "position": {"line": 1, "character": 7},
        }},
        *document_requests("textDocument/completion", "untitled:empty-completion", "", [(17, 0, 0)]),
        *document_requests(
            "textDocument/definition", "untitled:scope-recovery",
            "count: 1\n"
            "if true [\n"
            "    loop 1..2 'item [\n"
            "        show: function [count][\n"
            "            print count\n"
            "            print (\n"
            "        ]\n"
            "        print count\n"
            "    ]\n"
            "]\n"
            "later: count",
            [(18, 4, 19), (19, 7, 15), (20, 10, 8)],
        ),
        {"id": 99, "method": "shutdown"},
        {"method": "exit"},
    ]
    completed = subprocess.run(
        [ROOT / "bin" / "artsp", "--stdio"],
        input=b"".join(map(encode, messages)),
        capture_output=True,
        check=True,
        timeout=10,
    )
    assert not completed.stderr, completed.stderr.decode()
    replies = {}
    diagnostics = {}
    for message in decode(completed.stdout):
        if message.get("method") == "textDocument/publishDiagnostics":
            diagnostics[message["params"]["uri"]] = message["params"]["diagnostics"]
        else:
            assert "error" not in message, message
            replies[message["id"]] = message["result"]

    assert diagnostics["untitled:strings"] == [], diagnostics["untitled:strings"]
    assert [symbol["name"] for symbol in replies[1]] == ["note", "html", "long", "after"]
    for request, line, column in [(2, 0, 0), (3, 3, 4), (4, 1, 0), (6, 3, 3), (8, 1, 22), (15, 0, 26)]:
        assert replies[request] is not None, request
        assert replies[request]["range"]["start"] == {"line": line, "character": column}, (request, replies[request])
    for request, expected in [(18, (3, 24)), (19, (0, 0)), (20, (0, 0))]:
        line, column = expected
        assert replies[request]["range"]["start"] == {"line": line, "character": column}, replies[request]
    edits = replies[5]["changes"]["untitled:loop"]
    assert [item["range"]["start"] for item in edits] == [
        {"line": 1, "character": 0}, {"line": 4, "character": 4},
        {"line": 4, "character": 11}, {"line": 6, "character": 6},
    ], edits
    person, square = replies[7]
    assert (person["name"], person["kind"]) == ("person", 5)
    assert (person["children"][0]["name"], person["children"][0]["kind"]) == ("describe", 6)
    assert (square["name"], square["kind"]) == ("square", 12)
    assert replies[9]["contents"]["value"] == "square x"
    assert {item["label"] for item in completion_items(replies[10])} == {"inline", "memoize", "import", "export"}
    candidates = completion_items(replies[11])
    assert candidates and all(item["label"].startswith("app") for item in candidates)
    append = next(item for item in candidates if item["label"] == "append")
    assert append["kind"] == 3 and ":string" in append["detail"] and append["documentation"]
    assert replies[12]["signatures"][0]["parameters"][replies[12]["activeParameter"]]["label"] == "index"
    assert replies[13]["signatures"][0]["parameters"][replies[13]["activeParameter"]]["label"] == "value"
    assert replies[14] is None, replies[14]
    assert replies[16]["contents"]["value"] == "describe name :string"
    assert replies[17]["isIncomplete"] and len(completion_items(replies[17])) == 100
    print("ArtSP review regressions passed")


if __name__ == "__main__":
    main()
