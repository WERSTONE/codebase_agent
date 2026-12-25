"""M1 查询入口：读调用边 JSONL，按函数名查调用者（callers）与被调用者（callees）。"""

import argparse
import json


def load_edges(path: str) -> list[dict]:
    """读取 JSONL 调用边记录。

    Args:
        path: JSONL 文件路径，每行一条调用边记录。

    Returns:
        调用边记录列表（空行忽略）。
    """
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def find_callers(edges: list[dict], name: str) -> list[dict]:
    """按目标函数名查调用者（callee == name）。

    Args:
        edges: 调用边记录列表。
        name: 被调用函数的 qualified_name（合法为模块内名，可带类前缀）。

    Returns:
        所有指向该函数的调用边记录。
    """
    return [e for e in edges if e["callee"] == name]


def find_callees(edges: list[dict], name: str) -> list[dict]:
    """按调用者函数名查被调用者（caller == name）。

    Args:
        edges: 调用边记录列表。
        name: 调用者函数的 qualified_name。

    Returns:
        该函数发出的全部调用边记录（含未解析记录，callee 可能为 None）。
    """
    return [e for e in edges if e["caller"] == name]


def main() -> None:
    """解析命令行参数，输出按函数名查询到的调用边。"""
    parser = argparse.ArgumentParser(description="M1 查询：按函数名查 callers/callees")
    parser.add_argument("-e", "--edges", required=True)
    parser.add_argument("-f", "--function", required=True)
    parser.add_argument("-d", "--direction", choices=["callers", "callees"], default="callers")
    args = parser.parse_args()
    func = args.function
    edges = load_edges(args.edges)
    if args.direction == "callers":
        res = find_callers(edges, func)
    else:
        res = find_callees(edges, func)
    if not res:
        print("no matches")
        return
    for e in res:
        callee = e["callee"] if e["callee"] is not None else "?"
        print(
            f"{e['file']}:{e['line']}  {e['caller']} -> "
            f"{e['callee_raw']} => {callee} ({e['resolution']})"
        )


if __name__ == "__main__":
    main()
