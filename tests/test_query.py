"""D5 测试：M1 查询辅助（load_edges / find_callers / find_callees）。"""

import json

from src.indexing.query import find_callees, find_callers, load_edges


def _sample_edges() -> list[dict]:
    return [
        {
            "caller": "run",
            "callee_raw": "helper",
            "file": "/repo/a.py",
            "line": 5,
            "callee": "helper",
            "callee_file": "/repo/a.py",
            "resolution": "same_file",
            "callee_module": "pkg.a",
        },
        {
            "caller": "main",
            "callee_raw": "helper",
            "file": "/repo/b.py",
            "line": 9,
            "callee": "helper",
            "callee_file": "/repo/a.py",
            "resolution": "cross_file_import",
            "callee_module": "pkg.a",
        },
        {
            "caller": "run",
            "callee_raw": "os.getcwd",
            "file": "/repo/a.py",
            "line": 7,
            "callee": None,
            "callee_file": None,
            "resolution": "unresolved_external",
            "callee_module": None,
        },
    ]


def test_load_edges_roundtrip(tmp_path):
    path = tmp_path / "edges.jsonl"
    edges = _sample_edges()
    with path.open("w", encoding="utf-8") as f:
        for edge in edges:
            f.write(json.dumps(edge) + "\n")

    loaded = load_edges(str(path))

    assert loaded == edges


def test_find_callers_and_callees():
    edges = _sample_edges()

    callers = find_callers(edges, "helper")
    assert [e["caller"] for e in callers] == ["run", "main"]

    callees = find_callees(edges, "run")
    assert [e["callee_raw"] for e in callees] == ["helper", "os.getcwd"]

    assert find_callers(edges, "no_such_function") == []
    assert find_callees(edges, "main") == [
        e for e in edges if e["caller"] == "main"
    ]


def test_query_does_not_require_callee_resolved_for_callees():
    edges = _sample_edges()

    # 未解析的调用点也算 caller 的出边（保留原始调用信息）
    unresolved_callees = find_callees(edges, "run")
    assert any(e["resolution"] == "unresolved_external" for e in unresolved_callees)
