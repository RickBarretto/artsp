import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import ROOT, opened
from recovery import StdioClient
from stdio import change, encode


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-import-diagnostics.") as directory:
        workspace = Path(directory)
        helper = workspace / "helper.art"
        definition = "tripleVal: function [value][value * 3]\n"
        helper.write_text(definition, encoding="utf-8")
        bridge = workspace / "bridge.art"
        bridge.write_text("import ./{helper}!\nimport ./{main}!\n", encoding="utf-8")
        main_file = (workspace / "main.art").as_uri()
        direct = (workspace / "direct.art").as_uri()
        unrelated = (workspace / "unrelated.art").as_uri()
        (workspace / "other.art").write_text("otherVal: 1\n", encoding="utf-8")

        with subprocess.Popen([ROOT / "bin/artsp", "--stdio"], cwd=workspace,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as process:
            client = StdioClient(process)

            def send(message):
                client.send(encode(message))

            def step(*messages):
                for message in messages:
                    send(message)
                send({"id": 90, "method": "textDocument/documentSymbol",
                      "params": {"textDocument": {"uri": main_file}}})
                events = {}
                while True:
                    event = client.receive()
                    if event.get("id") == 90:
                        assert "result" in event, event
                        return events
                    assert event["method"] == "textDocument/publishDiagnostics", event
                    params = event["params"]
                    assert params["uri"] not in events, events
                    events[params["uri"]] = params

            def assert_updated(events, unresolved, deleted=False):
                for uri, version in [(main_file, 7), (direct, 12)]:
                    assert uri in events and events[uri]["version"] == version, events
                    diagnostics = events[uri]["diagnostics"]
                    if unresolved:
                        issue, *imports = diagnostics
                        assert issue["code"] == "unresolved-call" and issue["severity"] == 1
                        if deleted and uri == direct:
                            missing, = imports
                            assert missing["code"] == "missing-local-import" and missing["severity"] == 1
                        else:
                            assert not imports, diagnostics
                        assert issue["data"]["version"] == version
                    else:
                        assert diagnostics == [], diagnostics
                assert unrelated not in events, events

            def watched(kind):
                return {"method": "workspace/didChangeWatchedFiles", "params": {
                    "changes": [{"uri": helper.as_uri(), "type": kind}],
                }}

            try:
                send({"id": 1, "method": "initialize", "params": {
                    "rootUri": workspace.as_uri(),
                    "capabilities": {"workspace": {"didChangeWatchedFiles": {"dynamicRegistration": True}}},
                }})
                assert client.receive()["id"] == 1
                send({"method": "initialized", "params": {}})
                registration = client.receive()
                assert registration["method"] == "client/registerCapability", registration
                watcher, = registration["params"]["registrations"]
                assert watcher["method"] == "workspace/didChangeWatchedFiles", watcher
                assert watcher["registerOptions"]["watchers"] == [{"globPattern": "**/*.art"}]
                send({"id": registration["id"], "result": None})

                initial = step(
                    opened(main_file, "import ./{bridge}!\ntripleVal 4", 7),
                    opened(direct, "import ./{helper}!\ntripleVal 4", 12),
                    opened(unrelated, "import ./{other}!\ntripleVal 4", 1),
                )
                assert initial[main_file]["diagnostics"] == initial[direct]["diagnostics"] == []

                opened_helper = step(opened(helper.as_uri(), definition, 2))
                assert set(opened_helper) == {helper.as_uri()}, opened_helper
                assert opened_helper[helper.as_uri()]["diagnostics"] == []
                assert_updated(step(change(helper.as_uri(), 3, {"text": "otherVal: 1\n"})), True)
                assert not step(watched(2)), "Disk events must not replace open buffers"
                assert_updated(step(change(helper.as_uri(), 4, {"text": definition})), False)
                assert_updated(step(change(helper.as_uri(), 5, {"text": "otherVal: 1\n"})), True)
                assert_updated(step({"method": "textDocument/didClose",
                                     "params": {"textDocument": {"uri": helper.as_uri()}}}), False)

                helper.unlink()
                assert_updated(step(watched(3)), True, deleted=True)
                helper.write_text(definition, encoding="utf-8")
                assert_updated(step(watched(1)), False)
                assert not step(watched(2)), "An unchanged result should not be republished"

                send({"id": 99, "method": "shutdown"})
                assert client.receive()["id"] == 99
                send({"method": "exit"})
                assert process.wait(timeout=5) == 0 and not process.stderr.read()
            finally:
                if process.poll() is None:
                    process.kill()
    print("ArtSP import-dependent diagnostic refresh tests passed")


if __name__ == "__main__":
    main()
