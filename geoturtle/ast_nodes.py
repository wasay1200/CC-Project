"""AST node definitions for GeoTurtle.

Each node carries the source ``line`` / ``col`` of its first token so that
later phases can produce diagnostics with precise location information.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, List


@dataclass
class Number:
    value: float
    line: int = 0
    col: int = 0


@dataclass
class String:
    value: str
    line: int = 0
    col: int = 0


@dataclass
class Bool:
    value: bool
    line: int = 0
    col: int = 0


@dataclass
class Var:
    name: str
    line: int = 0
    col: int = 0


@dataclass
class BinOp:
    op: str
    left: Any
    right: Any
    line: int = 0
    col: int = 0


@dataclass
class UnaryOp:
    op: str
    operand: Any
    line: int = 0
    col: int = 0


@dataclass
class Assign:
    name: str
    value: Any
    line: int = 0
    col: int = 0


@dataclass
class Command:
    name: str
    args: List[Any] = field(default_factory=list)
    line: int = 0
    col: int = 0


@dataclass
class Repeat:
    count: Any = None
    body: List[Any] = field(default_factory=list)
    line: int = 0
    col: int = 0


@dataclass
class If:
    cond: Any = None
    then_branch: List[Any] = field(default_factory=list)
    else_branch: List[Any] = field(default_factory=list)
    line: int = 0
    col: int = 0


@dataclass
class ProcDef:
    name: str = ""
    params: List[str] = field(default_factory=list)
    body: List[Any] = field(default_factory=list)
    line: int = 0
    col: int = 0


@dataclass
class ProcCall:
    name: str = ""
    args: List[Any] = field(default_factory=list)
    line: int = 0
    col: int = 0


@dataclass
class Return:
    value: Any = None
    line: int = 0
    col: int = 0


@dataclass
class Program:
    statements: List[Any] = field(default_factory=list)
    line: int = 0
    col: int = 0
