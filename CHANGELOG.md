Changelog
=========

## Unreleased

- ArtSP treats `«` strings and nested curly strings as text. Brackets inside
  them no longer produce delimiter errors or hide later declarations.
- Go to Definition and Rename Symbol resolve references inside common
  executable blocks such as `loop` and `if`.
- Outline shows object types, methods, and named functions with attributes.
- Hover shows signatures for local functions. Completion filters by the
  typed prefix, includes symbol kinds and built-in docs, and offers attributes
  after `function [x].`. Dictionary and type literals each count as one
  argument in signature help.

## v0.1.0 — December 24, 2026

The first ArtSP preview brings completion, navigation, and live feedback to
Arturo files. Use the examples below to try it in your editor.

[Get started](#get-started) · [Explore a call](#explore-a-call) ·
[Navigate a file](#navigate-a-file) · [Fix a typo](#fix-a-typo)

### Get started

> [!IMPORTANT]
> This preview requires **Arturo 0.11.1** on Linux or WSL. For VS Code, use an
> extension build with the ArtSP client. See the
> [Development Host setup](docs/development.md#vs-code-smoke-test).

From the ArtSP checkout, start the launcher:

~~~~ sh
./bin/artsp --stdio
~~~~

The server waits for editor messages on stdin. Press <kbd>Ctrl</kbd>+<kbd>C</kbd>
to stop this check. In VS Code User settings, set
`arturo.languageServer.executable` to your checkout’s launcher. In WSL, set it
in **Remote Settings (JSON)**.

~~~~ json
{
  "arturo.languageServer.executable": "/absolute/path/to/artsp/bin/artsp"
}
~~~~

### Explore a call

Save this example as `calculate.art` and open it in your editor.

~~~~ arturo
calculate: function [price :integer quantity][
    price * quantity
]

print calculate 100 3
~~~~

On a new line, type `calculate 100` followed by a space. Signature help
highlights `quantity`. Type `function.` and press <kbd>Ctrl</kbd>+<kbd>Space</kbd>
to see attributes such as `inline` and `memoize`.

> [!TIP]
> Try `append [1] 2` and hover over `append` to see its documentation from the
> installed Arturo runtime.

### Navigate a file

Use the same example to try these VS Code commands.

| Action | Shortcut | What to expect |
| --- | --- | --- |
| Go to Definition | <kbd>F12</kbd> | Jump from the call to the declaration of `calculate`. |
| Find All References | <kbd>Shift</kbd>+<kbd>F12</kbd> | List the references to the selected binding. |
| Rename Symbol | <kbd>F2</kbd> | Rename the declaration and its references in this file. |
| Go to Symbol in Editor | <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>O</kbd> | Browse variables and functions. Nested functions appear under their enclosing function in **Outline**. |

### Fix a typo

In a separate Arturo file, add:

~~~~ arturo
price: 100
total: prcie
~~~~

Put the cursor on `prcie`, press <kbd>Ctrl</kbd>+<kbd>.</kbd>, and choose
**Replace `prcie` with `price`**. The hint clears after the edit.

You can also type `print [` to see an unclosed-delimiter diagnostic. Add
`]` to clear it.

> [!NOTE]
> Navigation and rename stay within the current file, and signature help
> covers prefix calls. See the [roadmap](ROADMAP.md) for cross-file analysis,
> pipelines, and optional types.
