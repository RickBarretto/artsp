Changelog
=========

## v0.1.0 — 2026-12-24

The first ArtSP preview brings completion, navigation, and live feedback to
Arturo files. It targets **Arturo 0.11.1 on Linux and WSL**.

### Editing

- Hover over built-ins to read documentation from your installed Arturo
  version. Type `function.` to complete attributes such as `inline` and
  `memoize`.
- See which argument to enter next in built-in and user-defined calls. For
  example, signature help highlights `quantity` after `calculate 100 `.
- Complete names declared in the file alongside Arturo built-ins.

### Navigation

- Jump to a definition, find references, or rename a symbol in the current
  file. A function parameter and an outer variable with the same name stay
  separate.
- Browse top-level variables and named functions in Outline. Nested functions
  appear under their enclosing function.

### Feedback while typing

- See unclosed blocks, unknown built-in attributes, and likely missing
  arguments in the editor.
- If you type `total: prcie` after declaring `price`, ArtSP can suggest
  `price`. Use **Quick Fix** to apply the correction.

Signature help covers prefix calls. See the [quick start](README.md#quick-start)
to try ArtSP and the [roadmap](ROADMAP.md) for cross-file navigation, pipelines,
and optional types.
