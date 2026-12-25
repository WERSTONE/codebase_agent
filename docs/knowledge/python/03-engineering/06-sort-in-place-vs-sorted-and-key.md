# list.sort() 为什么返回 None？sorted / sort / key 与元组排序

> 领域/分类：`python / 03-engineering` ｜ 来源问题：2026-12-22 ｜ 难度：入门 ｜ 状态：已掌握
> 前置知识：[pytest 入门与 tmp_path](04-pytest-basics.md)（无强依赖）

## 1. 我当时的问题

- 原问题：IDE 报 `类型“tuple[None, int]”不可分配给返回类型“tuple[list[str], int]”`，检查发现写了 `return (res.sort(), skip)`；另外排序和 `key=` 用得还不熟。
- 为什么问它（项目场景）：D5 `build_index.py` 的 `collect_package_files` / `export_functions` 要保证输出 JSONL 顺序稳定，需要排序 `list[str]` 和 `list[dict]`。

## 2. 一句话结论

`list.sort()` 是**原地排序**，返回 `None`（不是排好的列表）；要拿排序后的新列表用 `sorted()`。排序依据用 `key=` 函数指定，dict 元素用 `key=lambda r: (字段1, 字段2)` 按元组比较。

## 3. 原理展开

### 3.1 两个入口

| 写法 | 行为 | 返回 | 原列表 |
|---|---|---|---|
| `lst.sort()` | 原地排序 | `None` | 被改 |
| `sorted(lst)` | 生成新列表 | 新列表 | 不变 |

`list.sort()` 返回 `None` 是刻意的 API 设计：避免使用者误以为它返回新列表、又同时修改了原列表（"两个效果"让人困惑）。它作用于 `list` 对象本身；`sorted()` 是内置函数，不只接受 list，任何可迭代对象都行（返回 list）。

**所以**：
- `return (res.sort(), skip)` → 元组第一个值是 `None`，类型是 `tuple[None, int]`，类型检查器直接报错；
- 必须分两行：先 `res.sort()`，再 `return (res, skip)`。

### 3.2 `key=` 函数怎么工作

`sort(key=func)` 对每个元素调用一次 `func(item)`，算出一个**排序键**，然后比较这些键排序；**`key` 不改元素本身**。

```python
records.sort(key=lambda r: (r["file"], r["start_line"]))
```

- 元素是 dict，dict 本身不能比大小，所以必须用 `key` 指定拿什么比；
- 键是元组 `(file, start_line)`：元组比较规则是「先比第 1 个，相等再比第 2 个，依次类推」，于是效果 = 先按文件路径排，同文件按行号排；
- 字符串默认按码点（字符编码）逐字符比较，路径字符串因此天然按「先目录、再文件名」排序。

### 3.3 常见形态

```python
[3, 1, 2].sort()                        # 原地，lst 变 [1, 2, 3]
new = sorted([3, 1, 2])                 # 新列表 [1, 2, 3]
lst.sort(reverse=True)                  # 降序
records.sort(key=lambda r: r["start_line"])            # 按单个字段
records.sort(key=lambda r: (r["file"], r["start_line"]))  # 按元组
```

## 4. 与本项目的关系

- `src/indexing/build_index.py`：`collect_package_files` 返回前 `res.sort()`（`list[str]`）；`export_functions` 返回前 `records.sort(key=lambda r: (r["file"], r["start_line"]))`（dict 列表）；
- 目的：保证 `data/functions.jsonl` / 调用边顺序稳定，复跑结果可 diff、指标可复现；
- 与 `docs/decisions.md` D5 的产物口径相关（输出顺序确定性）。

## 5. 跨领域关联

- 主知识点：本文件
- 相关：无

## 6. 自测题

1. `x = [2, 1]; y = x.sort()` 后 `x` 和 `y` 分别是什么？
2. `records.sort(key=lambda r: (r["file"], r["start_line"]))` 里 `key` 函数的返回值是什么？它改变 `records` 里的元素吗？
3. 想把 `list[dict]` 按 `start_line` 降序排，怎么写？

## 7. 常见误区 / 面试追问

- 误区：`res = res.sort()` / `return res.sort()`——拿到 `None`；
- 误区：以为 `key=` 只能返回单个值；其实元组就是「多级排序」；
- 追问：`sorted` 和 `sort` 的稳定性？Python 两者都是稳定排序（相等键保持原相对顺序），因此可以用 `key` 做多趟排序。
