<p align="center">
    <img src="./assets/artsp-light.svg#gh-light-mode-only" alt="ArtSP scorpion logo" width="120" />
    <img src="./assets/artsp-dark.svg#gh-dark-mode-only" alt="ArtSP scorpion logo" width="120" />
</p>

<h1 align="center"><i>inspect <b>ArtSP</b></i></h1>

<p align="center">
    <i>Find your way through Arturo code.</i>
    <br><br><br>
    <img src="./docs/arturo-light-mode.png#gh-light-mode-only" alt="Arturo logo" width="20" />
    <img src="./docs/arturo-dark-mode.png#gh-dark-mode-only" alt="Arturo logo" width="20" />
    <br>
    <b>~ CODE IS ART ~</b>
    <br><br>
</p>

<p align="center">
    <a href="https://arturo-lang.io/"><img src="https://img.shields.io/badge/language-Arturo-000000?style=flat&amp;colorA=000000&amp;colorB=000000" alt="Language: Arturo" /></a>
    &nbsp;
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-000000?style=flat&amp;colorA=000000&amp;colorB=000000" alt="MIT license" /></a>
</p>

ArtSP is a language server written in Arturo. Open this example in your
editor and jump from the call to the definition of `calculate`.

~~~~ arturo
calculate: function [price :integer quantity][
    price * quantity
]

print calculate 100 3
~~~~

> [!IMPORTANT]
> ArtSP v0.3.0 targets **Arturo 0.11.1 on Linux**, including WSL. You need
> an editor running ArtSP as a language server to use the navigation example.

[At a glance](#at-a-glance) · [Installation](#installation) ·
[Quick start](#quick-start) · [Use from your editor](#use-from-your-editor) ·
[Documentation](#documentation)


At a glance
-----------

| When you want to… | ArtSP can… |
| --- | --- |
| See what a function accepts | Show built-in hover docs and highlight the active argument for built-in and user-defined prefix calls. |
| Discover a name or attribute | Complete built-ins, source labels, and built-in attributes such as `function.memoize`. |
| Move through a project | Follow local and installed package imports; search workspace symbols; find references; rename bindings; and browse call hierarchy. |
| Catch a mistake | Diagnose unresolved calls, package import issues, unmatched delimiters, unknown attributes, and missing arguments. Get targeted Quick Fixes. |
| Understand values | See inferred types for assignments, collections, and pipeline stages. |
| Find Arturo documentation | Open built-in source and official docs, with package links to pkgr.art. |

Built-in documentation comes from the installed Arturo runtime. ArtSP parses
workspace text as data and leaves imports unevaluated.


Installation
------------

From your ArtSP checkout, add the launcher to your shell's `PATH` for the
current session.

~~~~ sh
export PATH="$(pwd)/bin:$PATH"
artsp --stdio
~~~~

The launcher looks for Arturo on `PATH` and in `~/.arturo/bin`. Stop the
terminal process with **Ctrl+C** once you’ve verified it starts. Your editor
will start its own server.

The [development guide](docs/development.md) covers building the companion
VS Code extension from its checkout.


Quick start
-----------

1. Configure your editor to start `artsp --stdio`.
2. Save the opening example as `calculate.art` and open it in the editor.
3. Put the cursor on `calculate` in `print calculate 100 3` and choose **Go to
   Definition**. The editor should jump to the declaration on the first line.
4. On a new line, type `calculate 100` followed by a space. Signature help
   should highlight `quantity`.

> [!TIP]
> Try `total: prcie` below `price: 100`. Open **Quick Fix** on `prcie` to
> replace it with `price`.


Use from your editor
-------------------

### VS Code

In User settings, point the Arturo extension at your launcher. In WSL, use
**Preferences: Open Remote Settings (JSON)**.

~~~~ json
{
  "arturo.languageServer.executable": "/absolute/path/to/artsp/bin/artsp"
}
~~~~

The client supports `art`, `art-test`, and `art-config` documents. Reload
the window after changing the executable.

| Action | VS Code shortcut |
| --- | --- |
| Go to Definition | **F12** |
| Find All References | **Shift+F12** |
| Rename Symbol | **F2** |
| Go to Symbol in Editor | **Ctrl+Shift+O** |
| Quick Fix | **Ctrl+.** |

### Other editors

Set the LSP command to `["artsp", "--stdio"]` and associate it with Arturo
documents. ArtSP uses UTF-16 positions and versioned incremental document
updates.


Documentation
-------------

- [Contributing](CONTRIBUTING.md) covers onboarding and the architecture.
- [Changelog](CHANGELOG.md) records release changes.
- [Roadmap](ROADMAP.md) tracks upcoming milestones.
- [Development and testing](docs/development.md) covers the stdio checks,
  VS Code setup, and startup errors.
- Static analysis is conservative around dynamic Arturo behavior. Inference is
  strongest for literal values, known declarations, and statically resolved
  calls and pipelines.


FAQ
---

### What's in a name?

The name ArtSP comes from **Arturo** and **Language Server Protocol**. I went
with ArtSP because it sounds better than ArtLSP.

While designing the logo, the letters **SP** made me think of São Paulo. An
**art museum** felt fitting for ArtSP, so I modeled the scorpion’s body on the
building of MASP, the São Paulo Museum of Art.
