import tree_sitter_python
from tree_sitter import Language, Parser
from dataclasses import dataclass

@dataclass
class TestClass:
    x: int
    y: int
    z: float
    @classmethod
    def change(cls, a, b, c):
        return cls(
            x = a,
            y = b,
            z = c
        )

def r_add(x: int, y: float):
    return round(x + y, 2)

def outer():
    def inner():
        return 1
    return inner

def broken(:
           pass


class TestParent:
    def __init__(self, x, y) -> None:
        self.id = x + y

class Test(TestParent):
    a: int
    b: int
    c: float
    d: bool
    def __init__(self, x, y):
        super().__init__(x, y)

    @classmethod
    def add_cls(cls):
        return cls.a + cls.b

    @staticmethod
    def add_stat(x, y):
        return x + y

    def add_obj(self, x, y):
        return x + y
