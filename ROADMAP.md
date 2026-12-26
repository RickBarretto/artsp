Roadmap
=======

ArtSP adds static language intelligence while keeping Arturo's runtime dynamic.
The server and analysis engine live outside the VM. Workspace code, package
descriptors, and optional declarations are read as data.

## v0.1.0 preview

- [x] JSON-RPC stdio transport, UTF-16 incremental synchronization, and request
  cancellation at dispatch and reply boundaries.
- [x] Runtime built-in metadata, built-in and attribute completion, and hover.
- [x] Error-tolerant source scanning with guarded native parsing.
- [x] Prefix signature help for built-in and same-document functions.
- [x] Same-document definition, references, rename, and document symbols.
- [x] Delimiter, attribute, typo, and missing-argument diagnostics with a
  spelling Quick Fix.
- [x] Companion VS Code development client for `art`, `art-test`, and
  `art-config`.

See the [changelog](CHANGELOG.md) for preview behavior and limits.

## Shipped since v0.1.0

- [x] Go to Definition across direct, literal local imports in the same
  workspace root. Open buffers take precedence over disk contents.
- [x] Follow transitive local imports with cycle detection.
- [x] Go to Definition for literal installed package imports. Read descriptors
  and exports from source without executing them or downloading packages.
- [x] Hint when a literal package or requested version is missing. Offer an
  install Quick Fix in the companion VS Code development client.
- [x] Search workspace declarations and imported package exports through
  Workspace Symbols.
- [x] Show signatures and source documentation on hover for imported symbols.
- [x] Complete symbols from local imports and installed package exports.
- [x] Find statically resolved references across indexed workspace files.
- [x] Rename statically resolved workspace declarations across files.
- [x] Add call hierarchy where resolution is clear.
- [x] Improve expression boundaries and scope recovery for attributes, aliases,
  infix expressions, executable blocks, and pipelines.

## Future milestones

- [ ] Read native typed parameters, documentation annotations, and optional
  `.d.art` signatures and shapes as inputs to type inference.
- [ ] Resolve unions, generics, overloads, and iterator bindings. Propagate
  inferred types through assignments, calls, and pipeline stages.
- [ ] Add field completion, pipeline-aware ranking, and diagnostics for type
  mismatches, unused variables, and statically unreachable code.
- [ ] Add semantic highlighting and inlay hints. Validate the editor-independent
  analyzer API with Debug source mapping.
- [ ] Coordinate distribution of the VS Code integration in the companion
  extension repository.
