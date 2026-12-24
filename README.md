# ArtSP

ArtSP is an Arturo language server. This development version targets Arturo 0.11.1 on Linux. Add the package's `bin` directory to PATH and launch `artsp --stdio` from your editor's LSP configuration. The companion VS Code client also accepts an absolute launcher path in the machine setting `arturo.languageServer.executable`.

The server supports request cancellation before dispatch and before sending a
reply. Analysis already running inside a handler finishes before the server can
discard its result.

The server currently supports versioned incremental document synchronization, runtime built-in hover and completion, and basic source-label and built-in attribute completion. Signature help uses the
installed runtime’s argument names for built-ins and declared parameters for
named functions in the same document. It handles nested prefix calls and block
arguments. Go to Definition resolves same-document labels,
named functions, and function parameters, including parameters that shadow an
outer variable. Rename Symbol edits the declaration and resolved references in
the same document. It rejects name collisions and ambiguous occurrences.
Find All References lists occurrences of the selected binding in the open document.
Outline and Go to Symbol in Editor list top-level variables and named functions,
with nested named functions grouped under their enclosing function.
Live diagnostics mark unclosed and mismatched delimiters, warn about unknown
attributes on top-level built-in calls, and hint at likely spelling mistakes
in simple top-level assignments. They also warn when a known prefix call
is still missing an argument before a new top-level assignment or a closing
parenthesis in a top-level expression. A Quick Fix can apply a spelling suggestion
to the current document version. The source analyzer uses Arturo's parser on guarded text and never executes parsed document data.

## Testing

From this directory, run `python3 tests/stdio.py` with Arturo 0.11.1 available.
The smoke test verifies initialization, hover, attribute and local completion,
UTF-16 incremental edits, stale version handling, built-in and user-defined signature help, scoped definitions,
same-document rename and references, document symbols, live diagnostics,
request cancellation, and shutdown over stdio.

Run `python3 tests/recovery.py` to check fragmented frames, recovery after
malformed JSON and incomplete source, and that the parser treats file names and
URLs as source text. The test also opens a temporary workspace entrypoint with
an import and checks that it never executes.

### Test ArtSP in VS Code

Keep the `extension/` and `artsp/` checkouts next to each other. Install Arturo
0.11.1 in the same Linux or WSL environment that runs the VS Code extension
host.

1. Open the `extension/` directory as the VS Code workspace. Run `npm ci` and
   `npm run compile` from that directory.
2. Press **F5** with the **Extension** launch configuration selected. It adds the
   sibling `artsp/bin` directory to the Development Host's `PATH`.
3. Open an Arturo file in the **Extension Development Host**. Hover over
   `append`. Type `function.` and press **Ctrl+Space** to check for `inline`,
   `memoize`, `import`, and `export`. Add `price: 100` and trigger completion on
   the next line to check for `price`. Type `replace "Hello world" "world" `
   with a trailing space to see `replacement` highlighted in signature help.
   Define `calculate: function [price :integer quantity][price * quantity]`
   and type `calculate 100` followed by a space to highlight `quantity`.
   Press **F12** on `price` in `print price` to jump to `price: 100`. Press
   **Shift+F12** to list both occurrences, or press **F2** and enter `amount`
   to rename them.
4. Type `print [` and check **Problems** for the open delimiter. Add `]` to
   clear it. With `price: 100` on the previous line, `total: prcie * 2`
   should suggest `price`. Put the cursor on `prcie`, press **Ctrl+.**, and
   choose **Replace `prcie` with `price`**.

If you launch with `code --extensionDevelopmentPath="$(pwd)"` instead, run it
from `extension/` and set the executable in the Development Host's User
settings. In WSL, use **Preferences: Open Remote Settings (JSON)**. For a
checkout at `/home/rickd/projects/libs/arturo/lsp`, the setting is:

```json
{
  "arturo.languageServer.executable": "/home/rickd/projects/libs/arturo/lsp/artsp/bin/artsp"
}
```

Run **Developer: Reload Window** in the Development Host after changing the
setting or rebuilding the client. If activation reports a missing
`out/extension` module, compile the extension first. If **View → Output → ArtSP**
shows `spawn artsp ENOENT`, check the launch configuration or executable setting.

5. Open **Outline** or press **Ctrl+Shift+O** to browse the current document’s
   variables and functions.
