Contributing
============

Use Arturo 0.11.1 on Linux or WSL and Python 3 for the server tests. The
server has no external package dependencies.

## Get started

~~~~ sh
git clone https://github.com/RickBarretto/artsp.git
cd artsp
python3 tests/stdio.py
python3 tests/recovery.py
~~~~

Run `./bin/artsp --stdio` to start the server directly. It waits for framed
LSP messages on stdin. To test in an editor, follow the
[VS Code development setup](docs/development.md#vs-code-smoke-test). That setup
uses the companion extension checkout with the ArtSP client changes.

## Architecture

1. [`bin/artsp`](bin/artsp) finds Arturo and launches [`cli.art`](cli.art).
   The CLI loads [`src/server.art`](src/server.art).
2. [`src/protocol/transport.art`](src/protocol/transport.art) owns byte
   framing, JSON decoding, stdio I/O, the request queue, and cancellation.
   It keeps protocol messages on stdout.
3. [`src/server.art`](src/server.art) dispatches LSP methods and keeps open
   documents and their versions. [`src/workspace/documents.art`](src/workspace/documents.art)
   applies edits and converts between UTF-16 positions and Arturo string
   offsets.
4. [`src/analysis/`](src/analysis/) builds the runtime metadata catalog,
   parses guarded source, indexes declarations and scopes, and analyzes
   prefix calls and diagnostics. Keep this layer independent of the editor
   and JSON-RPC.
5. [`src/providers/`](src/providers/) converts analyzer results into
   document symbols and code actions. The VS Code language client lives
   in the companion extension repository and launches ArtSP over stdio.

A request reads the current document snapshot, analyzes text, then converts
source ranges into editor positions. Requests cancelled during a handler can
have their reply discarded when that handler returns.

## Work with source safely

Treat editor text and filesystem content as data. Keep execution limited to
ArtSP's own trusted modules. Pass raw text through the guarded parser and
leave workspace imports, package metadata, and declaration files unevaluated.
Future file resolution should use explicit paths confined to authorized roots.

Use the analyzer's source ranges in providers. Convert to UTF-16 only at the
LSP boundary, and preserve the document version on diagnostics and edits that
depend on a snapshot.

## Verify a change

Use the stdio test for LSP behavior and the recovery test for malformed input,
fragmented frames, and the source-data boundary. Add a regression case when
existing coverage misses a failure. For an editor-facing change, also try the
corresponding feature in the Extension Development Host.
