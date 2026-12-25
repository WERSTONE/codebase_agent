"""D4 测试：同文件调用解析、unresolved 分类与 JSONL 输出。"""
import json

from src.indexing.call_graph_builder import build_call_edges, write_jsonl


def _make_module(tmp_path, source: str):
    repo = tmp_path / "repo"
    pkg = repo / "pkg"
    pkg.mkdir(parents=True)
    mod_file = pkg / "mod.py"
    mod_file.write_text(source, encoding="utf-8")
    return str(repo), str(mod_file)


def test_direct_call_same_file(tmp_path):
    root, mod_file = _make_module(
        tmp_path,
        """def helper():
    pass

def run():
    helper()
""",
    )

    edges = build_call_edges(root, [mod_file])

    assert edges == [
        {
            "caller": "run",
            "callee_raw": "helper",
            "file": mod_file,
            "line": 5,
            "callee": "helper",
            "callee_file": mod_file,
            "callee_module": "pkg.mod",
            "resolution": "same_file",
        }
    ]


def test_self_method_call_resolves_to_class_method(tmp_path):
    root, mod_file = _make_module(
        tmp_path,
        """class A:
    def helper(self):
        pass

    def m(self):
        self.helper()
""",
    )

    edges = build_call_edges(root, [mod_file])

    assert len(edges) == 1
    edge = edges[0]
    assert edge["caller"] == "A.m"
    assert edge["callee_raw"] == "self.helper"
    assert edge["line"] == 6
    assert edge["callee"] == "A.helper"
    assert edge["callee_file"] == mod_file
    assert edge["callee_module"] == "pkg.mod"
    assert edge["resolution"] == "same_file"


def test_nested_class_method_call_uses_longest_class_prefix(tmp_path):
    root, mod_file = _make_module(
        tmp_path,
        """class A:
    class Inner:
        def helper(self):
            pass

        def k(self):
            self.helper()
""",
    )

    edges = build_call_edges(root, [mod_file])

    assert len(edges) == 1
    edge = edges[0]
    assert edge["caller"] == "A.Inner.k"
    assert edge["callee_raw"] == "self.helper"
    assert edge["callee"] == "A.Inner.helper"
    assert edge["callee_file"] == mod_file
    assert edge["resolution"] == "same_file"


def test_classmethod_cls_call(tmp_path):
    root, mod_file = _make_module(
        tmp_path,
        """class A:
    @classmethod
    def helper(cls):
        pass

    @classmethod
    def make(cls):
        cls.helper()
""",
    )

    edges = build_call_edges(root, [mod_file])

    assert len(edges) == 1
    edge = edges[0]
    assert edge["caller"] == "A.make"
    assert edge["callee_raw"] == "cls.helper"
    assert edge["callee"] == "A.helper"
    assert edge["callee_file"] == mod_file
    assert edge["resolution"] == "same_file"


def test_explicit_class_method_call(tmp_path):
    root, mod_file = _make_module(
        tmp_path,
        """class A:
    def m(self):
        pass

    def run(self):
        A.m()
""",
    )

    edges = build_call_edges(root, [mod_file])

    assert len(edges) == 1
    edge = edges[0]
    assert edge["caller"] == "A.run"
    assert edge["callee_raw"] == "A.m"
    assert edge["callee"] == "A.m"
    assert edge["callee_file"] == mod_file
    assert edge["resolution"] == "same_file"


def test_explicit_qualified_self_call_is_not_emitted(tmp_path):
    root, mod_file = _make_module(
        tmp_path,
        """class A:
    def m(self):
        A.m()
""",
    )

    edges = build_call_edges(root, [mod_file])

    assert edges == []


def test_unresolved_reasons_are_preserved(tmp_path):
    root, mod_file = _make_module(
        tmp_path,
        """import os as mod
from .other import imported_fn

def run(obj):
    obj.method()
    mod.func()
    imported_fn()
    items[0]()
    missing()
""",
    )

    edges = build_call_edges(root, [mod_file])

    assert len(edges) == 5
    by_raw = {edge["callee_raw"]: edge for edge in edges}

    assert by_raw["obj.method"]["resolution"] == "unresolved_attribute"
    # D5：os 不在索引且顶层包不匹配 -> 外部库
    assert by_raw["mod.func"]["resolution"] == "unresolved_external"
    # D5：相对导入指向同顶层包 pkg 但模块未索引 -> 导入目标缺失
    assert by_raw["imported_fn"]["resolution"] == "unresolved_import_missing"
    assert by_raw["items[0]"]["resolution"] == "unresolved_dynamic"
    assert by_raw["missing"]["resolution"] == "unresolved_unknown"

    for edge in edges:
        assert edge["caller"] == "run"
        assert edge["file"] == mod_file
        assert edge["callee"] is None
        assert edge["callee_file"] is None
        assert edge["callee_module"] is None


def test_filtered_builtin_and_self_calls_are_not_emitted(tmp_path):
    root, mod_file = _make_module(
        tmp_path,
        """def f():
    print(1)
    f()
""",
    )

    edges = build_call_edges(root, [mod_file])

    assert edges == []


def test_write_jsonl_creates_parent_and_writes_one_json_per_line(tmp_path):
    records = [
        {"caller": "f", "callee": "g", "line": 1},
        {"caller": "g", "callee": "h", "line": 2},
    ]
    out_file = tmp_path / "nested" / "data" / "edges.jsonl"

    write_jsonl(records, str(out_file))

    assert out_file.exists()
    lines = out_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    assert [json.loads(line) for line in lines] == records
    assert not out_file.read_text(encoding="utf-8").lstrip().startswith("[")
