import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import ROOT, location, opened
from recovery import StdioClient
from stdio import change, encode


def notify(client, method, params):
    client.send(encode({"method": method, "params": params}))


def request(client, request_id, method, params=None):
    client.send(encode({"id": request_id, "method": method, "params": params or {}}))
    while True:
        reply = client.receive()
        if "id" not in reply:
            assert reply["method"] == "textDocument/publishDiagnostics", reply
            continue
        assert reply["id"] == request_id and "result" in reply, reply
        return reply["result"]


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-workspace-symbols.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        workspace.mkdir()
        second = base / "second"
        second.mkdir()
        outside = base / "outside"
        outside.mkdir()

        helper = workspace / "helpers space.art"
        helper.write_text(
            'print "🌍" build: function [x][x]\n'
            'builder: 1\nrebuild: 2\nbackUpItemLogData: 3\n'
            'define :Counter [\n  increment: method [value][value + 1]\n]\n'
            'write "executed" "workspace-marker.txt"\n',
            encoding="utf-8",
        )
        children = workspace / "sub"
        children.mkdir()
        (children / "nested.art").write_text("deeperItem: 1\n", encoding="utf-8")
        (second / "other.art").write_text("otherRoot: 1\n", encoding="utf-8")
        external = outside / "target.art"
        external.write_text("outsideSymbol: 1\n", encoding="utf-8")
        (workspace / "linked.art").symlink_to(external)
        (workspace / "linked-directory").symlink_to(outside, target_is_directory=True)
        os.mkfifo(workspace / "pipe.art")
        hidden = workspace / ".git"
        hidden.mkdir()
        (hidden / "hidden.art").write_text("hiddenSymbol: 1\n", encoding="utf-8")

        test_home = base / "home"
        package = test_home / ".arturo" / "packages" / "cache" / "fixture" / "1.0.0"
        package.mkdir(parents=True)
        package_entry = package / "main.art"
        package_entry.write_text(
            'export module [\n    packageItem: method.public [x][x]\n'
            '    privateItem: method [][1]\n]!\n'
            'write "executed" "package-marker.txt"\n',
            encoding="utf-8",
        )
        package_root = package.parent.parent
        unrelated = package_root / "unrelated" / "1.0.0"
        unrelated.mkdir(parents=True)
        (unrelated / "main.art").write_text("unrelatedExport: 1\n", encoding="utf-8")
        entry = workspace / "main.art"
        entry.write_text('import {fixture}!\nprint packageItem 1\n', encoding="utf-8")
        env = {**os.environ, "HOME": str(test_home)}
        folders = [{"uri": root.as_uri(), "name": root.name} for root in (workspace, second)]

        with subprocess.Popen([ROOT / "bin" / "artsp", "--stdio"], cwd=workspace, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
            client = StdioClient(process)
            try:
                initialized = request(client, 1, "initialize", {"workspaceFolders": folders})
                assert initialized["capabilities"]["workspaceSymbolProvider"] is True
                assert initialized["capabilities"]["workspace"]["workspaceFolders"]["supported"] is True

                def symbols(query):
                    return request(client, 2, "workspace/symbol", {"query": query})

                matches = symbols("BUILD")
                assert [item["name"] for item in matches] == ["build", "builder", "rebuild", "backUpItemLogData"], matches
                assert matches[0]["kind"] == 12
                assert matches[0]["location"] == location(helper.as_uri(), 0, 11, 5)
                member, = symbols("incr")
                assert member["containerName"] == "Counter"
                assert member["kind"] == 6
                assert member["location"] == location(helper.as_uri(), 5, 2, 9)

                all_names = {item["name"] for item in symbols("")}
                assert {"deeperItem", "otherRoot", "packageItem"} <= all_names
                assert not {"outsideSymbol", "hiddenSymbol", "privateItem", "unrelatedExport"} & all_names
                exported, = symbols("packageItem")
                assert exported["containerName"] == "fixture"
                assert exported["location"] == location(package_entry.as_uri(), 1, 4, 11)

                open_definition = opened(helper.as_uri(), "\nscratchBuild: function [x][x]")
                client.send(encode(open_definition))
                scratch, = symbols("scratchBuild")
                assert scratch["location"] == location(helper.as_uri(), 1, 0, 12)
                assert "build" not in {item["name"] for item in symbols("build")}
                client.send(encode(change(helper.as_uri(), 2, {"text": "renamed: 1"})))
                assert not symbols("scratchBuild")
                assert symbols("renamed")[0]["location"] == location(helper.as_uri(), 0, 0, 7)
                notify(client, "textDocument/didClose", {"textDocument": {"uri": helper.as_uri()}})
                assert any(item["location"] == location(helper.as_uri(), 0, 11, 5) for item in symbols("build")), symbols("")

                helper.write_text("changedOnDisk: 1\n", encoding="utf-8")
                assert not symbols("build")
                assert symbols("changedOnDisk")[0]["location"] == location(helper.as_uri(), 0, 0, 13)
                helper.unlink()
                assert not symbols("changedOnDisk")
                unsaved = (workspace / "new.art").as_uri()
                client.send(encode(opened(unsaved, "newFileName: 1")))
                assert symbols("newFileName")[0]["location"] == location(unsaved, 0, 0, 11)
                notify(client, "textDocument/didClose", {"textDocument": {"uri": unsaved}})
                assert not symbols("newFileName")

                client.send(encode(opened(entry.as_uri(), "value: 1")))
                assert not symbols("packageItem")
                notify(client, "textDocument/didClose", {"textDocument": {"uri": entry.as_uri()}})
                assert symbols("packageItem")[0]["location"] == exported["location"]

                notify(client, "workspace/didChangeWorkspaceFolders", {"event": {"added": [], "removed": [folders[1]]}})
                assert not symbols("otherRoot")
                notify(client, "workspace/didChangeWorkspaceFolders", {"event": {"added": [folders[1]], "removed": []}})
                assert symbols("otherRoot")
                assert not (workspace / "workspace-marker.txt").exists()
                assert not (workspace / "package-marker.txt").exists()

                assert request(client, 3, "shutdown") is None
                notify(client, "exit", {})
                assert process.wait(timeout=5) == 0
                assert not process.stderr.read()
            finally:
                if process.poll() is None:
                    process.kill()

    print("ArtSP workspace symbol discovery, refresh, and filesystem boundary tests passed")


if __name__ == "__main__":
    main()
