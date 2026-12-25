"""D5 测试：跨文件调用解析（from m import f / import m 别名）与 unresolved 分类。"""

from src.indexing.call_graph_builder import build_call_edges


def _write_pkg(tmp_path, files: dict[str, str]):
    """在 tmp_path/repo/pkg 下建一个带 __init__.py 的最小包，返回 (root, files)。"""
    repo = tmp_path / "repo"
    pkg = repo / "pkg"
    pkg.mkdir(parents=True)
    init_file = pkg / "__init__.py"
    init_file.write_text("", encoding="utf-8")
    paths = [str(init_file)]
    for name, source in files.items():
        p = pkg / name
        p.write_text(source, encoding="utf-8")
        paths.append(str(p))
    return str(repo), paths


def test_from_import_resolves_to_target_module(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "b.py": "def f():\n    pass\n",
            "a.py": "from pkg.b import f\n\ndef run():\n    f()\n",
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    edge = edges[0]
    assert edge["callee_raw"] == "f"
    assert edge["callee"] == "f"
    assert edge["resolution"] == "cross_file_import"
    assert edge["callee_module"] == "pkg.b"
    assert edge["callee_file"].endswith("pkg/b.py")
    assert edge["line"] == 4


def test_from_import_alias_resolves_to_target_module(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "b.py": "def f():\n    pass\n",
            "a.py": "from pkg.b import f as g\n\ndef run():\n    g()\n",
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    edge = edges[0]
    assert edge["callee_raw"] == "g"
    assert edge["callee"] == "f"
    assert edge["resolution"] == "cross_file_import"
    assert edge["callee_module"] == "pkg.b"


def test_module_alias_attr_resolves(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "b.py": "def f():\n    pass\n",
            "a.py": "import pkg.b as b\n\ndef run():\n    b.f()\n",
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    edge = edges[0]
    assert edge["callee_raw"] == "b.f"
    assert edge["callee"] == "f"
    assert edge["resolution"] == "cross_file_module_attr"
    assert edge["callee_module"] == "pkg.b"
    assert edge["callee_file"].endswith("pkg/b.py")


def test_import_dotted_module_then_three_segments_is_chain(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "b.py": "def f():\n    pass\n",
            "a.py": "import pkg.b\n\ndef run():\n    pkg.b.f()\n",
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    edge = edges[0]
    assert edge["callee_raw"] == "pkg.b.f"
    assert edge["callee"] is None
    assert edge["callee_file"] is None
    assert edge["callee_module"] is None
    assert edge["resolution"] == "unresolved_chain"


def test_relative_import_resolves(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "b.py": "def f():\n    pass\n",
            "a.py": "from .b import f\n\ndef run():\n    f()\n",
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    edge = edges[0]
    assert edge["resolution"] == "cross_file_import"
    assert edge["callee"] == "f"
    assert edge["callee_module"] == "pkg.b"


def test_external_module_calls_are_unresolved_external(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "a.py": (
                "import os\n"
                "from click import echo\n"
                "\n"
                "def run():\n"
                "    os.getcwd()\n"
                "    echo()\n"
            ),
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 2
    for edge in edges:
        assert edge["resolution"] == "unresolved_external"
        assert edge["callee"] is None
        assert edge["callee_file"] is None
        assert edge["callee_module"] is None


def test_imported_class_instantiation_is_unresolved_not_function(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "b.py": "class B:\n    pass\n",
            "a.py": "from pkg.b import B\n\ndef run():\n    B()\n",
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    edge = edges[0]
    assert edge["callee_raw"] == "B"
    assert edge["resolution"] == "unresolved_not_function"
    assert edge["callee"] is None


def test_imported_missing_symbol_is_unresolved_import_missing(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "b.py": "def f():\n    pass\n",
            "a.py": "from pkg.b import missing_fn\n\ndef run():\n    missing_fn()\n",
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    assert edges[0]["resolution"] == "unresolved_import_missing"


def test_missing_module_in_same_top_package_is_import_missing(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "a.py": "from pkg.zzz import f\n\ndef run():\n    f()\n",
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    assert edges[0]["resolution"] == "unresolved_import_missing"


def test_same_file_definition_wins_over_import(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "b.py": "def helper():\n    pass\n",
            "a.py": (
                "from pkg.b import helper\n"
                "\n"
                "def helper():\n"
                "    pass\n"
                "\n"
                "def run():\n"
                "    helper()\n"
            ),
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 1
    edge = edges[0]
    assert edge["resolution"] == "same_file"
    assert edge["callee"] == "helper"
    assert edge["callee_module"] == "pkg.a"
    assert edge["callee_file"].endswith("pkg/a.py")


def test_same_short_name_from_two_modules_keeps_both_with_callee_module(tmp_path):
    root, files = _write_pkg(
        tmp_path,
        {
            "a.py": "def helper():\n    pass\n",
            "b.py": "def helper():\n    pass\n",
            "c.py": (
                "from pkg.a import helper as ha\n"
                "from pkg.b import helper as hb\n"
                "\n"
                "def run():\n"
                "    ha()\n"
                "    hb()\n"
            ),
        },
    )

    edges = [e for e in build_call_edges(root, files) if e["caller"] == "run"]

    assert len(edges) == 2
    assert {e["callee_module"] for e in edges} == {"pkg.a", "pkg.b"}
    assert all(e["callee"] == "helper" for e in edges)
    assert all(e["resolution"] == "cross_file_import" for e in edges)
