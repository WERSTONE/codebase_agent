"""D4 测试：模块名推导、import 别名表与名称索引构建。"""
from src.indexing.name_index import (
    ImportBinding,
    build_name_index,
    module_name_from_path,
    parse_imports,
)


def _imports(
    source: str,
    module_name: str = "flask.app",
    is_package: bool = False,
) -> dict[str, ImportBinding]:
    return parse_imports(source.encode("utf-8"), module_name, is_package)


def test_module_name_from_path(tmp_path):
    root = str(tmp_path)

    assert module_name_from_path(
        str(tmp_path / "flask" / "app.py"), root
    ) == "flask.app"

    assert module_name_from_path(
        str(tmp_path / "flask" / "__init__.py"), root
    ) == "flask"

    assert module_name_from_path(
        str(tmp_path / "flask" / "json" / "__init__.py"), root
    ) == "flask.json"


def test_import_plain_and_alias():
    res = _imports(
        """
import os
import sys as system
import collections.abc as cabc
"""
    )

    assert res["os"] == ImportBinding("os", "os", None)
    assert res["system"] == ImportBinding("system", "sys", None)
    assert res["cabc"] == ImportBinding("cabc", "collections.abc", None)


def test_import_dotted_name_binding():
    res = _imports(
        """
import a.b
import a.b as ab
"""
    )

    # import a.b 只绑定顶层 a，不是 a.b
    assert res["a"] == ImportBinding("a", "a", None)
    assert res["ab"] == ImportBinding("ab", "a.b", None)


def test_import_multiple_names():
    res = _imports(
        """
import os, sys as system
from datetime import timedelta, date as d
"""
    )

    assert set(res) == {"os", "system", "timedelta", "d"}
    assert res["timedelta"] == ImportBinding("timedelta", "datetime", "timedelta")
    assert res["d"] == ImportBinding("d", "datetime", "date")


def test_relative_imports():
    res = _imports(
        """
from .globals import g
from . import cli, typing as ft
"""
    )

    assert res["g"] == ImportBinding("g", "flask.globals", "g")
    assert res["cli"] == ImportBinding("cli", "flask", "cli")
    assert res["ft"] == ImportBinding("ft", "flask", "typing")


def test_relative_import_inside_package():
    res = _imports(
        "from .provider import JSONProvider",
        module_name="flask.json",
        is_package=True,
    )

    assert res["JSONProvider"] == ImportBinding(
        "JSONProvider", "flask.json.provider", "JSONProvider"
    )


def test_relative_import_parent_package():
    res = _imports(
        "from ..common import helper",
        module_name="pkg.sub.mod",
        is_package=False,
    )

    assert res["helper"] == ImportBinding("helper", "pkg.common", "helper")


def test_unsupported_imports_skipped():
    res = _imports(
        """
from x import *
from __future__ import annotations
"""
    )

    assert res == {}


def test_build_name_index(tmp_path):
    repo = tmp_path / "repo"
    pkg = repo / "pkg"
    pkg.mkdir(parents=True)

    init_file = pkg / "__init__.py"
    mod_file = pkg / "mod.py"

    init_file.write_text(
        """
from .mod import foo as foo_alias

class PkgClass:
    def pkg_method(self):
        pass
""",
        encoding="utf-8",
    )
    mod_file.write_text(
        """
def foo():
    pass

class A:
    def m(self):
        pass

    class Inner:
        def k(self):
            pass

def outer():
    def inner():
        pass
    return inner
""",
        encoding="utf-8",
    )

    index = build_name_index(str(repo), [str(init_file), str(mod_file)])

    assert set(index.modules) == {"pkg", "pkg.mod"}

    pkg_entry = index.modules["pkg"]
    assert pkg_entry.file_path == str(init_file)
    assert set(pkg_entry.functions) == {"PkgClass.pkg_method"}
    assert set(pkg_entry.classes) == {"PkgClass"}
    assert pkg_entry.imports["foo_alias"] == ImportBinding(
        "foo_alias", "pkg.mod", "foo"
    )

    mod_entry = index.modules["pkg.mod"]
    assert mod_entry.file_path == str(mod_file)
    assert set(mod_entry.functions) == {"foo", "A.m", "A.Inner.k", "outer", "outer.inner"}
    assert set(mod_entry.classes) == {"A", "A.Inner"}
