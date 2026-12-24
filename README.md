# ArtSP

ArtSP is an Arturo language server. This development version targets Arturo 0.11.1 on Linux. Add the package's `bin` directory to PATH and launch `artsp --stdio` from your editor's LSP configuration. The companion VS Code client also accepts an absolute launcher path in the machine setting `arturo.languageServer.executable`.

The server currently supports full-document synchronization, runtime built-in hover and completion, and basic source-label and built-in attribute completion. The source analyzer uses Arturo's parser on guarded text and never executes parsed document data.

## Testing

From this directory, run `python3 tests/stdio.py` with Arturo 0.11.1 on PATH. The smoke test sends JSON-RPC messages to the launcher and verifies initialization, hover, attribute completion, and shutdown.

For a VS Code smoke test, run `npm ci` and `npm run compile` in the extension checkout. From there, launch `code --extensionDevelopmentPath="$(pwd)"`. Set `arturo.languageServer.executable` to the absolute path of `artsp/bin/artsp` in VS Code user settings. Open an Arturo document, hover over `append`, and trigger completion after `function.`.
