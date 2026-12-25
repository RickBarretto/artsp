Develop and test ArtSP
======================

Use Arturo 0.11.1 in the same Linux or WSL environment that runs the editor
extension host.

Server tests
------------

Run these commands from the ArtSP checkout.

~~~~ sh
python3 tests/stdio.py
python3 tests/recovery.py
python3 tests/review.py
python3 tests/local_imports.py
python3 tests/packages.py
python3 tests/workspace_symbols.py
python3 tests/imported_hover.py
python3 tests/imported_completion.py
python3 tests/cross_file_references.py
python3 tests/cross_file_rename.py
~~~~

The stdio test covers initialization, incremental UTF-16 edits, completion,
hover, signature help, navigation, rename, document symbols, diagnostics,
Quick Fix, cancellation, and shutdown. The recovery test checks fragmented
messages, malformed JSON, incomplete source, and source-only parsing. It also
opens a temporary workspace entrypoint and checks that its import does not write
its marker file. The review regressions cover Arturo string forms, executable
blocks, type and method symbols, hover, completion, and signature help.

Test local import navigation
----------------------------

Open a folder as the workspace and add these two files.

~~~~ arturo
; helpers.art
double: function [value][value * 2]
~~~~

~~~~ arturo
; main.art
import ./{helpers.art}!
print double 5
~~~~

Press <kbd>F12</kbd> on `double` in `main.art` to jump to `helpers.art`.
You can also write `import relative "helpers.art"!`. Edit the declaration
in an open `helpers.art` buffer and try again before saving.

To test a transitive import, move `double` into `shared.art` and replace the
contents of `helpers.art` with `import ./{shared.art}!`. F12 from `main.art`
should jump to the declaration in `shared.art`.

These checks use the ArtSP development launcher. ArtSP follows literal imports
within the same workspace root and prefers open buffers. Each file is visited
once, so cycles terminate and shared dependencies count once.

ArtSP looks for a definition at the nearest import depth. If two declarations
match at that depth, Go to Definition returns no result. The search checks up
to 128 imported paths per request and leaves imports unevaluated.

Test installed package navigation
---------------------------------

Open a workspace file that imports a package you already have installed. For
example, with `mimetypes` installed, press <kbd>F12</kbd> on `mimetype`.

~~~~ arturo
import "mimetypes"!
mimetype "image.png"
~~~~

ArtSP reads the installed spec or `info.art` for the entry path. It indexes
top-level declarations and methods exposed through explicit module exports.

Hover over `"mimetypes"` or `{mimetypes}` in an import to see the installed
version and the installed README. ArtSP falls back to source comments or
the descriptor description when there is no README. README filenames are
matched without regard to case. ArtSP renders Markdown and shows plain-text
documentation as text. Relative links open package files, and heading links
jump to the corresponding line when the heading is found. The footer links
to the README, changelog, license, and repository when available. Press
<kbd>Ctrl</kbd> and click the import name to open the entry file.

Package parts declared in `info.art` work the same way. For example, with
`bdd` installed, `import {bdd/reporter}!` shows the reporter's own documentation
and opens its source. ArtSP uses module-specific Markdown or source comments.

Navigation supports literal package names, exact `.version:` pins, and
`.min.version:` constraints. By default it prefers the newest installed
stable release. Namespace imports and dynamic exports are outside this
lookup. ArtSP leaves package descriptors and source unevaluated and performs
no downloads.

When a package or requested version is missing, ArtSP shows a hint on the
import. With the companion development client, press <kbd>Ctrl+.</kbd> and
choose **Install Arturo package**, then confirm. An exact pin installs that
version. For a minimum constraint, the Quick Fix offers the specified minimum
version. After a successful install, the client refreshes diagnostics.

Test hover for imported symbols
-------------------------------

Hover over the use of a symbol imported from a relative file or an installed
package. ArtSP follows the same declaration as Go to Definition and prefers
unsaved source. A function hover shows its declared parameter types and any
return types, options, and examples written in its documentation comments.

For a quick check, put a typed function in `helpers.art` with a leading
`;; description: « ...` comment in its body. In `main.art`, use
`import ./{helpers}!` and hover over a call to the function. Hover over
`./{helpers}` itself to see the target file and its opening documentation
comment. Ctrl-click the import to open the file.

Test completion for imported symbols
------------------------------------

Put `double: function [value :integer][value * 2]` in `helpers.art`. In
`main.art`, put `import ./{helpers}!` on the first line and type `dou` on
the next. Press <kbd>Ctrl+Space</kbd> to see `double` and its signature.
The detail includes documented return types or types ArtSP can infer from
simple expressions such as `value * 2`. VS Code shows the symbol type next
to the name and the library, relative file path, or package on the right.
Expand the completion details to see the full signature.

The same search follows transitive local imports and the selected versions
of installed packages. Unsaved buffers take precedence. ArtSP omits names
that match multiple declarations at the nearest import depth.

Test references across files
----------------------------

Put `double: function [value][value * 2]` in `helpers.art`. Import it from
two files, call `double` in each, and press <kbd>Shift+F12</kbd> on a call.
The results should include both calls. Edit one caller without saving and
repeat the search to check the updated location.

ArtSP matches each use to its declaration through the same import lookup
used for Go to Definition. The search covers indexed workspace files and
respects package version pins and local shadowing.

Test rename across files
------------------------

Press <kbd>F2</kbd> on a top-level workspace declaration or an imported use.
ArtSP prepares one edit for the declaration and its resolved uses. In VS Code,
edits to open buffers are tied to the document versions ArtSP inspected.

ArtSP rejects the edit when it encounters a conflict, an unresolved import
or use, a dynamic symbol lookup, or an incomplete workspace scan. The error
names the file or limit when a scan cannot finish. Installed package
declarations are read-only for rename.

Test workspace symbol search
----------------------------

Open an Arturo folder in VS Code and press <kbd>Ctrl+T</kbd>. Search for a
declaration in an unopened `.art` file, then rename it in an unsaved buffer
and search again. Closing the buffer restores the result from disk.

ArtSP includes exports from installed packages imported by indexed files.
Search is case-insensitive and ranks exact matches, prefixes, substrings, and
subsequences in that order. It returns up to 200 results.

Each search checks up to 512 workspace files and 128 distinct package imports.
The disk scan skips hidden paths and symlinks and checks up to 256 directories
and 4,096 entries. Open Arturo buffers within the workspace take precedence
over files on disk.

VS Code smoke test
------------------

Keep the `extension/` and `artsp/` checkouts next to each other.

1. Open `extension/` as the VS Code workspace and run:

   ~~~~ sh
   npm ci
   npm run compile
   ~~~~

2. Select the **Extension** launch configuration and press **F5**. It adds
   the sibling `artsp/bin` directory to the Development Host's `PATH`.
3. Open an Arturo file in the Development Host. Hover over `append`, then
   trigger completion after `function.` and check for `inline`, `memoize`,
   `import`, and `export`.
4. Run the [README example](../README.md#quick-start). Try Find All
   References, Rename Symbol, and Outline in the same document.
5. Type `print [` and check **Problems**. Add `]` to clear the diagnostic.
   With `price: 100` above `total: prcie * 2`, choose the Quick Fix for
   `prcie`.

For a CLI launch, run this from `extension/`.

~~~~ sh
code --extensionDevelopmentPath="$(pwd)"
~~~~

Set `arturo.languageServer.executable` in User settings in the Development
Host. In WSL, use **Preferences: Open Remote Settings (JSON)**. For the
checkout used in this workspace, the setting is:

~~~~ json
{
  "arturo.languageServer.executable": "/home/rickd/projects/libs/arturo/lsp/artsp/bin/artsp"
}
~~~~

### Startup errors

- If activation reports a missing `out/extension` module, run `npm run compile`.
- If **View → Output → ArtSP** shows `spawn artsp ENOENT`, check the launch
  configuration or the executable setting.
- Run **Developer: Reload Window** after changing the executable or rebuilding
  the client.
