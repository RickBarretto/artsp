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


def main():
    launcher = Path(__file__).resolve().parents[1] / "bin" / "artsp"
    document = {"uri": "untitled:smoke", "version": 1, "text": 'append "🌍" "!"\nfunction.'}
    messages = [
        {"id": 1, "method": "initialize", "params": {}},
        {"method": "textDocument/didOpen", "params": {"textDocument": document}},
        {"id": 2, "method": "textDocument/hover", "params": {
            "textDocument": {"uri": document["uri"]}, "position": {"line": 0, "character": 2},
        }},
        {"id": 3, "method": "textDocument/completion", "params": {
            "textDocument": {"uri": document["uri"]}, "position": {"line": 1, "character": 9},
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
    replies = {message["id"]: message["result"] for message in decode(completed.stdout)}
    assert replies[1]["capabilities"]["hoverProvider"]
    assert "append" in replies[2]["contents"]["value"].lower()
    assert {item["label"] for item in replies[3]} == {"import", "export", "memoize", "inline"}
    assert replies[4] is None
    print("ArtSP stdio smoke test passed")


if __name__ == "__main__":
    main()
