Changelog
=========

## v0.3.0 — December 26, 2026

This release adds project-wide diagnostics and Quick Fixes, workspace auto-imports,
and first-pass type hints for values and pipelines. It also improves support for
Arturo aliases, Unitt tests, and source documentation.

### Diagnose unresolved names and package imports

- Report unresolved calls as errors, including names used inside Unitt test
  bodies. Offer Quick Fixes to ignore a diagnostic or create a definition in
  the current scope.
- Explain missing, ambiguous, and stale package imports. Offer fixes to remove
  unused imports, install a package, or pin an import to an installed or latest
  remote version.
- Warn when package imports are unpinned and offer fixes for the latest
  installed version or the latest remote version.
- Refresh diagnostics in open files when an imported local file changes.

### Complete workspace names and show inferred types

- Offer workspace declarations as completions and add an import Quick Fix when
  a unique local definition is found.
- Show inferred types for assigned values, pipeline stages, and block elements.
  Collection operations such as `first` and `get` preserve known element types.
- Improve signature help for attributes and hide private parameter prefixes.
  Incomplete Unitt calls now receive hints at test boundaries.

### Follow Arturo symbols and documentation

- Add Quick Fixes between built-in function names and their symbolic aliases.
- Link built-in source navigation to Arturo's source and open the official
  documentation from hovers. Package hovers link to pkgr.art.
- Improve call hierarchy and expression-boundary recovery for infix calls,
  pipelines, attributes, aliases, and executable blocks.

### Try v0.3.0 in VS Code

ArtSP requires Arturo 0.11.1 on Linux or WSL. Install the language server
package in the environment that runs the VS Code extension host:

```sh
arturo -p install artsp 0.3.0
```

For a source checkout, open `extension/` as the workspace and run `bun dev`.
Set `arturo.languageServer.executable` in the Extension Development Host's
User settings to the absolute path of `artsp/bin/artsp`:

```json
{
  "arturo.languageServer.executable": "/absolute/path/to/lsp/artsp/bin/artsp"
}
```

Create `helpers.art` and `main.art` in the same folder:

```arturo
; helpers.art
double: function [value :integer][value * 2]
```

```arturo
; main.art
import ./{helpers}!
print double 5
```

In VS Code, press <kbd>F12</kbd> on `double` to open its definition. Hover to
see its signature, or press <kbd>F2</kbd> to rename it and its resolved uses.
Press <kbd>Shift+F12</kbd> to find references and <kbd>Ctrl+T</kbd> /
<kbd>Cmd+T</kbd> to search workspace symbols.

To try workspace auto-imports, temporarily remove the import in `main.art` and
type `dou`. Choose `double` from completion and select **Add import**. To try
the unresolved-call diagnostic and its Quick Fixes, add:

```arturo
tripleVal 4
```

ArtSP reports `tripleVal` as an error. Press <kbd>Ctrl+.</kbd> /
<kbd>Cmd+.</kbd> to add an ignore comment or create a definition in the
current scope.

Type inference appears on assignments, collections, and pipeline results:

```arturo
items: [1 2 3]
head: items | first
second: items | get 1
```

The block is inferred as a block of integers, and both results as integers.
Hover over `items`, `head`, or `second` to inspect the inferred type.

Unitt test bodies receive the same navigation and diagnostics. Type `expects`
or `expects.be` inside this example to try signature help and attribute
completion while the call is still incomplete:

```arturo
import.version:4.0.1 {unitt}!

describe "Arturo" [
    it "should double a value" [
        expects (double 5) 10
    ]
]
```

## v0.2.0

ArtSP can follow local and installed package imports across files. The editor
uses the same resolution for navigation, hover, and completion.

### Navigate a workspace

- Press <kbd>F12</kbd> on a name imported from a relative file or an installed
  package. ArtSP follows transitive local imports and respects package version
  pins. Unsaved buffers take precedence over disk contents.
- Press <kbd>Ctrl+T</kbd> to search workspace declarations and exports from
  imported packages. Use <kbd>Shift+F12</kbd> to find resolved references across
  indexed files.
- Press <kbd>F2</kbd> to rename a workspace declaration and its resolved uses.
  ArtSP rejects the edit when it detects an ambiguity, conflict, or incomplete
  scan.

### Read docs and complete imported names

- Hover over built-in names or symbolic aliases for signatures, attributes,
  return types, and examples. Imported functions show the documentation
  available at their source declaration.
- Hover over an import for its source or installed README. Ctrl-click the
  import to open its target. Package hovers include available links to the
  README, changelog, license, and repository.
- Press <kbd>Ctrl+Space</kbd> for imported names. The suggestion row shows the
  symbol type and its library, file, or package. Expand the details for the
  signature and available return types.
- Missing packages and versions get a hint with an install command. The
  companion development client offers an install Quick Fix with confirmation.

### Try it in VS Code

Open a folder with these two files and use the development launcher described
in the [VS Code smoke test](docs/development.md#vs-code-smoke-test).

~~~~ arturo
; helpers.art
double: function [value :integer][value * 2]
~~~~

~~~~ arturo
; main.art
import ./{helpers}!
print double 5
~~~~

Hover over `double` to see its signature. Press <kbd>F12</kbd> to jump to
`helpers.art` or <kbd>F2</kbd> to rename the declaration and its call.

## v0.1.1 — December 24, 2026

This patch fixes false delimiter errors in strings, brings navigation into
common executable blocks, and makes editor suggestions easier to use.

[Try the fixes](#try-the-fixes-in-v011) · [Use v0.1.1 in VS Code](#use-v011-in-vs-code)

### Read and navigate more Arturo code

- Brackets inside `«` strings and nested curly strings stay out of diagnostics.
  Later declarations still appear in Outline.
- Go to Definition and Rename Symbol follow names inside common executable
  blocks such as `loop` and `if`, including variables assigned inside a loop.
- Outline distinguishes object types, methods, and functions with attributes
  such as `.memoize`.

### Get better help while typing

- Hover over a local function to see its parameters and native type annotations.
- Completion narrows as you type and shows symbol kinds, built-in types, and
  descriptions. Press <kbd>Ctrl</kbd>+<kbd>Space</kbd> after `function [x].` to
  see its attributes.
- Dictionary and type literals each count as one argument. After
  `set #[a: 1]` followed by a space, signature help highlights `index`.

### Try the fixes in v0.1.1

Open this example in VS Code. The brackets inside the strings should stay
out of **Problems**, and `html` should appear in **Outline**.

~~~~ arturo
note: « remember: [draft
html: {<b>{bold}</b> [link}

total: 0
loop 1..3 'i [
    total: total + i
]
print total
~~~~

Press <kbd>F12</kbd> on `total` inside the loop to jump to `total: 0`.
Press <kbd>F2</kbd> there to rename the binding and its uses in the file.

### Use v0.1.1 in VS Code

Once v0.1.1 is available in pkgr.art, install it in the same Linux or WSL
environment that runs the extension host:

~~~~ sh
arturo -p install artsp 0.1.1
~~~~

> [!IMPORTANT]
> The companion client built for v0.1.0 prefers that version when it is also
> installed. To test this patch, set `arturo.languageServer.executable` to the
> absolute path of your installed `~/.arturo/packages/bin/artsp` launcher and
> run **Developer: Reload Window**. For a source checkout, use its `bin/artsp`
> instead.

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
