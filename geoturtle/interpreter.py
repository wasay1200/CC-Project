"""Tree-walking interpreter for GeoTurtle.

The interpreter executes a validated :class:`~geoturtle.ast_nodes.Program`
directly, driving Python's built-in :mod:`turtle` module for rendering.
A `headless` mode is also available where every command is recorded to
an in-memory trace (useful for tests or environments without a display).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from . import ast_nodes as ast
from .errors import GeoRuntimeError


@dataclass
class Procedure:
    params: List[str]
    body: List[Any]
    closure: "Environment"


class _Return(Exception):
    def __init__(self, value: Any) -> None:
        self.value = value


class Environment:
    def __init__(self, parent: "Environment | None" = None) -> None:
        self.vars: Dict[str, Any] = {}
        self.parent = parent

    def define(self, name: str, value: Any) -> None:
        self.vars[name] = value

    def get(self, name: str) -> Any:
        if name in self.vars:
            return self.vars[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise KeyError(name)

    def assign(self, name: str, value: Any) -> None:
        env: "Environment | None" = self
        while env is not None:
            if name in env.vars:
                env.vars[name] = value
                return
            env = env.parent
        self.vars[name] = value

    def has(self, name: str) -> bool:
        if name in self.vars:
            return True
        return self.parent.has(name) if self.parent else False


class Interpreter:
    def __init__(
        self,
        use_turtle: bool = True,
        source_lines: Optional[List[str]] = None,
    ) -> None:
        self.env = Environment()
        self.procs: Dict[str, Procedure] = {}
        self.source_lines = source_lines or []
        self.use_turtle = use_turtle
        self.turtle = None
        self.screen = None
        self.trace: List[str] = []
        if use_turtle:
            self._setup_turtle()

    # ----- turtle plumbing -----------------------------------------
    def _setup_turtle(self) -> None:
        import turtle as _turtle  # imported lazily for headless tests

        self.turtle = _turtle.Turtle()
        self.screen = _turtle.Screen()
        self.screen.title("GeoTurtle")
        self.turtle.speed(3)

    def finish(self, block: bool = True) -> None:
        """Hand control over to the turtle main loop (for file mode)."""
        if not self.use_turtle or self.screen is None:
            return
        if block:
            try:
                self.screen.mainloop()
            except Exception:
                pass

    def update_screen(self) -> None:
        """Refresh the canvas (used between REPL inputs)."""
        if self.use_turtle and self.screen is not None:
            try:
                self.screen.update()
            except Exception:
                pass

    # ----- helpers --------------------------------------------------
    def _error(self, message: str, node) -> None:
        line = getattr(node, "line", 0)
        col = getattr(node, "col", 0)
        src = (
            self.source_lines[line - 1]
            if 0 <= line - 1 < len(self.source_lines)
            else ""
        )
        raise GeoRuntimeError(message, line, col, src)

    # ----- entry ---------------------------------------------------
    def run(self, program: ast.Program) -> None:
        # First pass: register procedure definitions so they can be
        # called before they are textually defined.
        for stmt in program.statements:
            if isinstance(stmt, ast.ProcDef):
                self.procs[stmt.name] = Procedure(
                    list(stmt.params), list(stmt.body), self.env
                )
        for stmt in program.statements:
            if isinstance(stmt, ast.ProcDef):
                continue
            self.execute(stmt)

    def execute(self, node) -> Any:
        method = getattr(self, f"_x_{node.__class__.__name__}", None)
        if method is None:
            self._error(f"cannot execute node {type(node).__name__}", node)
        return method(node)

    def evaluate(self, node) -> Any:
        return self.execute(node)

    # ----- expressions ---------------------------------------------
    def _x_Number(self, n) -> Any: return n.value
    def _x_String(self, n) -> Any: return n.value
    def _x_Bool(self, n) -> Any: return n.value

    def _x_Var(self, n) -> Any:
        if not self.env.has(n.name):
            self._error(f"undefined variable {n.name!r}", n)
        return self.env.get(n.name)

    def _x_BinOp(self, n) -> Any:
        if n.op == "and":
            return bool(self.evaluate(n.left) and self.evaluate(n.right))
        if n.op == "or":
            return bool(self.evaluate(n.left) or self.evaluate(n.right))
        l = self.evaluate(n.left)
        r = self.evaluate(n.right)
        try:
            if n.op == "+":  return l + r
            if n.op == "-":  return l - r
            if n.op == "*":  return l * r
            if n.op == "/":
                if r == 0:
                    self._error("division by zero", n)
                return l / r
            if n.op == "%":
                if r == 0:
                    self._error("modulo by zero", n)
                return l % r
            if n.op == "==": return l == r
            if n.op == "!=": return l != r
            if n.op == "<":  return l < r
            if n.op == ">":  return l > r
            if n.op == "<=": return l <= r
            if n.op == ">=": return l >= r
        except TypeError as exc:
            self._error(f"type error in {n.op!r}: {exc}", n)
        self._error(f"unknown operator {n.op!r}", n)

    def _x_UnaryOp(self, n) -> Any:
        v = self.evaluate(n.operand)
        if n.op == "-":   return -v
        if n.op == "not": return not v
        self._error(f"unknown unary operator {n.op!r}", n)

    # ----- statements ----------------------------------------------
    def _x_Assign(self, n) -> None:
        value = self.evaluate(n.value)
        self.env.assign(n.name, value)

    def _x_Command(self, n) -> None:
        args = [self.evaluate(a) for a in n.args]
        self._dispatch_command(n.name, args, n)

    def _dispatch_command(self, name: str, args: List[Any], node) -> None:
        self.trace.append(f"{name} {' '.join(repr(a) for a in args)}".strip())
        if not self.use_turtle:
            return
        t = self.turtle
        screen = self.screen
        try:
            if   name == "forward":  t.forward(self._num(args[0], node))
            elif name == "backward": t.backward(self._num(args[0], node))
            elif name == "left":     t.left(self._num(args[0], node))
            elif name == "right":    t.right(self._num(args[0], node))
            elif name == "penup":    t.penup()
            elif name == "pendown":  t.pendown()
            elif name == "color":    t.color(self._str(args[0], node, "color"))
            elif name == "width":    t.width(self._num(args[0], node))
            elif name == "goto":
                t.goto(self._num(args[0], node), self._num(args[1], node))
            elif name == "home":     t.home()
            elif name == "clear":    t.clear()
            elif name == "bgcolor":  screen.bgcolor(self._str(args[0], node, "bgcolor"))
            elif name == "hide":     t.hideturtle()
            elif name == "show":     t.showturtle()
            elif name == "speed":    t.speed(self._num(args[0], node))
            else:                    self._error(f"unknown command {name!r}", node)
        except GeoRuntimeError:
            raise
        except Exception as exc:
            self._error(f"command {name!r} failed: {exc}", node)

    def _num(self, v, node) -> float:
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            self._error(
                f"expected a number, got {type(v).__name__} ({v!r})", node
            )
        return v

    def _str(self, v, node, what: str) -> str:
        if not isinstance(v, str):
            self._error(
                f"{what} expects a string, got {type(v).__name__} ({v!r})",
                node,
            )
        return v

    def _x_Repeat(self, n) -> None:
        count = self.evaluate(n.count)
        if isinstance(count, bool) or not isinstance(count, (int, float)):
            self._error("repeat count must be a number", n)
        for _ in range(int(count)):
            for s in n.body:
                self.execute(s)

    def _x_If(self, n) -> None:
        cond = self.evaluate(n.cond)
        branch = n.then_branch if cond else n.else_branch
        for s in branch:
            self.execute(s)

    def _x_ProcDef(self, n) -> None:
        # Procedure definitions are hoisted in :meth:`run`; treating a
        # nested def the same way keeps the REPL happy.
        self.procs[n.name] = Procedure(list(n.params), list(n.body), self.env)

    def _x_ProcCall(self, n) -> Any:
        if n.name not in self.procs:
            self._error(f"undefined procedure {n.name!r}", n)
        proc = self.procs[n.name]
        if len(n.args) != len(proc.params):
            self._error(
                f"procedure {n.name!r} expects {len(proc.params)} "
                f"argument(s), got {len(n.args)}",
                n,
            )
        args = [self.evaluate(a) for a in n.args]
        new_env = Environment(parent=proc.closure)
        for p, v in zip(proc.params, args):
            new_env.define(p, v)
        saved = self.env
        self.env = new_env
        try:
            for s in proc.body:
                self.execute(s)
            return None
        except _Return as ret:
            return ret.value
        finally:
            self.env = saved

    def _x_Return(self, n) -> None:
        value = self.evaluate(n.value) if n.value is not None else None
        raise _Return(value)

    def _x_Program(self, n) -> None:
        self.run(n)
