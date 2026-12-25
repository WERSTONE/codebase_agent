"""D5 测试：覆盖率统计口径（compute_stats）。"""

from src.indexing.call_graph_builder import compute_stats


def _edge(resolution: str) -> dict:
    return {
        "caller": "c",
        "callee_raw": "x",
        "file": "/repo/f.py",
        "line": 1,
        "callee": None,
        "callee_file": None,
        "resolution": resolution,
        "callee_module": None,
    }


def test_compute_stats_counts_coverage_and_reasons():
    edges = [
        _edge("same_file"),
        _edge("cross_file_import"),
        _edge("unresolved_external"),
        _edge("unresolved_attribute"),
    ]

    stats = compute_stats(edges)

    assert stats["total"] == 4
    assert stats["resolved"] == 2
    assert stats["unresolved"] == 2
    assert stats["same_file"] == 1
    assert stats["cross_file"] == 1
    assert stats["coverage"] == 0.5
    # 仓内口径 = resolved / (total - unresolved_external) = 2/3
    assert stats["internal_coverage"] == 0.6667
    assert stats["resolution_counts"] == {
        "same_file": 1,
        "cross_file_import": 1,
        "unresolved_external": 1,
        "unresolved_attribute": 1,
    }
    assert stats["unresolved_counts"] == {
        "unresolved_external": 1,
        "unresolved_attribute": 1,
    }
    assert stats["unresolved_share"] == {
        "unresolved_external": 0.25,
        "unresolved_attribute": 0.25,
    }


def test_compute_stats_handles_empty_and_all_external():
    empty = compute_stats([])
    assert empty["total"] == 0
    assert empty["coverage"] == 0.0
    assert empty["internal_coverage"] == 0.0

    all_external = compute_stats([_edge("unresolved_external")])
    assert all_external["total"] == 1
    assert all_external["resolved"] == 0
    assert all_external["coverage"] == 0.0
    # 分母归零时不能抛 ZeroDivisionError
    assert all_external["internal_coverage"] == 0.0
