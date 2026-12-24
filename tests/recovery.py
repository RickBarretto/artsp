import json
import os
import select
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
from stdio import change, completion_items, encode


ROOT = Path(__file__).resolve().parents[1]


class StdioClient:
    def __init__(self, process):
        self.process = process
        self.buffer = b""

    def send(self, data):
        self.process.stdin.write(data)
        self.process.stdin.flush()

    def receive(self):
        deadline = time.monotonic() + 5
        while True:
            header, separator, payload = self.buffer.partition(b"\r\n\r\n")
            if separator:
                name, size = header.split(b":", 1)
                assert name == b"Content-Length"
                length = int(size)
                if len(payload) >= length:
                    self.buffer = payload[length:]
                    return json.loads(payload[:length])
            readable, _, _ = select.select([self.process.stdout], [], [], max(0, deadline - time.monotonic()))
            assert readable, "Timed out waiting for an ArtSP message"
            chunk = os.read(self.process.stdout.fileno(), 8192)
            assert chunk, "ArtSP closed stdout before sending a complete message"
            self.buffer += chunk

    def assert_no_message(self):
        readable, _, _ = select.select([self.process.stdout], [], [], 0.05)
        assert not readable and not self.buffer, "ArtSP replied to an incomplete frame"


def check_recovery(workspace):
    with subprocess.Popen(
        [ROOT / "bin" / "artsp", "--stdio"],
        cwd=workspace,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    ) as process:
        client = StdioClient(process)
        try:
            initialize = encode({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "🌍"}}})
            emoji = initialize.index("🌍".encode())
            client.send(initialize[:8])
            client.assert_no_message()
            client.send(initialize[8:emoji + 2])
            client.assert_no_message()
            client.send(initialize[emoji + 2:])
            assert client.receive()["id"] == 1

            client.send(b"Content-Length: 1\r\n\r\n{" + encode({
                "id": 2, "method": "textDocument/documentSymbol",
                "params": {"textDocument": {"uri": "untitled:unopened"}},
            }))
            assert client.receive()["error"]["code"] == -32700
            assert client.receive()["result"] == []

            entrypoint = workspace / "info.art"
            entrypoint.write_text('import "./probe.art"\nprice: 100\nprint price', encoding="utf-8")
            document = {"uri": entrypoint.as_uri(), "version": 1, "text": entrypoint.read_text()}
            client.send(encode({"method": "textDocument/didOpen", "params": {"textDocument": document}}))
            assert not client.receive()["params"]["diagnostics"]

            completion = {
                "id": 3, "method": "textDocument/completion", "params": {
                    "textDocument": {"uri": document["uri"]}, "position": {"line": 2, "character": 7},
                },
            }
            client.send(encode(completion))
            assert "price" in {item["label"] for item in completion_items(client.receive()["result"])}
            assert not (workspace / "executed.txt").exists(), "Workspace source was executed"

            incomplete = document["text"].replace("print price", "print [")
            client.send(encode(change(document["uri"], 2, {"text": incomplete})))
            diagnostics = client.receive()
            assert diagnostics["method"] == "textDocument/publishDiagnostics"
            assert [item["code"] for item in diagnostics["params"]["diagnostics"]] == ["unclosed-delimiter"]
            client.send(encode(completion))
            labels = {item["label"] for item in completion_items(client.receive()["result"])}
            assert "price" in labels and len(labels) > 1
            assert "privateMarker" not in labels
            assert not (workspace / "executed.txt").exists(), "Workspace source was executed"

            client.send(encode({"id": 4, "method": "shutdown"}) + encode({"method": "exit"}))
            assert client.receive() == {"jsonrpc": "2.0", "id": 4, "result": None}
            assert process.wait(timeout=5) == 0
            assert not process.stderr.read()
        finally:
            if process.poll() is None:
                process.kill()


def main():
    with tempfile.TemporaryDirectory() as directory:
        workspace = Path(directory)
        (workspace / "probe.art").write_text(
            'privateMarker: true\nwrite "executed" "executed.txt"\n', encoding="utf-8",
        )
        runtime = shutil.which("arturo") or Path.home() / ".arturo" / "bin" / "arturo"
        subprocess.run([runtime, "--colorless", ROOT / "tests" / "source-data.art"],
                       cwd=workspace, check=True, timeout=5)
        check_recovery(workspace)
    print("ArtSP recovery and source-data tests passed")


if __name__ == "__main__":
    main()
