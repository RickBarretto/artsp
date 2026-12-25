import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import exchange, opened
from packages import package
from stdio import change, completion_items


def completion(request, uri, line, column):
    return {
        "id": request, "method": "textDocument/completion",
        "params": {"textDocument": {"uri": uri}, "position": {"line": line, "character": column}},
    }


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-imported-completion.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        workspace.mkdir()
        home = base / "home"
        cache = home / ".arturo" / "packages" / "cache"
        main_uri = (workspace / "main.art").as_uri()
        helper = workspace / "helpers.art"
        helper_uri = helper.as_uri()
        helper_source = (
            "import ./{shared}!\n"
            "doubleValue: function [value :integer][value * 2]\n"
            "helperValue: 2\n"
            "documentedValue: function [x][\n"
            "    ;; returns: :string :null\n"
            "    lookup x\n"
            "]\n"
            "doubleUnknown: function [x][x * 2]\n"
            "mixedValue: function [x :integer][x * 1.5]\n"
            "unionValue: function [x :integer :floating][x * 3]\n"
            "overrideValue: function [x :integer][\n"
            "    ;; returns: :floating\n"
            "    x * 2\n"
            "]\n"
        )
        helper.write_text(helper_source, encoding="utf-8")
        (workspace / "shared.art").write_text(
            "import ./{helpers}!\n"
            "doubleValue: function [deep :string][deep]\n"
            "tripleValue: $.memoize [n :integer][n * 3]\n",
            encoding="utf-8",
        )
        (workspace / "duplicate.art").write_text("doubleValue: function [x][x]\n", encoding="utf-8")
        (workspace / "unimported.art").write_text("unimportedValue: 2\n", encoding="utf-8")
        outside = base / "outside.art"
        outside.write_text("outsideValue: 1\n", encoding="utf-8")
        (workspace / "link.art").symlink_to(outside)

        package(
            cache, "fixture", "1.0.0",
            'export module [\n'
            '    packageValue: method.public [amount :integer][amount]\n'
            '    packagePrivate: method [][0]\n'
            ']!\n'
            'doubleValue: function [packageArgument][packageArgument]\n',
        )
        package(cache, "fixture", "2.0.0", "packageValue: function [text :string][text]\npackageLatest: 2\n")
        package(cache, "secondpkg", "1.0.0", "packageValue: function [x][x]\n")
        source = (
            "import ./{helpers}!\n"
            "import.version:1.0.0 {fixture}!\n"
            "dou\n"
            "tri\n"
            "package\n"
        )
        results = exchange(
            workspace,
            [
                opened(main_uri, source),
                completion(1, main_uri, 2, 3),
                completion(2, main_uri, 3, 3),
                completion(3, main_uri, 4, 7),
                completion(4, main_uri, 5, 0),
                opened(helper_uri, helper_source),
                change(helper_uri, 2, {"text": "doubleUnsaved: function [value :floating][value]\n"}),
                completion(5, main_uri, 2, 3),
                {"method": "textDocument/didClose", "params": {"textDocument": {"uri": helper_uri}}},
                completion(6, main_uri, 2, 3),
                opened(main_uri, "dou\nimport ./{helpers}!", 2),
                completion(7, main_uri, 0, 3),
                opened(main_uri, 'import ./{helpers}!\n"doubleVa', 3),
                completion(8, main_uri, 1, 9),
                opened(main_uri, 'import ./{helpers}!\n; doubleVa', 4),
                completion(9, main_uri, 1, 10),
                opened(main_uri, "import ./{helpers}!\nimport ./{duplicate}!\nimport {fixture}!\ndoubleV", 5),
                completion(10, main_uri, 3, 7),
                opened(main_uri, "import ./{../outside.art}!\nimport ./{link.art}!\noutsideV", 6),
                completion(11, main_uri, 2, 8),
                opened(main_uri, "import ./{helpers}!\ndoubleValue: function [local :string][local]\ndou", 7),
                completion(12, main_uri, 2, 3),
                opened(main_uri, "import {fixture}!\nimport {secondpkg}!\npackageV", 8),
                completion(13, main_uri, 2, 8),
                opened(main_uri, "import {fixture}!\npackage", 9),
                completion(14, main_uri, 1, 7),
                opened(main_uri, "import ./{helpers}!\nwrapper: function [doubleValue][dou]", 10),
                completion(15, main_uri, 1, len("wrapper: function [doubleValue][dou")),
            ],
            env={**os.environ, "HOME": str(home)}, rootUri=workspace.as_uri(),
        )

        def items(request):
            return {item["label"]: item for item in completion_items(results[request])}

        direct = items(1)["doubleValue"]
        assert direct["kind"] == 3
        assert direct["detail"] == "doubleValue value :integer ~> :integer — helpers.art", direct
        assert items(2)["tripleValue"]["detail"] == "tripleValue n :integer ~> :integer — shared.art"
        assert items(3)["packageValue"]["kind"] == 2
        assert items(3)["packageValue"]["detail"] == "packageValue amount :integer ~> :integer — main.art (1.0.0)"
        assert not {"packagePrivate", "packageLatest", "unimportedValue"} & items(4).keys()
        assert {"doubleValue", "tripleValue", "packageValue"} <= items(4).keys()
        assert items(4)["documentedValue"]["detail"] == "documentedValue x ~> :string :null — helpers.art"
        assert items(4)["doubleUnknown"]["detail"] == "doubleUnknown x — helpers.art"
        assert items(4)["mixedValue"]["detail"] == "mixedValue x :integer ~> :floating — helpers.art"
        assert items(4)["unionValue"]["detail"] == "unionValue x :integer :floating — helpers.art"
        assert items(4)["overrideValue"]["detail"] == "overrideValue x :integer ~> :floating — helpers.art"
        assert items(5)["doubleUnsaved"]["detail"] == "doubleUnsaved value :floating ~> :floating — helpers.art"
        assert items(5)["doubleValue"]["detail"] == "doubleValue packageArgument — main.art (1.0.0)"
        assert items(6)["doubleValue"] == direct
        assert all("doubleValue" not in items(request) for request in (7, 8, 9, 10))
        assert "outsideValue" not in items(11)
        assert items(12)["doubleValue"]["detail"] == "doubleValue local :string"
        assert "packageValue" not in items(13)
        assert items(14)["packageValue"]["detail"] == "packageValue text :string ~> :string — main.art (2.0.0)"
        assert "packageLatest" in items(14)
        assert "doubleValue" not in items(15)

        nested = workspace / "nested"
        nested.mkdir()
        nested_uri = (nested / "main.art").as_uri()
        labeled = exchange(
            workspace,
            [
                opened(main_uri, source),
                completion(1, main_uri, 2, 3),
                completion(2, main_uri, 4, 7),
                completion(6, main_uri, 5, 0),
                opened(main_uri, 'localValue: function [value :string][value]\nlocalText: "value"\nloc', 2),
                completion(3, main_uri, 2, 3),
                opened(main_uri, "transl", 3),
                completion(4, main_uri, 0, 6),
                opened(nested_uri, 'import "../helpers"!\ndou'),
                completion(5, nested_uri, 1, 3),
            ],
            env={**os.environ, "HOME": str(home)}, rootUri=workspace.as_uri(),
            capabilities={"textDocument": {"completion": {"completionItem": {"labelDetailsSupport": True}}}},
        )
        assert labeled[0]["capabilities"]["completionProvider"]["completionItem"]["labelDetailsSupport"]
        expected_labels = [
            (1, "doubleValue", " :function", "(./helpers)"),
            (2, "packageValue", " :method", "(fixture)"),
            (3, "localValue", " :function", "(./main)"),
            (3, "localText", " :string", "(./main)"),
            (4, "translate", " :function", "(Strings)"),
            (5, "doubleValue", " :function", "(../helpers)"),
            (6, "helperValue", " :integer", "(./helpers)"),
        ]
        for request, name, symbol_type, module in expected_labels:
            item = next(item for item in completion_items(labeled[request]) if item["label"] == name)
            assert item["labelDetails"]["description"] == module, item
            assert item["labelDetails"]["detail"] == symbol_type, item
            assert item.get("insertText", item["label"]) == name, item
        structured_double = next(item for item in completion_items(labeled[1]) if item["label"] == "doubleValue")
        assert structured_double["detail"] == "doubleValue value :integer ~> :integer — helpers.art"
        assert "labelDetails" not in direct

    print("ArtSP imported completion visibility, precedence, and filesystem boundary tests passed")


if __name__ == "__main__":
    main()
