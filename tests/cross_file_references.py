import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from local_imports import exchange, location, opened
from packages import package
from stdio import change


def references(request_id, uri, line, column, include=True):
    return {"id": request_id, "method": "textDocument/references", "params": {
        "textDocument": {"uri": uri}, "position": {"line": line, "character": column},
        "context": {"includeDeclaration": include},
    }}


def main():
    with tempfile.TemporaryDirectory(prefix="artsp-references.") as directory:
        base = Path(directory)
        workspace = base / "workspace"
        workspace.mkdir()
        home = base / "home"
        cache = home / ".arturo" / "packages" / "cache"
        helper = workspace / "helpers.art"
        helper.write_text("doubleValue: function [x][x * 2]\nprint doubleValue 1", encoding="utf-8")
        (workspace / "bridge.art").write_text("import ./{helpers}!", encoding="utf-8")
        source = "import ./{bridge}!\nprint doubleValue 5"
        main = workspace / "main.art"
        main.write_text(source, encoding="utf-8")
        caller = workspace / "caller.art"
        caller_source = (
            "print doubleValue 0\n"
            "import ./{helpers}!\n"
            'print "🌍" doubleValue 2\n'
            'print "doubleValue"\n'
            "wrapper: function [doubleValue][print doubleValue]\n"
            "doubleValue: function [x][x]\n"
            "print doubleValue 3"
        )
        caller.write_text(caller_source, encoding="utf-8")
        duplicate = workspace / "duplicate.art"
        duplicate.write_text("doubleValue: function [x][x]", encoding="utf-8")
        (workspace / "ambiguous.art").write_text(
            "import ./{helpers}!\nimport ./{duplicate}!\nprint doubleValue 1", encoding="utf-8",
        )
        older = package(
            cache, "fixture", "1.0.0",
            "plainValue: 1\nexport module [\n    exported: method.public [x][x]\n]!",
        )
        package(cache, "fixture", "2.0.0", "exported: function [x][x]")
        pinned = workspace / "pinned.art"
        pinned_source = 'import.version:1.0.0 {fixture}!\nprint exported 1'
        pinned.write_text(pinned_source, encoding="utf-8")
        other = workspace / "other.art"
        other.write_text('import {fixture}!\nprint exported 2', encoding="utf-8")
        (base / "outside.art").write_text(
            "import ./{workspace/helpers}!\nprint doubleValue 2", encoding="utf-8",
        )
        (workspace / "outside-link.art").symlink_to(base / "outside.art")
        results = exchange(workspace, [
            opened(main.as_uri(), source),
            references(1, main.as_uri(), 1, 8),
            references(2, main.as_uri(), 1, 8, False),
            opened(helper.as_uri(), helper.read_text(encoding="utf-8")),
            references(3, helper.as_uri(), 0, 3),
            opened(caller.as_uri(), caller_source),
            change(caller.as_uri(), 2, {"text": "import ./{helpers}!\n\n\nprint doubleValue 9"}),
            references(4, main.as_uri(), 1, 8),
            opened(pinned.as_uri(), pinned_source),
            references(5, pinned.as_uri(), 1, 8),
            opened(older.as_uri(), older.read_text(encoding="utf-8")),
            references(6, older.as_uri(), 2, 6),
        ], env={**os.environ, "HOME": str(home)}, rootUri=workspace.as_uri())

        declaration = location(helper.as_uri(), 0, 0, 11)
        own_use = location(helper.as_uri(), 1, 6, 11)
        main_use = location(main.as_uri(), 1, 6, 11)
        disk_use = location(caller.as_uri(), 2, 11, 11)
        assert len(results[1]) == 4 and all(item in results[1] for item in (declaration, own_use, main_use, disk_use)), results
        assert results[2] == [item for item in results[1] if item != declaration]
        assert results[3] == results[1]
        assert len(results[4]) == 4 and location(caller.as_uri(), 3, 6, 11) in results[4], results[4]
        assert disk_use not in results[4]
        package_declaration = location(older.as_uri(), 2, 4, 8)
        package_use = location(pinned.as_uri(), 1, 6, 8)
        assert results[5] == [package_declaration, package_use], results[5]
        assert results[6] == results[5]
    print("ArtSP cross-file references tests passed")


if __name__ == "__main__":
    main()
