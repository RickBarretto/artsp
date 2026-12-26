import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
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


if __name__ == "__main__":
    main()
