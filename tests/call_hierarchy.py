import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import exchange, opened
from stdio import change, decode, document_requests, edit, encode

ROOT = Path(__file__).resolve().parents[1]


def main():
    uri = "untitled:call-hierarchy"
    source = (
        "double: function [value][value * 2]\n"
        "repeatDouble: function [value][\n"
        "    print (double value)\n"
        "    if true [double value]\n"
        "    literal: [double value]\n"
        "    name: 'double\n"
        "]\n"
        "recurse: function [value][recurse value]\n"
        "shadow: function [double][print double]\n"
        "replaceable: function [value][value]\n"
        "before: function [][replaceable 1]\n"
        "replaceable: 1\n"
        "after: function [][print replaceable]\n"
    )

    def item(name, start):
        return {"uri": uri, "name": name, "data": start}

    def hierarchy(request, direction, target):
        return {"id": request, "method": f"callHierarchy/{direction}Calls",
                "params": {"item": target}}

    double = item("double", 0)
    caller = item("repeatDouble", source.index("repeatDouble:"))
    recurse = item("recurse", source.index("recurse:"))
    messages = [
        {"id": 0, "method": "initialize", "params": {}},
        *document_requests(
            "textDocument/prepareCallHierarchy", uri, source,
            [(1, 0, 2), (2, 2, 13), (3, 4, 15), (4, 8, 34), (5, 12, 26), (13, 10, 25)],
        ),
        hierarchy(6, "incoming", double),
        hierarchy(7, "outgoing", caller),
        hierarchy(8, "incoming", recurse),
        hierarchy(9, "outgoing", recurse),
        hierarchy(10, "incoming", item("stale-name", 0)),
        change(uri, 2, edit(2, 4, 2, 24, "print value")),
        hierarchy(11, "incoming", double),
        {"method": "textDocument/didClose", "params": {"textDocument": {"uri": uri}}},
        hierarchy(12, "outgoing", caller),
        {"id": 99, "method": "shutdown"},
        {"method": "exit"},
    ]
    completed = subprocess.run(
        [ROOT / "bin" / "artsp", "--stdio"],
        input=b"".join(map(encode, messages)),
        capture_output=True, check=True, timeout=10,
    )
    assert not completed.stderr, completed.stderr.decode()
    replies = {}
    for message in decode(completed.stdout):
        if "id" in message:
            assert "error" not in message, message
            replies[message["id"]] = message["result"]

    assert replies[0]["capabilities"]["callHierarchyProvider"] is True
    prepared, = replies[1]
    assert replies[2] == [prepared]
    assert {key: prepared[key] for key in double} == double
    assert prepared["kind"] == 12
    assert prepared["selectionRange"] == {
        "start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 6},
    }
    for request in (3, 4, 5, 10, 12, 13):
        assert replies[request] == [], (request, replies[request])

    incoming, = replies[6]
    outgoing, = replies[7]
    assert incoming["from"]["name"] == "repeatDouble"
    assert outgoing["to"] == prepared
    sites = [
        {"start": {"line": 2, "character": 11}, "end": {"line": 2, "character": 17}},
        {"start": {"line": 3, "character": 13}, "end": {"line": 3, "character": 19}},
    ]
    assert incoming["fromRanges"] == outgoing["fromRanges"] == sites
    self_in, = replies[8]
    self_out, = replies[9]
    assert self_in["from"] == self_out["to"]
    assert self_in["from"]["name"] == "recurse"
    assert self_in["fromRanges"] == self_out["fromRanges"]
    revised, = replies[11]
    assert revised["fromRanges"] == sites[1:]
    print("ArtSP same-file call hierarchy tests passed")


def cross_file():
    with tempfile.TemporaryDirectory(prefix="artsp-hierarchy.") as directory:
        root = Path(directory) / "workspace"
        root.mkdir()
        helper = root / "helpers.art"
        helper_source = "twice: function [value][value * 2]\n"
        helper.write_text(helper_source, encoding="utf-8")
        (root / "bridge.art").write_text("import ./{helpers}!\n", encoding="utf-8")
        main = root / "main.art"
        source = "import ./{bridge}!\nshow: function [value][print (twice value)]\n"
        main.write_text(source, encoding="utf-8")
        direct = root / "direct.art"
        direct.write_text("import ./{helpers}!\ndirect: function [value][twice value]\n", encoding="utf-8")
        (root / "duplicate.art").write_text(helper_source, encoding="utf-8")
        (root / "ambiguous.art").write_text(
            "import ./{helpers}!\nimport ./{duplicate}!\nambiguous: function [value][twice value]\n",
            encoding="utf-8",
        )
        (root / "unrelated.art").write_text(
            "unrelated: function [twice][print twice]\n", encoding="utf-8",
        )
        outside = root.parent / "outside.art"
        outside.write_text("secret: function [][1]\n", encoding="utf-8")
        (root / "redirect.art").symlink_to(outside)
        escape = root / "escapes.art"
        escape_source = "import ./{redirect}!\nescape: function [][secret]\n"
        escape.write_text(escape_source, encoding="utf-8")

        def prepare(request, uri, line, column):
            return {"id": request, "method": "textDocument/prepareCallHierarchy",
                    "params": {"textDocument": {"uri": uri},
                               "position": {"line": line, "character": column}}}

        def hierarchy(request, direction, uri, name, offset):
            return {"id": request, "method": f"callHierarchy/{direction}Calls",
                    "params": {"item": {"uri": uri, "name": name, "data": offset}}}

        show = source.index("show:")
        unsaved = source.replace("print (twice value)", "print value")
        results = exchange(root, [
            opened(main.as_uri(), source),
            prepare(1, main.as_uri(), 1, 31),
            hierarchy(2, "outgoing", main.as_uri(), "show", show),
            hierarchy(3, "incoming", helper.as_uri(), "twice", 0),
            opened(escape.as_uri(), escape_source),
            prepare(7, escape.as_uri(), 1, 21),
            hierarchy(4, "outgoing", escape.as_uri(), "escape", escape_source.index("escape:")),
            hierarchy(5, "outgoing", outside.as_uri(), "secret", 0),
            change(main.as_uri(), 2, {"text": unsaved}),
            hierarchy(6, "incoming", helper.as_uri(), "twice", 0),
            opened(helper.as_uri(), "\n" + helper_source),
            opened(direct.as_uri(), direct.read_text(encoding="utf-8")),
            prepare(8, direct.as_uri(), 1, 27),
        ], rootUri=root.as_uri())

        item, = results[1]
        assert item["uri"] == helper.as_uri() and item["name"] == "twice", item
        outgoing, = results[2]
        site = {"start": {"line": 1, "character": 30}, "end": {"line": 1, "character": 35}}
        assert outgoing == {"to": item, "fromRanges": [site]}, outgoing
        incoming = {edge["from"]["uri"]: edge for edge in results[3]}
        assert set(incoming) == {main.as_uri(), direct.as_uri()}, incoming
        assert incoming[main.as_uri()]["fromRanges"] == [site]
        assert incoming[main.as_uri()]["from"]["name"] == "show"
        assert results[4] == results[5] == results[7] == []
        assert results[6] == [incoming[direct.as_uri()]], results[6]
        shifted, = results[8]
        assert shifted["uri"] == helper.as_uri()
        assert shifted["selectionRange"]["start"] == {"line": 1, "character": 0}
    print("ArtSP cross-file call hierarchy tests passed")


if __name__ == "__main__":
    main()
    cross_file()
