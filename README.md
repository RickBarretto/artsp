# ArtSP

ArtSP is an Arturo language server. This development version targets Arturo 0.11.1 on Linux. Add the package's `bin` directory to PATH and launch `artsp --stdio` from your editor's LSP configuration. The companion VS Code client also accepts an absolute launcher path in the machine setting `arturo.languageServer.executable`.

The server currently supports full-document synchronization, runtime built-in hover and completion, and basic source-label and built-in attribute completion. The source analyzer uses Arturo's parser on guarded text and never executes parsed document data.
