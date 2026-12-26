import json
import subprocess
from pathlib import Path


def encode(message):
    payload = json.dumps({"jsonrpc": "2.0", **message}, ensure_ascii=False).encode()
    return f"Content-Length: {len(payload)}\r\n\r\n".encode() + payload


def decode(data):
    while data:
        header, data = data.split(b"\r\n\r\n", 1)
        name, size = header.split(b":", 1)
        assert name == b"Content-Length"
        length = int(size)
        assert len(data) >= length
        yield json.loads(data[:length])
        data = data[length:]


def completion_items(result):
    return result["items"] if isinstance(result, dict) else result


def edit(line, start, end_line, end, text):
    return {"range": {
        "start": {"line": line, "character": start},
        "end": {"line": end_line, "character": end},
    }, "text": text}


def change(uri, version, *edits):
    return {"method": "textDocument/didChange", "params": {
        "textDocument": {"uri": uri, "version": version},
        "contentChanges": edits,
    }}


def document_requests(method, uri, text, positions):
    document = {"uri": uri, "version": 1, "text": text}
    return [
        {"method": "textDocument/didOpen", "params": {"textDocument": document}},
        *(
            {"id": request, "method": method, "params": {
                "textDocument": {"uri": uri}, "position": {"line": line, "character": column},
            }}
            for request, line, column in positions
        ),
    ]


def typo_action(request, version, only="quickfix"):
    span = {"start": {"line": 1, "character": 7}, "end": {"line": 1, "character": 12}}
    return {"id": request, "method": "textDocument/codeAction", "params": {
        "textDocument": {"uri": "untitled:quickfix"},
        "range": span,
        "context": {"only": [only], "diagnostics": [{
            "range": span, "code": "possible-typo", "source": "ArtSP", "severity": 4,
            "message": "Possibly undefined symbol: prcie. Did you mean price?",
            "data": {"version": version},
        }]},
    }}


def main():
    launcher = Path(__file__).resolve().parents[1] / "bin" / "artsp"
    document = {"uri": "untitled:smoke", "version": 1, "text": 'price: 100\r\n\r\nappend "🌍" "!"\r\nfunction.'}
    messages = [
        {"id": 1, "method": "initialize", "params": {}},
        {"method": "textDocument/didOpen", "params": {"textDocument": document}},
        {"id": 2, "method": "textDocument/hover", "params": {
            "textDocument": {"uri": document["uri"]}, "position": {"line": 2, "character": 2},
        }},
        {"id": 3, "method": "textDocument/completion", "params": {
            "textDocument": {"uri": document["uri"]}, "position": {"line": 3, "character": 9},
        }},
        {"id": 5, "method": "textDocument/completion", "params": {
            "textDocument": {"uri": document["uri"]}, "position": {"line": 1, "character": 0},
        }},
        change(document["uri"], 2, edit(2, 9, 2, 9, "invalid surrogate split")),
        change(document["uri"], 2,
               edit(2, 11, 3, 0, "\r\ncost: 1\r\n"),
               edit(3, 0, 3, 4, "total")),
        change(document["uri"], 1, {"text": "stale: 1"}),
        change(document["uri"], 3,
               edit(0, 0, 0, 5, "discarded"),
               edit(99, 0, 99, 0, "invalid")),
        change(document["uri"], 3, edit(0, 0, 0, 5, "amount")),
        {"id": 6, "method": "textDocument/completion", "params": {
            "textDocument": {"uri": document["uri"]}, "position": {"line": 1, "character": 0},
        }},
        *document_requests("textDocument/signatureHelp", "untitled:signature", 'replace "🌍 world" "world" ', [(7, 0, 27)]),
        *document_requests("textDocument/signatureHelp", "untitled:nested", "print add mul 2 3 4", [
            (8, 0, len("print add mul 2 ")),
            (9, 0, len("print add mul 2 3 ")),
            (10, 0, len("print ")),
        ]),
        *document_requests("textDocument/signatureHelp", "untitled:block", "append [1 2] ", [(11, 0, 13)]),
        *(
            message
            for request, source in [
                (101, "print 2 + "),
                (102, "append [1] ++ "),
                (103, "2 | add 3 | mul "),
                (104, "combine: function [left right][left + right]\n2 | combine "),
                (105, 'join.with: ("-") '),
                (106, "print 2 ; left operand\n+ "),
                (107, "2 | "),
                (108, "2 | inc "),
            ]
            for message in document_requests(
                "textDocument/signatureHelp", f"untitled:expression-{request}",
                source, [(request, source.count("\n"), len(source.split("\n")[-1]))],
            )
        ),
        *document_requests("textDocument/definition", "untitled:definition",
                           'print "🌍" price: 5\r\n'
                           'calculate: function [price :integer quantity][\r\n'
                           '    total: price * quantity\r\n'
                           '    print total\r\n'
                           ']\r\n'
                           'result: calculate price 3\r\n'
                           '; calculate\r\n'
                           'print "calculate"\r\n'
                           'print total',
                           [(12, 5, 10), (13, 2, 13), (14, 5, 20), (15, 3, 12),
                            (16, 6, 4), (17, 7, 9), (18, 8, 7)]),
        *document_requests("textDocument/definition", "untitled:right-edge",
                           "price: 100\nprint price", [(19, 1, 11)]),
        *document_requests("textDocument/hover", "untitled:generated-builtin",
                           "acceleration?\ngreaterOrEqual?", [(109, 0, 3), (110, 1, 3)]),
        *document_requests("textDocument/hover", "untitled:builtin-hover",
                           "join.with:\ntrue\nreplace", [(50, 0, 2), (51, 1, 2), (52, 2, 2)]),
        *document_requests("textDocument/hover", "untitled:alias-hover",
                           '"🌍"++"!"\n$[x][x]\n¬true\n"++" ; ++\n1+++2\n1+2',
                           [(53, 0, 4), (54, 0, 5), (55, 1, 0), (56, 2, 0),
                            (57, 3, 1), (58, 3, 8), (59, 4, 3), (60, 5, 1)]),
        *document_requests("textDocument/hover", "untitled:local-hover",
                           "price: 100\nprint price\nunknown", [(20, 1, 8), (21, 2, 2)]),
        *document_requests("textDocument/prepareRename", "untitled:rename",
                           "price: 100\nshow: function [price][print price]\nprint price",
                           [(22, 2, 7)]),
        {"id": 23, "method": "textDocument/rename", "params": {
            "textDocument": {"uri": "untitled:rename"},
            "position": {"line": 2, "character": 7}, "newName": "amount",
        }},
        {"id": 24, "method": "textDocument/rename", "params": {
            "textDocument": {"uri": "untitled:rename"},
            "position": {"line": 2, "character": 7}, "newName": "show",
        }},
        *(
            {"id": request, "method": "textDocument/references", "params": {
                "textDocument": {"uri": "untitled:rename"},
                "position": {"line": line, "character": column},
                "context": {"includeDeclaration": include_declaration},
            }}
            for request, line, column, include_declaration in [
                (25, 2, 7, True), (26, 2, 7, False), (27, 1, 18, True), (28, 2, 1, True),
            ]
        ),
        *document_requests(
            "textDocument/signatureHelp", "untitled:user-signatures",
            "calculate: function [price :integer quantity][price * quantity]\n"
            "calculate 100 \n"
            "print calculate 100 ",
            [(29, 1, len("calculate 100 ")), (30, 2, len("print calculate 100 "))],
        ),
        *document_requests(
            "textDocument/signatureHelp", "untitled:shadow-signature",
            "outer: function [][\n"
            "    append: function [item][item]\n"
            "    append \n"
            "]\n"
            "append [] ",
            [(31, 2, len("    append ")), (32, 4, len("append [] "))],
        ),
        *document_requests(
            "textDocument/signatureHelp", "untitled:value-shadow",
            "append: 7\nappend ",
            [(33, 1, len("append "))],
        ),
        {"method": "textDocument/didOpen", "params": {"textDocument": {
            "uri": "untitled:diagnostics", "version": 1,
            "text": 'print "[ )" ; [\nprice: 100\ntotal: prcie * 2\nprint.bogus [',
        }}},
        change("untitled:diagnostics", 2,
               edit(2, 7, 2, 12, "price"),
               edit(3, 5, 3, 11, ""),
               edit(3, 7, 3, 7, "]")),
        {"method": "textDocument/didClose", "params": {
            "textDocument": {"uri": "untitled:diagnostics"},
        }},
        {"method": "textDocument/didOpen", "params": {"textDocument": {
            "uri": "untitled:mismatch", "version": 1, "text": 'print [) ]',
        }}},
        *(
            {"method": "textDocument/didOpen", "params": {"textDocument": {
                "uri": uri, "version": 1, "text": "price: 100\ntotal: prcie" + suffix,
            }}}
            for uri, suffix in [
                ("untitled:bare-typo", ""), ("untitled:commented-typo", " ; comment"),
                ("untitled:typo-before-line", "\nprint total"), ("untitled:unknown-call", " 2"),
            ]
        ),
        {"method": "textDocument/didOpen", "params": {"textDocument": {
            "uri": "untitled:quickfix", "version": 1, "text": "price: 100\ntotal: prcie",
        }}},
        typo_action(34, 1),
        typo_action(35, 1, "refactor"),
        change("untitled:quickfix", 2, edit(0, 9, 0, 10, "1")),
        typo_action(36, 1),
        typo_action(37, 2),
        change("untitled:quickfix", 3, edit(1, 7, 1, 12, "price")),
        typo_action(38, 3),
        {"method": "textDocument/didOpen", "params": {"textDocument": {
            "uri": "untitled:outline", "version": 1,
            "text": 'print "🌍" price: 100\r\n'
                    'calculate: function [quantity][\r\n'
                    '    temporary: quantity\r\n'
                    '    nested: function [item][item]\r\n'
                    '    other: function [][1]\r\n'
                    ']\r\n'
                    '; comment: ignored\r\n'
                    'result: calculate 3',
        }}},
        {"id": 39, "method": "textDocument/documentSymbol", "params": {
            "textDocument": {"uri": "untitled:outline"},
        }},
        {"id": 40, "method": "textDocument/documentSymbol", "params": {
            "textDocument": {"uri": "untitled:unopened"},
        }},
        *(
            {"method": "textDocument/didOpen", "params": {"textDocument": {
                "uri": "untitled:arity-" + name, "version": 1, "text": source,
            }}}
            for name, source in [
                ("user", "calculate: function [price quantity][price * quantity]\n"
                         "result: calculate 100\nnext: 1"),
                ("nested", 'print (replace "hello" "h")'),
                ("typing", "append [1]"),
                ("multiline", "append [1]\n2\nnext: 1"),
                ("data", "items: [append [1]\nlabel: 1]"),
                ("infix-operand", "print (2 +)"),
                ("infix-parent", "append [1] + 2\nnext: 1"),
                ("infix-tight", "print (add 1-3)"),
                ("infix-complete", "print 2 + 3 * 4\nnext: 1"),
                ("pipeline", "print (2 | add)"),
                ("pipeline-typing", "2 | add "),
                ("pipeline-complete", "2 | add 3 | mul 4\nnext: 1"),
            ]
        ),
        change("untitled:arity-user", 2, edit(1, 21, 1, 21, " 3")),
        {"method": "$/cancelRequest", "params": {"id": 99}},
        {"id": 41, "method": "textDocument/documentSymbol", "params": {
            "textDocument": {"uri": "untitled:outline"},
        }},
        {"id": "41", "method": "textDocument/documentSymbol", "params": {
            "textDocument": {"uri": "untitled:outline"},
        }},
        {"method": "$/cancelRequest", "params": {"id": 41}},
        {"method": "$/cancelRequest", "params": {"id": 41}},
        {"id": 99, "method": "textDocument/documentSymbol", "params": {
            "textDocument": {"uri": "untitled:outline"},
        }},
        {"id": 4, "method": "shutdown"},
        {"method": "exit"},
    ]
    completed = subprocess.run(
        [launcher, "--stdio"],
        input=b"".join(map(encode, messages)),
        capture_output=True,
        check=True,
        timeout=10,
    )
    assert not completed.stderr, completed.stderr.decode()
    replies = {}
    published = []
    cancelled = []
    for message in decode(completed.stdout):
        if message.get("method") == "textDocument/publishDiagnostics":
            published.append(message["params"])
            continue
        if message.get("error", {}).get("code") == -32800:
            cancelled.append(message["id"])
            continue
        if message["id"] == 24:
            assert message["error"]["code"] == -32602, message
            replies[24] = message["error"]
            continue
        assert "error" not in message, message
        replies[message["id"]] = message["result"]
    assert replies[1]["capabilities"]["hoverProvider"]
    hover = replies[2]["contents"]
    assert hover["kind"] == "markdown"
    markdown = hover["value"]
    assert markdown.startswith("```arturo\nappend collection :char :string")
    assert "\n       value :any\n       ~> :string :binary" in markdown
    assert (
        "\n```\n\nappend value to given collection\n\n"
        "---\n\nLibrary Collections · Alias `++` (infix)\n\n---\n\n"
    ) in markdown
    assert markdown.split("\n\n")[-2] == "---"
    source_root = "https://github.com/arturo-lang/arturo/blob/v0.11.1/src/library"
    docs_root = "https://arturo-lang.io/documentation/library"
    assert f"[View source](<{source_root}/Collections.nim#:~:text=builtin%20%22append%22%2C>)" in markdown
    assert markdown.endswith(f"[View docs](<{docs_root}/collections/append/>)")
    assert f"[View source](<{source_root}/Quantities.nim#:~:text=builtin%20%22acceleration%3F%22%2C>)" in replies[109]["contents"]["value"]
    assert replies[110]["contents"]["value"].endswith(f"[View docs](<{docs_root}/comparison/greaterorequal-/>)")
    assert "**Examples**\n\n```arturo\n" in markdown
    assert markdown.count("```arturo") == 5
    assert all(f"**{section}**" not in markdown for section in
               ("Parameters", "Returns"))
    assert "| Attribute |" not in markdown

    join_hover = replies[50]["contents"]["value"]
    assert "---\n\nLibrary Strings\n\n---\n\n| Attribute | Types | Description |" in join_hover
    assert "| Attribute | Types | Description |\n| --- | --- | --- |" in join_hover
    assert "| `.with` | `:char :string` | use given separator |" in join_hover
    assert "| `.lines` | `:logical` |" in join_hover

    constant_hover = replies[51]["contents"]["value"]
    assert "```arturo\ntrue :logical\n```" in constant_hover
    assert "\n\n---\n\nLibrary Logic\n\n---\n\n[View source]" in constant_hover
    assert f"[View source](<{source_root}/Logic.nim#:~:text=constant%20%22true%22%2C>)" in constant_hover
    assert constant_hover.endswith(f"[View docs](<{docs_root}/logic/true/>)")
    assert "| Attribute |" not in constant_hover
    assert all(f"**{section}**" not in constant_hover for section in
               ("Parameters", "Attributes", "Returns", "Examples"))

    replace_hover = replies[52]["contents"]["value"]
    assert replace_hover.startswith(
        "```arturo\n"
        "replace string :string :literal :pathliteral\n"
        "        match :string :regex :block\n"
        "        replacement :string :block\n"
        "        ~> :string :nothing\n"
        "```\n\n"
    )
    assert "**Examples**\n\n```arturo\n" in replace_hover
    assert replace_hover.count("\n```\n\n---\n\n```arturo\n") == 2
    assert f"[View source](<{source_root}/Strings.nim#:~:text=builtin%20%22replace%22%2C>)" in replace_hover
    assert replace_hover.endswith(f"[View docs](<{docs_root}/strings/replace/>)")
    for request in (53, 54):
        assert replies[request]["contents"] == hover
        assert replies[request]["range"] == {
            "start": {"line": 0, "character": 4},
            "end": {"line": 0, "character": 6},
        }
    assert replies[55]["contents"]["value"].startswith("```arturo\nfunction ")
    assert replies[56]["contents"]["value"].startswith("```arturo\nnot? ")
    assert replies[57] is None
    assert replies[58] is None
    assert replies[59]["contents"] == replies[60]["contents"]
    assert replies[60]["contents"]["value"].startswith("```arturo\nadd ")
    assert {item["label"] for item in replies[3]} == {"import", "export", "memoize", "inline"}
    assert "price" in {item["label"] for item in completion_items(replies[5])}
    assert replies[1]["capabilities"]["textDocumentSync"]["change"] == 2
    updated = {item["label"] for item in completion_items(replies[6])}
    assert {"total", "amount"} <= updated
    assert not {"stale", "price", "discarded", "cost"} & updated
    for request, function, active in [
        (7, "replace", 2), (8, "mul", 1), (9, "add", 1), (10, "print", 0),
        (11, "append", 1),
    ]:
        signature = replies[request]
        assert signature["signatures"][0]["label"].split()[0] == function, signature
        assert signature["activeParameter"] == active, signature
    assert replies[7]["signatures"][0]["parameters"][2]["label"] == "replacement"
    for request, line, start, end in [
        (12, 1, 0, 9), (13, 1, 21, 26), (14, 0, 11, 16), (15, 2, 4, 9),
    ]:
        assert replies[request] == {
            "uri": "untitled:definition",
            "range": {
                "start": {"line": line, "character": start},
                "end": {"line": line, "character": end},
            },
        }, replies[request]
    assert all(replies[request] is None for request in (16, 17, 18))
    assert replies[19] == {
        "uri": "untitled:right-edge",
        "range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 5}},
    }
    assert "price :integer" in replies[20]["contents"]["value"] and replies[21] is None
    assert replies[22]["placeholder"] == "price"
    edits = replies[23]["changes"]["untitled:rename"]
    assert [(edit["range"]["start"], edit["newText"]) for edit in edits] == [
        ({"line": 0, "character": 0}, "amount"), ({"line": 2, "character": 6}, "amount"),
    ], edits
    assert "already occurs" in replies[24]["message"]
    assert replies[1]["capabilities"]["referencesProvider"]
    for request, starts in [
        (25, [(0, 0), (2, 6)]), (26, [(2, 6)]), (27, [(1, 16), (1, 29)]), (28, []),
    ]:
        assert replies[request] == [
            {"uri": "untitled:rename", "range": {
                "start": {"line": line, "character": column},
                "end": {"line": line, "character": column + 5},
            }}
            for line, column in starts
        ], (request, replies[request])
    for request, label, active in [
        (29, "calculate price quantity", 1), (30, "calculate price quantity", 1),
        (31, "append item", 0), (32, "append collection value", 1),
    ]:
        signature = replies[request]
        assert signature["signatures"][0]["label"] == label, signature
        assert signature["activeParameter"] == active, signature
    assert replies[33] is None
    diagnostic_events = [event for event in published if event["uri"] == "untitled:diagnostics"]
    assert len(diagnostic_events) == 3, diagnostic_events
    initial, corrected, closed = diagnostic_events
    assert initial["version"] == 1
    diagnostics = {item["code"]: item for item in initial["diagnostics"]}
    assert set(diagnostics) == {"unclosed-delimiter", "unknown-attribute", "possible-typo"}, diagnostics
    assert diagnostics["unclosed-delimiter"]["range"]["start"] == {"line": 3, "character": 12}
    assert diagnostics["unknown-attribute"]["severity"] == 2
    assert diagnostics["possible-typo"]["severity"] == 4
    assert "Did you mean price?" in diagnostics["possible-typo"]["message"]
    assert corrected["version"] == 2 and corrected["diagnostics"] == []
    assert closed["diagnostics"] == []
    mismatched = next(event for event in published if event["uri"] == "untitled:mismatch")
    assert [item["code"] for item in mismatched["diagnostics"]] == [
        "mismatched-delimiter", "unexpected-delimiter",
    ]
    for uri in ("untitled:bare-typo", "untitled:commented-typo", "untitled:typo-before-line"):
        event = next(event for event in published if event["uri"] == uri)
        assert [item["code"] for item in event["diagnostics"]] == ["possible-typo"], event
        assert "Did you mean price?" in event["diagnostics"][0]["message"]
    unknown_call = next(event for event in published if event["uri"] == "untitled:unknown-call")
    issue, = unknown_call["diagnostics"]
    assert issue["code"] == "unresolved-call"
    assert issue["message"] == "Unresolved call: prcie"
    assert replies[1]["capabilities"]["codeActionProvider"]["codeActionKinds"] == ["quickfix"]
    for request, version in [(34, 1), (37, 2)]:
        action, ignore = replies[request]
        assert ignore["title"] == "Add ignore comment", ignore
        assert action["kind"] == "quickfix"
        assert action["title"] == "Replace `prcie` with `price`"
        assert action["edit"]["documentChanges"] == [{
            "textDocument": {"uri": "untitled:quickfix", "version": version},
            "edits": [{"range": typo_action(request, version)["params"]["range"], "newText": "price"}],
        }]
    assert all(replies[request] == [] for request in (35, 36, 38))
    assert replies[1]["capabilities"]["documentSymbolProvider"]
    outline = replies[39]
    assert [(item["name"], item["kind"]) for item in outline] == [
        ("price", 13), ("calculate", 12), ("result", 13),
    ], outline
    assert outline[0]["selectionRange"] == {
        "start": {"line": 0, "character": 11}, "end": {"line": 0, "character": 16},
    }
    assert outline[1]["range"]["end"] == {"line": 5, "character": 1}
    assert [(item["name"], item["kind"]) for item in outline[1]["children"]] == [
        ("nested", 12), ("other", 12),
    ]
    assert outline[1]["children"][0]["selectionRange"]["start"] == {"line": 3, "character": 4}
    assert replies[40] == []
    by_uri = {
        event["uri"]: event["diagnostics"] for event in published if event.get("version") == 1
    }
    for name, line, column, function, argument in [
        ("user", 1, 8, "calculate", "quantity"),
        ("nested", 0, 7, "replace", "replacement"),
        ("infix-operand", 0, 9, "add", "valueB"),
        ("infix-parent", 0, 0, "append", "value"),
        ("infix-tight", 0, 7, "add", "valueB"),
        ("pipeline", 0, 11, "add", "valueB"),
    ]:
        diagnostic, = by_uri["untitled:arity-" + name]
        assert diagnostic["code"] == "missing-argument" and diagnostic["severity"] == 2
        assert diagnostic["range"]["start"] == {"line": line, "character": column}
        assert diagnostic["message"] == f"Possible missing argument for {function}: {argument}"
    for name in ("typing", "multiline", "data", "infix-complete",
                 "pipeline-typing", "pipeline-complete"):
        assert by_uri["untitled:arity-" + name] == [], by_uri["untitled:arity-" + name]
    updated_arity = next(event for event in published
                         if event["uri"] == "untitled:arity-user" and event["version"] == 2)
    assert updated_arity["diagnostics"] == []
    for request, function, argument in [
        (101, "add", 1), (102, "append", 1), (103, "mul", 1),
        (104, "combine", 1), (105, "join", 0), (106, "add", 1),
    ]:
        signature = replies[request]
        assert signature["signatures"][0]["label"].split()[0] == function, signature
        assert signature["activeParameter"] == argument, signature
    assert replies[107] is None and replies[108] is None
    assert cancelled == [41], cancelled
    assert replies["41"] == outline and replies[99] == outline
    assert replies[4] is None
    print("ArtSP stdio smoke test passed")


if __name__ == "__main__":
    main()
