"""D3 测试：tree-sitter 解析函数元信息（普通/嵌套/类方法/语法错误容忍）。"""
from src.indexing.ast_parser import parse_file
SRC_PLAIN = '''def add(a, b=1):
    """sum"""
    return a + b
'''

SRC_O_I = '''def outer():
    def inner():
        pass
    return inner
'''

SRC_CLS_METHOD = '''class A:
    @staticmethod
    def m(x):
        return x

'''

SRC_ERR = '''def good():
    pass
def broken(:
    pass
'''

def _parse(source: str, file_path: str = "sample.py"):
    return parse_file(file_path, source.encode("utf-8"))


def test_plain_function():
    result = _parse(SRC_PLAIN)
    assert len(result) == 1
    fn = result[0]
    assert fn.name == "add"
    assert fn.qualified_name == "add"
    assert fn.file_path == "sample.py"
    assert fn.start_line == 1
    assert fn.end_line == 3
    assert fn.parameters == "(a, b=1)"
    assert fn.docstring == "sum"

def test_inner_function():
    result = _parse(SRC_O_I)
    assert len(result) == 2
    fn1 = result[0]
    fn2 = result[1]
    assert fn1.qualified_name == "outer"
    assert fn2.qualified_name == "outer.inner"
    assert fn1.start_line == 1
    assert fn1.end_line == 4
    assert fn2.start_line == 2
    assert fn2.end_line == 3
    assert fn1.parameters == "()"
    assert fn2.parameters == "()"

def test_class_function():
    result = _parse(SRC_CLS_METHOD)
    assert len(result) == 1
    fn = result[0]
    assert fn.qualified_name == "A.m"
    assert fn.name == "m"
    assert fn.start_line == 3
    assert fn.end_line == 4
    assert fn.parameters == "(x)"

def test_error_function():
    result = _parse(SRC_ERR)
    assert any(f.name == "good" for f in result)