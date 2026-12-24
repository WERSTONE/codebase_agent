"""D4 测试：调用点提取、作用域归属、内置函数与自调用过滤。"""
from src.indexing.ast_parser import extract_calls


SRC_NORMAL_CALL = '''def f():
    g()
'''

SRC_METHOD_CALL = '''def f():
    self.a()
    mod.b()
'''

SRC_INNER_CALL = '''def f():
    outer(inner())
'''

SRC_INNER_FUNC = '''def outer():
    def inner():
        foo()
    foo()
'''

SRC_DECORATOR_DEFAULT = '''@deco(factory())
def f(x=make()):
    body()
'''

SRC_SELF_BUILDIN = '''def f():
    print(1)
    f()
'''

SRC_CLASS_METHOD = '''class A:
    def m(self):
        self.m()
        self.other()
'''

def _parse(source: str, file_path: str = "sample.py"):
    return extract_calls(source=source.encode('utf-8'), file_path=file_path)

def test_normal_call():
    res = _parse(SRC_NORMAL_CALL)
    assert len(res) == 1
    callsite = res[0]
    assert callsite.caller == "f"
    assert callsite.callee_raw == "g"
    assert callsite.file_path == "sample.py"
    assert callsite.line == 2

def test_method_call():
    res = _parse(SRC_METHOD_CALL)
    assert len(res) == 2
    assert res[0].caller == "f"
    assert res[0].callee_raw == "self.a"
    assert res[0].line == 2
    assert res[1].caller == "f"
    assert res[1].callee_raw == "mod.b"
    assert res[1].line == 3

def test_inner_call():
    res = _parse(SRC_INNER_CALL)
    assert len(res) == 2
    assert res[0].caller == "f"
    assert res[0].callee_raw == "outer"
    assert res[0].line == 2
    assert res[1].caller == "f"
    assert res[1].callee_raw == "inner"
    assert res[1].line == 2

def test_inner_func():
    res = _parse(SRC_INNER_FUNC)
    assert len(res) == 2
    assert res[0].caller == "outer.inner"
    assert res[0].callee_raw == "foo"
    assert res[0].line == 3
    assert res[1].caller == "outer"
    assert res[1].callee_raw == "foo"
    assert res[1].line == 4

def test_decorator_default():
    res = _parse(SRC_DECORATOR_DEFAULT)
    assert len(res) == 1
    callsite = res[0]
    assert callsite.caller == "f"
    assert callsite.callee_raw == "body"
    assert callsite.line == 3

def test_self_builtin():
    res = _parse(SRC_SELF_BUILDIN)
    assert len(res) == 0

def test_class_method():
    res = _parse(SRC_CLASS_METHOD)
    assert len(res) == 1
    callsite = res[0]
    assert callsite.caller == "A.m"
    assert callsite.callee_raw == "self.other"
    assert callsite.line == 4

SRC_OUTSIDE_FUNCTION = '''make()
class A:
    value = make()
    def m(self):
        pass
'''

def test_outside_function_skipped():
    res = _parse(SRC_OUTSIDE_FUNCTION)
    assert res == []