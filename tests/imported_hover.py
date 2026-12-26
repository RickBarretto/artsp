import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import definition, exchange, location, opened
from packages import package
from stdio import change


def hover(request, uri, line, column=8):
    return {
        "id": request, "method": "textDocument/hover",
        "params": {"textDocument": {"uri": uri}, "position": {"line": line, "character": column}},
    }


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-imported-hover.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        workspace.mkdir()
        home = base / "home"
        cache = home / ".arturo" / "packages" / "cache"
        main_uri = (workspace / "main.art").as_uri()

        helper = workspace / "helpers.art"
        helper_source = (
            ";; description: « Helpers for arithmetic.\n"
            "import ./{shared}!\n"
            ";; This is the fallback description.\n"
            "double: function [value :integer][\n"
            "    ;; description: « Double the supplied integer.\n"
            "    ;; returns: :integer\n"
            "    ;; options: [\n"
            "    ;;     offset: :integer « Add a value | afterward.\n"
            "    ;; ]\n"
            "    ;; example: {double 5}\n"
            "    value * 2\n"
            "]\n"
        )
        helper.write_text(helper_source, encoding="utf-8")
        helper_uri = helper.as_uri()
        shared = workspace / "shared.art"
        shared.write_text(
            "; The leading comment documents this declaration.\n"
            "triple: function [value :integer][value * 3]\n"
            "write \"executed\" \"marker.txt\"\n",
            encoding="utf-8",
        )
        (workspace / "duplicate.art").write_text("double: function [x][x]\n", encoding="utf-8")
        outside = base / "outside.art"
        outside.write_text("double: function [x][x]\n", encoding="utf-8")
        (workspace / "link.art").symlink_to(outside)

        older = package(
            cache, "fixture", "1.0.0",
            'export module [\n'
            '    fromPackage: method.public [amount :integer][\n'
            '        ;; description: « Selected from the pinned release.\n'
            '        amount\n'
            '    ]\n'
            ']!\n'
            'double: function [x][x]\n',
        )
        package(cache, "fixture", "2.0.0", "fromPackage: function [text :string][text]\n")
        source = 'import ./{helpers}!\nimport.version:1.0.0 {fixture}!\nprint double 5\nprint triple 5\nprint fromPackage 5'
        close_helper = {"method": "textDocument/didClose", "params": {"textDocument": {"uri": helper_uri}}}
        env = {**os.environ, "HOME": str(home)}
        output = exchange(
            workspace,
            [
                opened(main_uri, source),
                hover(14, main_uri, 0, 12),
                definition(15, main_uri, 0, 12),
                hover(1, main_uri, 2),
                definition(2, main_uri, 2, 8),
                hover(3, main_uri, 3),
                hover(4, main_uri, 4),
                definition(5, main_uri, 4, 8),
                opened(helper_uri, helper_source),
                change(helper_uri, 2, {"text": ";; From the unsaved buffer.\ndouble: function [value :floating][value]"}),
                hover(6, main_uri, 2),
                hover(16, main_uri, 0, 12),
                definition(7, main_uri, 2, 8),
                close_helper,
                hover(8, main_uri, 2),
                opened(main_uri, 'import ./{helpers}!\nimport ./{duplicate}!\nimport {fixture}!\nprint double 5', 2),
                hover(9, main_uri, 3),
                definition(10, main_uri, 3, 8),
                opened(main_uri, 'import ./{link.art}!\nprint double 5', 3),
                hover(11, main_uri, 1),
                hover(17, main_uri, 0, 12),
                opened(main_uri, 'import ./{helpers}!\ndouble: function [value :string][value]\nprint double 5', 4),
                hover(12, main_uri, 2),
                opened(main_uri, 'print double 5\nimport ./{helpers}!', 5),
                hover(13, main_uri, 0),
                opened(main_uri, 'import relative "helpers"!', 6),
                hover(18, main_uri, 0, 20),
                opened(main_uri, 'import ./"helpers.art"!', 7),
                hover(19, main_uri, 0, 13),
                opened(main_uri, 'import "./helpers.art"!', 8),
                hover(20, main_uri, 0, 13),
                opened(main_uri, 'import ./{../outside.art}!', 9),
                hover(21, main_uri, 0, 15),
                opened(main_uri, 'import ./{missing}!', 10),
                hover(22, main_uri, 0, 12),
            ],
            env=env, rootUri=workspace.as_uri(),
        )
        operand = output[14]
        assert operand["contents"]["kind"] == "markdown"
        assert "**Local file** · helpers.art" in operand["contents"]["value"]
        assert "Helpers for arithmetic." in operand["contents"]["value"]
        assert operand["contents"]["value"].endswith(f"[View source](<{helper_uri}>)")
        assert operand["range"] == location(main_uri, 0, 7, len("./{helpers}"))["range"]
        assert output[15] == location(helper_uri, 0, 0, 0)
        assert "From the unsaved buffer." in output[16]["contents"]["value"]
        assert all(output[request] is None for request in (17, 21, 22)), output
        assert all("Helpers for arithmetic." in output[request]["contents"]["value"]
                   for request in (18, 19, 20))

        direct = output[1]
        assert direct["contents"]["kind"] == "markdown"
        value = direct["contents"]["value"]
        assert value.startswith("```arturo\ndouble value :integer\n       ~> :integer\n```"), value
        assert "Double the supplied integer." in value
        assert r"| `.offset` | `:integer` | Add a value \| afterward. |" in value, value
        assert "**Examples**\n\n```arturo\ndouble 5\n```" in value
        assert direct["range"] == location(main_uri, 2, 6, 6)["range"]
        assert output[2] == location(helper_uri, 3, 0, 6)
        assert value.endswith(f"[View source](<{helper_uri}#L4>)")

        transitive = output[3]["contents"]["value"]
        assert "triple value :integer" in transitive
        assert "The leading comment documents this declaration." in transitive
        assert transitive.endswith(f"[View source](<{shared.as_uri()}#L2>)")

        pinned = output[4]["contents"]["value"]
        assert "fromPackage amount :integer" in pinned
        assert "Selected from the pinned release." in pinned
        assert output[5] == location(older.as_uri(), 1, 4, 11)
        assert pinned.endswith(
            f"[View source](<{older.as_uri()}#L2>) · [View on pkgr.art](<https://fixture.pkgr.art/>)"
        )

        unsaved = output[6]["contents"]["value"]
        assert "double value :floating" in unsaved
        assert "From the unsaved buffer." in unsaved
        assert output[7] == location(helper_uri, 1, 0, 6)
        assert output[8] == direct
        assert all(output[request] is None for request in (9, 10, 11, 13)), output
        assert output[12]["contents"] == {"kind": "plaintext", "value": "double value :string"}
        assert not (workspace / "marker.txt").exists()

    print("ArtSP imported symbol hover and definition parity tests passed")


if __name__ == "__main__":
    main()
