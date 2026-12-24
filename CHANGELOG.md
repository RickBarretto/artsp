Changelog
=========

## v0.1.0 — 2026-12-24

First preview of ArtSP, an Arturo language server for Arturo 0.11.1 on Linux
and WSL.

### Added

- JSON-RPC over stdio with byte-based framing, UTF-16 positions, versioned
  incremental document sync, and cancellation before dispatch or reply.
- Built-in completion and hover from the installed Arturo runtime, attribute
  completion, and basic completion for source labels.
- Signature help for built-in and same-document functions in nested prefix
  calls, including native typed parameter lists.
- Same-document definition, references, rename, and document symbols. Scope
  resolution distinguishes a function parameter from an outer name it shadows.
- Live diagnostics for delimiter errors, unknown top-level built-in attributes,
  likely misspellings, and missing arguments at clear call boundaries.
- Quick Fix actions that apply spelling suggestions to the current document
  version.
- A launcher, stdio and recovery tests, and setup instructions for the companion
  VS Code client.

### Preview limitations

Navigation and rename cover the current document. Signature help covers prefix
calls. Cancellation can discard a result after a handler finishes. The
[roadmap](ROADMAP.md) tracks cross-file analysis, pipelines, and optional types.
